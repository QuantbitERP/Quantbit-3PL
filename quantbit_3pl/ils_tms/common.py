"""Shared helpers: status events, issues, accounting dimensions, geometry."""
import math
from uuid import uuid4

import frappe
from frappe import _
from frappe.utils import cint, flt, get_datetime, now_datetime

from quantbit_3pl.ils_tms.compat import has_field

PRIORITY = {"Critical": "Critical", "High": "High", "Medium": "Medium", "Low": "Low"}


def new_id():
	return str(uuid4())


def job_of(transport_job):
	"""Logistics Job and Segment of a Transport Job (the accounting dimensions)."""
	if not transport_job:
		return frappe._dict()
	return frappe.db.get_value("Transport Job", transport_job, ["logistics_job", "segment"], as_dict=True) or frappe._dict()


def set_dimensions(row, transport_job):
	"""Every item row on PO/PI/SI/JE created by TMS carries Logistics Job and Segment."""
	dims = job_of(transport_job)
	if dims.get("logistics_job") and row.meta.has_field("logistics_job"):
		row.logistics_job = dims.logistics_job
	if dims.get("segment") and row.meta.has_field("logistics_segment"):
		row.logistics_segment = dims.segment
	return row


def status_event(logistics_job, code, doc=None, when=None, location=None, notes=None, key=None, source=None,
				 reported_at=None, latitude=None, longitude=None, customer_visible=None):
	"""Write a core Logistics Status Event. Idempotent when `key` is given."""
	if not logistics_job or not frappe.db.exists("Logistics Event Type", code):
		return None
	tag = f"[{key}] " if key else ""
	if key and frappe.db.exists("Logistics Status Event", {
		"logistics_job": logistics_job, "event_type": code, "notes": ["like", f"{tag}%"]}):
		return None
	event = frappe.new_doc("Logistics Status Event")
	event.update({
		"logistics_job": logistics_job, "event_type": code, "event_datetime": when or now_datetime(),
		"location": location, "recorded_by": frappe.session.user, "notes": f"{tag}{notes or ''}".strip(),
		"source_doctype": doc.doctype if doc else None, "source_document": doc.name if doc else None,
		"segment": frappe.db.get_value("Logistics Job", logistics_job, "segment"),
	})
	# core v0.3 fields: only written when the installed core has them
	for field, value in (("event_source", source), ("reported_at", reported_at or now_datetime()),
						 ("latitude", latitude), ("longitude", longitude), ("customer_visible", customer_visible)):
		if value is not None and has_field("Logistics Status Event", field):
			event.set(field, value)
	event.insert(ignore_permissions=True)
	return event.name


def ensure_exception_type(code, name, severity, category="Transport"):
	if not frappe.db.exists("Logistics Exception Type", code):
		frappe.get_doc({
			"doctype": "Logistics Exception Type", "exception_code": code, "exception_name": name, "active": 1,
			"exception_category": category, "severity": severity, "requires_resolution": 1,
		}).insert(ignore_permissions=True)
	return code


def make_issue(code, name, severity, subject, description=None, transport_job=None, trip=None, stop_id=None,
			   pod=None, location=None, billing_impact="None", quantity=None, liable=None, claim=None, delay=None):
	"""Create (once) an ERPNext Issue of type Transport Exception. Returns the Issue name."""
	ensure_exception_type(code, name, severity)
	filters = {"tms_exception_type": code, "status": ["not in", ("Resolved", "Closed")]}
	for field, value in (("tms_transport_job", transport_job), ("tms_trip", trip), ("tms_trip_stop_id", stop_id),
						 ("tms_proof_of_delivery", pod)):
		if value:
			filters[field] = value
	if len(filters) > 2 and frappe.db.exists("Issue", filters):
		return frappe.db.get_value("Issue", filters, "name")
	logistics_job = job_of(transport_job).get("logistics_job")
	issue = frappe.get_doc({
		"doctype": "Issue", "subject": subject[:140], "description": description or subject,
		"issue_type": "Transport Exception", "priority": PRIORITY.get(severity, "Medium"),
		"tms_exception_type": code, "tms_occurred_at": now_datetime(), "tms_billing_impact": billing_impact,
		"tms_logistics_job": logistics_job, "tms_transport_job": transport_job, "tms_trip": trip,
		"tms_trip_stop_id": stop_id, "tms_proof_of_delivery": pod, "tms_location": location,
		"tms_affected_quantity": quantity, "tms_liable_party": liable, "tms_claim_amount": claim,
		"tms_estimated_delay_minutes": delay,
	})
	issue.insert(ignore_permissions=True)
	return issue.name


def haversine_m(lat1, lon1, lat2, lon2):
	if None in (lat1, lon1, lat2, lon2):
		return None
	r = 6371000.0
	p1, p2 = math.radians(lat1), math.radians(lat2)
	dphi, dl = p2 - p1, math.radians(lon2 - lon1)
	a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
	return 2 * r * math.asin(math.sqrt(a))


def location_point(location):
	if not location:
		return (None, None)
	lat, lon = frappe.db.get_value("Logistics Location", location, ["latitude", "longitude"]) or (None, None)
	return (flt(lat) or None, flt(lon) or None)


def minutes_between(start, end):
	if not start or not end:
		return 0
	return int((get_datetime(end) - get_datetime(start)).total_seconds() // 60)


def own_roles(user=None):
	return set(frappe.get_roles(user or frappe.session.user))


def in_zone(location, zone):
	return bool(location and zone and frappe.db.exists("Location Group Member", {"parent": zone, "location": location}))


def fill_stop_addresses(rows):
	"""core v0.3 adds Logistics Location.address; until then the stop address stays blank."""
	if not has_field("Logistics Location", "address"):
		return
	for row in rows:
		if row.get("location") and not row.get("address"):
			row.address = frappe.db.get_value("Logistics Location", row.location, "address")
