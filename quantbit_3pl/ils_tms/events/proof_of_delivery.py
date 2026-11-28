"""Proof of Delivery hooks: A13 (+ S34-S40)."""
import frappe
from frappe import _
from frappe.utils import cint, flt, now_datetime

from quantbit_3pl.ils_tms import gates
from quantbit_3pl.ils_tms.common import job_of, new_id, status_event
from quantbit_3pl.ils_tms.events import transport_job
from quantbit_3pl.ils_tms.exceptions import delivery, execution, financial
from quantbit_3pl.ils_tms.settings import hooks_enabled, setting


def validate(doc, method=None):
	"""Capture checks run on the draft (driver capture): lines, geofence, seal. Nothing throws here except bad data."""
	if not hooks_enabled():
		return
	job = frappe.db.get_value("Transport Job", doc.transport_job, ["transport_request", "logistics_job", "docstatus"], as_dict=True)
	if not job or job.docstatus != 1:
		frappe.throw(_("Transport Job {0} must be submitted."))
	if not doc.items:
		for item in frappe.get_all("Transport Request Item", filters={"parent": job.transport_request}, fields=["request_line_id", "item", "item_description", "quantity", "number_of_packages", "uom"]):
			doc.append("items", {"transport_request_item_id": item.request_line_id, "item": item.item, "item_description": item.item_description,
								 "expected_quantity": item.quantity or item.number_of_packages, "delivered_quantity": item.quantity or item.number_of_packages, "uom": item.uom})
	for line in doc.items:
		if not line.pod_line_id:
			line.pod_line_id = new_id()
	delivery.s36_shortage(doc)
	delivery.s37_geofence(doc)
	if doc.docstatus == 0:
		execution.s34_seal(doc)
	doc.delivery_datetime = doc.delivery_datetime or now_datetime()
	if doc.device_captured_at:
		execution.s30_offline_times(doc.device_captured_at, doc.captured_by or "Driver App")
	if doc.pod_status == "Disputed" and not doc.dispute_reason:
		frappe.throw(_("Dispute Reason is mandatory."))


def before_submit(doc, method=None):
	"""Verification: unsigned (S40), seal (S34, hard stop), geofence (S37, needs override)."""
	if not hooks_enabled():
		return
	delivery.s40_unsigned(doc)
	if execution.s34_seal(doc, raise_issue=False):
		frappe.throw(_("The seal number differs or the seal is broken. The POD cannot be verified; a Critical Issue has been raised."), title="S34")
	if not doc.geofence_match:
		gate = gates.get_gate("Proof of Delivery", "Verify")
		if not (gate and gates.override_exists(doc, gate)):
			frappe.throw(_("The POD was captured outside the delivery site geofence. A Transport Operations Manager must override this."), title="S37")
	if doc.delivery_status not in ("Refused", "Failed") and not doc.received_by_name:
		frappe.throw(_("Received By Name is mandatory."))
	doc.pod_status = "Verified"
	doc.verified_by, doc.verified_at = frappe.session.user, now_datetime()


def on_submit(doc, method=None):
	"""A13: job pod_status, billing release per bill_on, Issues for exception lines, POD_VERIFIED event."""
	if not hooks_enabled():
		return
	job = frappe.get_doc("Transport Job", doc.transport_job)
	outcome = {"Delivered in Full": "Delivered", "Delivered with Exceptions": "Delivered", "Partially Delivered": "Partially Delivered",
			   "Refused": "Failed", "Failed": "Failed"}[doc.delivery_status]
	frappe.db.set_value("Transport Job", job.name, {"pod_status": "Verified", "operational_status": outcome})
	status_event(job.logistics_job, "DELIVERED", doc, when=doc.delivery_datetime, location=doc.delivery_location, key=f"DLV-{doc.name}",
				 source="Driver App" if doc.captured_by == "Driver App" else None, reported_at=doc.device_captured_at, latitude=doc.latitude, longitude=doc.longitude, customer_visible=1)
	status_event(job.logistics_job, "POD_VERIFIED", doc, key=f"PODV-{doc.name}", customer_visible=1)
	delivery.raise_line_issues(doc)
	if doc.delivery_status in ("Refused", "Failed"):
		delivery.s35_refused(doc)
	if doc.trip:
		_update_trip(doc)
	if doc.delivery_status not in ("Refused", "Failed"):
		if setting("bill_on") == "POD Verified":
			financial.release_billing(job.name, "pod")
		transport_job.complete_job(job.name)


def _update_trip(doc):
	status = {"Delivered in Full": "Delivered", "Delivered with Exceptions": "Delivered", "Partially Delivered": "Partially Delivered", "Refused": "Failed", "Failed": "Failed"}[doc.delivery_status]
	rows = frappe.get_all("Transport Trip Allocation", filters={"parent": doc.trip, "transport_job": doc.transport_job}, pluck="name")
	for row in rows:
		frappe.db.set_value("Transport Trip Allocation", row, {"allocation_status": status, "proof_of_delivery": doc.name})
	jobs = frappe.get_all("Transport Trip Allocation", filters={"parent": doc.trip}, pluck="transport_job")
	done = sum(1 for j in jobs if frappe.db.exists("Proof of Delivery", {"transport_job": j, "docstatus": 1, "trip": doc.trip}))
	frappe.db.set_value("Transport Trip", doc.trip, "pod_completeness_status", "Complete" if done == len(jobs) else "Partial" if done else "Pending")


def on_update_after_submit(doc, method=None):
	"""Customer dispute after verification (S39): status moves to Disputed through the dispute_reason field."""
	if not hooks_enabled():
		return
	if doc.pod_status == "Disputed" and doc.dispute_reason:
		frappe.db.set_value("Transport Job", doc.transport_job, "pod_status", "Disputed")
		delivery.s39_dispute(doc)


def on_cancel(doc, method=None):
	if hooks_enabled():
		frappe.db.set_value("Transport Job", doc.transport_job, "pod_status", "Pending")
		doc.db_set("pod_status", "Rejected")
