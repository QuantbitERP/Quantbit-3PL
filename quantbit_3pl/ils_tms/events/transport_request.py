"""Transport Request hooks: A01-A05 (+ S01-S05, S09, S10, S55, S58)."""
import frappe
from frappe import _
from frappe.utils import cint, flt, getdate, now_datetime, nowdate

from quantbit_3pl.ils_tms import rates
from quantbit_3pl.ils_tms.common import new_id, status_event
from quantbit_3pl.ils_tms.exceptions import master_data, order_intake
from quantbit_3pl.ils_tms.settings import hooks_enabled, setting


def validate(doc, method=None):
	"""A01: customer defaults, company, totals in default UOMs, chargeable weight, duplicate check."""
	if not hooks_enabled():
		return
	_defaults(doc)
	master_data.s55_blocked_party("Customer", doc.customer)
	if doc.transporter_preference:
		master_data.s55_blocked_party("Supplier", doc.transporter_preference)
	master_data.s58_normalise_units(doc)
	doc.chargeable_weight = _chargeable_weight(doc)
	if doc.container_number:
		master_data.s59_container_number(doc.container_number)
	if doc.docstatus == 0:
		order_intake.s01_duplicate_order(doc)
		order_intake.s04_windows(doc)
	order_intake.s05_dangerous_goods(doc)
	_check_stops(doc)
	if not doc.operational_status:
		doc.operational_status = "Enquiry" if doc.request_stage == "Enquiry" else "Draft"


def _defaults(doc):
	if doc.customer:
		c = frappe.db.get_value("Customer", doc.customer, ["tms_billing_party", "tms_default_service_profile", "tms_default_route",
			"tms_preferred_vehicle_type", "tms_preferred_transporter", "tms_pod_required"], as_dict=True) or {}
		doc.billing_party = doc.billing_party or c.get("tms_billing_party") or doc.customer
		doc.service_profile = doc.service_profile or c.get("tms_default_service_profile")
		doc.route = doc.route or c.get("tms_default_route")
		doc.required_vehicle_type = doc.required_vehicle_type or c.get("tms_preferred_vehicle_type")
		doc.transporter_preference = doc.transporter_preference or c.get("tms_preferred_transporter")
		if doc.is_new():
			doc.pod_required = cint(c.get("tms_pod_required"))
	if doc.service_profile:
		doc.transport_mode = doc.transport_mode or frappe.db.get_value("Transport Service Profile", doc.service_profile, "transport_mode")
	if doc.logistics_job:
		job = frappe.db.get_value("Logistics Job", doc.logistics_job, ["company", "customer", "branch", "segment"], as_dict=True)
		for field in ("company", "customer", "branch", "segment"):
			doc.set(field, doc.get(field) or job.get(field))
	if not doc.segment and doc.service_profile:
		doc.segment = frappe.db.get_value("Transport Service Profile", doc.service_profile, "default_segment")
	if not doc.segment and doc.route:
		doc.segment = frappe.db.get_value("Transport Route", doc.route, "default_segment")
	if doc.dangerous_goods_classification and not doc.un_number:
		frappe.throw(_("UN Number is mandatory with a dangerous goods class."))
	if doc.cancellation_reason is None:
		doc.cancellation_reason = ""


def _check_stops(doc):
	types = [s.stop_type for s in doc.stops]
	if doc.docstatus == 0 and (not any(t in ("Pickup", "Container Pickup") for t in types) or not any(t in ("Delivery", "Container Drop", "Empty Return") for t in types)):
		frappe.throw(_("Add at least one pickup and one delivery stop."))
	from quantbit_3pl.ils_tms.common import fill_stop_addresses
	fill_stop_addresses(doc.stops)
	for s in doc.stops:
		if not s.stop_id:
			s.stop_id = new_id()


def _chargeable_weight(doc):
	weight = flt(doc.total_gross_weight)
	profile = frappe.db.get_value("Transport Service Profile", doc.service_profile, "dimension_calculation_profile") if doc.service_profile else None
	if not profile:
		return weight
	p = frappe.db.get_value("Dimension Calculation Profile", profile, ["volumetric_divisor", "minimum_chargeable_weight"], as_dict=True)
	volumetric = flt(doc.total_volume) * 1000000 / flt(p.volumetric_divisor) if flt(p.volumetric_divisor) else 0
	return max(weight, volumetric, flt(p.minimum_chargeable_weight))


def before_submit(doc, method=None):
	if not hooks_enabled():
		return
	order_intake.s03_required_references(doc)
	if not doc.logistics_job and not (doc.company and doc.customer):
		frappe.throw(_("Company and Customer are required to create the Logistics Job."))


def on_submit(doc, method=None):
	"""A02-A05 and job creation. A02 may park the request in Credit Hold."""
	if not hooks_enabled() or doc.request_stage == "Enquiry":
		if doc.request_stage == "Enquiry":
			doc.db_set("operational_status", "Enquiry")
		return
	if order_intake.s02_credit_limit(doc):
		doc.db_set({"operational_status": "Credit Hold", "workflow_state": "Credit Hold"})
		return
	proceed(doc)


def on_update_after_submit(doc, method=None):
	"""Credit Controller released the hold (workflow Credit Hold -> Approved): continue the pipeline once."""
	if not hooks_enabled():
		return
	before = doc.get_doc_before_save()
	if before and before.get("workflow_state") == "Credit Hold" and doc.workflow_state != "Credit Hold" and doc.operational_status == "Credit Hold":
		proceed(doc)


def proceed(doc):
	"""Idempotent: A03 Logistics Job, A04 milestone + ORDER_RECEIVED, A05 sell rates, Transport Jobs."""
	_ensure_logistics_job(doc)
	_apply_milestones(doc)
	jobs = _ensure_jobs(doc)
	pending = _resolve_sell_rates(doc, jobs)
	doc.db_set({"transport_jobs_created": len(jobs), "operational_status": "Rate Pending" if pending else "Confirmed"})


def _first_last(doc):
	rows = sorted(doc.stops, key=lambda s: s.sequence or 0)
	first = next((s.location for s in rows if s.stop_type in ("Pickup", "Container Pickup")), rows[0].location if rows else None)
	last = next((s.location for s in reversed(rows) if s.stop_type in ("Delivery", "Container Drop", "Empty Return")), rows[-1].location if rows else None)
	return first, last


def _ensure_logistics_job(doc):
	origin, destination = _first_last(doc)
	service_type = frappe.db.get_value("Transport Service Profile", doc.service_profile, "logistics_service_type") or setting("default_service_type")
	if doc.logistics_job:
		job = frappe.get_doc("Logistics Job", doc.logistics_job)
	else:
		job = frappe.get_doc({
			"doctype": "Logistics Job", "job_type": "Domestic", "status": "Open", "company": doc.company, "service_type": service_type,
			"customer": doc.customer, "branch": doc.branch, "segment": doc.segment, "origin": origin, "destination": destination,
			"transport_mode": doc.transport_mode or setting("default_transport_mode"), "cargo_class": doc.cargo_class, "commodity_group": doc.commodity_group,
			"billing_profile": frappe.db.get_value("Customer", doc.customer, "tms_default_billing_profile"),
			"expected_start_date": getdate(doc.requested_pickup_from) if doc.requested_pickup_from else None,
			"expected_completion_date": getdate(doc.requested_delivery_to) if doc.requested_delivery_to else None,
		})
		job.flags.ignore_permissions = True
		job.insert()
		doc.db_set("logistics_job", job.name)
		doc.logistics_job = job.name
	changed = False
	if not any(s.service_type == service_type and s.service_reference == doc.name for s in job.services):
		job.append("services", {"service_type": service_type, "service_reference": doc.name, "segment": doc.segment})
		changed = True
	for code, value in (("CUST_REF", doc.customer_reference), ("CUST_PO", doc.customer_purchase_order)):
		if value and frappe.db.exists("Logistics Reference Type", code) and not any(r.reference_type == code and r.reference_number == value for r in job.references):
			job.append("references", {"reference_type": code, "reference_number": value})
			changed = True
	if changed:
		job.flags.ignore_permissions = True
		job.save()


def _apply_milestones(doc):
	template = frappe.db.get_value("Transport Service Profile", doc.service_profile, "default_milestone_template") if doc.service_profile else None
	if template:
		frappe.db.set_value("Logistics Job", doc.logistics_job, "milestone_template", template)
	status_event(doc.logistics_job, "ORDER_RECEIVED", doc, key=f"ORD-{doc.name}", source="Integration" if doc.requesting_module in ("API",) else "Manual",
				 notes=_("Transport Request {0} received").format(doc.name))


def _ensure_jobs(doc):
	existing = frappe.get_all("Transport Job", filters={"transport_request": doc.name, "docstatus": ["<", 2], "job_purpose": "Normal"}, pluck="name")
	if existing:
		return existing
	origin, destination = _first_last(doc)
	job = frappe.get_doc({
		"doctype": "Transport Job", "transport_request": doc.name, "job_purpose": "Normal", "job_date": nowdate(),
		"service_profile": doc.service_profile, "route": doc.route, "origin": origin, "destination": destination,
		"planned_pickup": doc.requested_pickup_from, "planned_delivery": doc.requested_delivery_to or doc.requested_delivery_from,
		"vehicle_type": doc.required_vehicle_type, "number_of_vehicles": doc.number_of_vehicles, "transporter": doc.transporter_preference,
		"container_type": doc.container_type, "container_number": doc.container_number, "cargo_weight": doc.total_gross_weight,
		"cargo_volume": doc.total_volume, "number_of_packages": doc.total_packages, "chargeable_weight": doc.chargeable_weight,
		"logistics_job": doc.logistics_job, "company": doc.company, "customer": doc.customer, "billing_party": doc.billing_party or doc.customer,
		"branch": doc.branch, "segment": doc.segment, "transport_mode": doc.transport_mode, "pod_required": doc.pod_required,
		"dangerous_goods_classification": doc.dangerous_goods_classification, "temperature_class": doc.temperature_class,
	})
	job.flags.ignore_permissions = True
	job.insert()
	return [job.name]


def _resolve_sell_rates(doc, jobs):
	"""A05: resolve sell rates per charge item, log each lookup, Rate Exception draft when none. Returns True when pending."""
	if not cint(setting("auto_resolve_customer_rate", 0)):
		return False
	pending = False
	for name in jobs:
		job = frappe.get_doc("Transport Job", name)
		results = resolve_job_sell(job)
		if not results:
			order_intake.s06_no_rate(doc, "Sell", job=job.name)
			pending = True
			continue
		freight = next((r for r in results.values() if r), None)
		if freight and not job.customer_rate_contract:
			job.db_set({"customer_rate_contract": freight[0].name, "customer_rate_line_id": freight[1].rate_line_id, "sell_currency": freight[0].currency})
	return pending


def resolve_job_sell(job):
	ctx = job_context(job)
	return rates.resolve("Sell", job.billing_party or job.customer, job.company, order_intake.s08_rate_date(job), ctx,
						 logistics_job=job.logistics_job, segment=job.segment)


def job_context(job):
	distance = flt(frappe.db.get_value("Transport Route", job.route, "distance")) if job.route else 0
	return frappe._dict(origin=job.origin, destination=job.destination, route=job.route, vehicle_type=job.vehicle_type,
						container_type=job.container_type, temperature_class=job.temperature_class, weight=flt(job.chargeable_weight or job.cargo_weight),
						volume=flt(job.cargo_volume), distance=distance, quantity=flt(job.number_of_packages))


def before_cancel(doc, method=None):
	if hooks_enabled():
		order_intake.s09_change_after_planning(doc)


def on_cancel(doc, method=None):
	"""S09/S10: cancel open jobs; cancellation charge handled on each job."""
	if not hooks_enabled():
		return
	for name in frappe.get_all("Transport Job", filters={"transport_request": doc.name, "docstatus": 1}, pluck="name"):
		job = frappe.get_doc("Transport Job", name)
		job.flags.ignore_permissions = True
		job.cancel()
	for name in frappe.get_all("Transport Job", filters={"transport_request": doc.name, "docstatus": 0}, pluck="name"):
		frappe.delete_doc("Transport Job", name, ignore_permissions=True)
	doc.db_set("operational_status", "Cancelled")
