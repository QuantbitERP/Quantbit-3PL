"""Transport Trip hooks: A07-A11, A14 (+ S11-S18, S20-S22, S23-S34, S51, S55)."""
import frappe
from frappe import _
from frappe.utils import add_to_date, cint, flt, get_datetime, getdate, now_datetime, nowdate

from quantbit_3pl.ils_tms import charges, gates, rates
from quantbit_3pl.ils_tms.common import job_of, make_issue, new_id, set_dimensions, status_event
from quantbit_3pl.ils_tms.exceptions import execution, financial, master_data, planning
from quantbit_3pl.ils_tms.settings import hooks_enabled, setting


def validate(doc, method=None):
	"""A07: capacity, overlap, compatibility, driver hours, consolidation."""
	if not hooks_enabled():
		return
	if doc.trip_type != "Own Fleet" and doc.transporter:
		master_data.s55_blocked_party("Supplier", doc.transporter)
	if doc.vehicle:
		v = frappe.db.get_value("Vehicle", doc.vehicle, ["tms_vehicle_type", "tms_ownership", "tms_active", "tms_current_status", "tms_default_driver"], as_dict=True)
		doc.vehicle_type = doc.vehicle_type or v.tms_vehicle_type
		doc.driver = doc.driver or v.tms_default_driver
		if doc.docstatus == 0:
			if not v.tms_active or v.tms_current_status in ("Out of Service", "Disposed", "Blocked", "In Maintenance"):
				frappe.throw(_("Vehicle {0} is not available ({1}).").format(doc.vehicle, v.tms_current_status or "inactive"))
			if (doc.trip_type == "Own Fleet") != (v.tms_ownership in ("Own", "Leased")):
				frappe.throw(_("Vehicle ownership {0} does not match trip type {1}.").format(v.tms_ownership, doc.trip_type))
	doc.distance_uom = doc.distance_uom or setting("default_distance_uom")
	doc.fuel_uom = doc.fuel_uom or setting("default_fuel_uom")
	for row in doc.stops:
		if not row.trip_stop_id:
			row.trip_stop_id = new_id()
		execution.s31_skipped_stop(doc, row)
	from quantbit_3pl.ils_tms.common import fill_stop_addresses
	fill_stop_addresses(doc.stops)
	financial.s51_expense_checks(doc)
	_totals(doc)
	if doc.docstatus == 0:
		planning.s11_capacity(doc)
		planning.s12_double_booking(doc)
		planning.s17_compatibility(doc)
		planning.s22_sharing(doc)
		if doc.trip_type == "Market Hire":
			planning.s20_market_hire_rate(doc)
		if doc.vehicle and doc.driver and doc.planned_start and doc.trip_status in (None, "", "Draft"):
			doc.trip_status = "Planned"
		_allocation_shares(doc)


def _allocation_shares(doc):
	total = sum(flt(a.allocated_weight) for a in doc.allocations) or len(doc.allocations) or 1
	for a in doc.allocations:
		a.allocation_percentage = (flt(a.allocated_weight) or 1) / total * 100 if total else 0


def _totals(doc):
	if flt(doc.odometer_end) and flt(doc.odometer_start):
		doc.actual_distance = max(0, flt(doc.odometer_end) - flt(doc.odometer_start))
	fuel = 0.0
	for row in doc.expenses:
		if not row.expense_item:
			continue
		rate = flt(row.exchange_rate) or 1
		row.company_currency_amount = flt(row.amount) * rate
		if frappe.db.get_value("Item", row.expense_item, "tms_expense_category") == "Fuel":
			fuel += flt(row.quantity)
	doc.fuel_purchased = fuel
	if doc.fuel_end_quantity is not None and doc.fuel_start_quantity is not None and (flt(doc.fuel_end_quantity) or flt(doc.fuel_start_quantity)):
		doc.fuel_consumed = flt(doc.fuel_start_quantity) + fuel - flt(doc.fuel_end_quantity)


def on_update(doc, method=None):
	"""A08: pre-trip checklist and (subcontracted) trip order when the trip is planned on save."""
	if not hooks_enabled() or doc.docstatus != 0 or doc.trip_status != "Planned":
		return
	_create_checklist(doc, "Pre-Trip", "pre_trip_checklist")
	if doc.trip_type != "Own Fleet" and cint(setting("auto_create_transporter_trip_order", 0)) and not doc.transporter_trip_order:
		create_trip_order(doc)


def _create_checklist(doc, stage, field):
	if doc.get(field):
		return
	profile = None
	for a in doc.allocations:
		profile = frappe.db.get_value("Transport Job", a.transport_job, "service_profile")
		if profile:
			break
	template = frappe.db.get_value("Transport Service Profile", profile, "pre_trip_checklist_template") if profile else None
	if stage != "Pre-Trip":
		template = frappe.db.get_value("Logistics Checklist Template", {"tms_inspection_type": "Post-Trip", "active": 1, "tms_vehicle_type": ["in", (doc.vehicle_type, "")]}, "name") or None
	if not template or not doc.allocations:
		return
	logistics_job = job_of(doc.allocations[0].transport_job).get("logistics_job")
	tpl = frappe.get_doc("Logistics Checklist Template", template)
	checklist = frappe.get_doc({
		"doctype": "Logistics Checklist", "checklist_number": "", "checklist_template": template, "logistics_job": logistics_job, "status": "Pending",
		"reference_doctype": "Transport Trip", "reference_document": doc.name, "segment": doc.segment, "stage": stage,
		"tms_vehicle": doc.vehicle, "tms_driver": doc.driver,
		"items": [{"check_code": i.check_code, "mandatory": i.mandatory, "check_description": i.check_description, "result": "Pending",
				   "template_line_id": i.line_id} for i in tpl.items],
	})
	checklist.flags.ignore_permissions = True
	checklist.insert()
	doc.db_set(field, checklist.name)


def create_trip_order(doc):
	"""A08: Purchase Order to the transporter; one item row per resolved buy line; Logistics Job + Segment on every row."""
	items = []
	for a in doc.allocations:
		job = frappe.get_doc("Transport Job", a.transport_job)
		ctx = frappe._dict(origin=job.origin, destination=job.destination, route=doc.route or job.route, vehicle_type=doc.vehicle_type,
						   container_type=job.container_type, temperature_class=job.temperature_class, weight=flt(job.chargeable_weight or job.cargo_weight),
						   volume=flt(job.cargo_volume), distance=flt(doc.planned_distance), quantity=flt(job.number_of_packages))
		results = rates.resolve("Buy", doc.transporter, doc.company, job.planned_pickup or doc.planned_start, ctx, logistics_job=job.logistics_job, segment=job.segment)
		for item, best in results.items():
			contract, line = best[0], best[1]
			qty = rates.quantity_for(frappe.db.get_value("Logistics Rate Basis", line.rate_basis, "basis_name"), line, job)
			amount = rates.line_amount(line, qty)
			row = {"item_code": item, "qty": 1, "rate": amount, "schedule_date": getdate(doc.planned_start), "tms_transport_job": job.name,
				   "tms_rate_line_id": line.rate_line_id, "logistics_job": job.logistics_job, "logistics_segment": job.segment}
			items.append((row, contract))
	if not items:
		return None
	po = frappe.get_doc({
		"doctype": "Purchase Order", "supplier": doc.transporter, "company": doc.company, "schedule_date": getdate(doc.planned_start), "currency": items[0][1].currency,
		"tms_trip": doc.name, "tms_transport_rate_contract": items[0][1].name, "tms_tender_status": "Tendered",
		"tms_tender_deadline": add_to_date(now_datetime(), hours=cint(setting("tender_response_hours", 4))),
		"items": [r for r, _c in items],
	})
	po.flags.ignore_permissions = True
	po.insert()
	doc.db_set("transporter_trip_order", po.name)
	_send_trip_order(doc, po)
	return po.name


def _send_trip_order(doc, po):
	if frappe.db.exists("Integration Request", {"reference_doctype": "Purchase Order", "reference_docname": po.name}):
		return
	frappe.get_doc({"doctype": "Integration Request", "integration_request_service": "TMS Trip Order", "request_description": f"Trip order {po.name}",
					"reference_doctype": "Purchase Order", "reference_docname": po.name, "custom_ils_direction": "Outbound",
					"custom_ils_idempotency_key": f"TRIPORDER-{po.name}", "status": "Queued", "data": frappe.as_json({"purchase_order": po.name, "trip": doc.name})}
				   ).insert(ignore_permissions=True)


def before_submit(doc, method=None):
	"""A09: dispatch gate and the planning hard stops."""
	if not hooks_enabled():
		return
	planning.s11_capacity(doc)
	planning.s12_double_booking(doc)
	planning.s14_driver_documents(doc)
	planning.s13_vehicle_documents(doc)      # includes the Document Gate (Dispatch)
	planning.s15_maintenance(doc)
	planning.s16_pre_trip_inspection(doc)
	planning.s17_compatibility(doc)
	planning.s18_driver_hours(doc)
	planning.s21_transit_permit(doc)
	if cint(setting("require_commercial_lock_before_trip", 0)):
		for job in planning.trip_jobs(doc):
			if not job.commercial_lock:
				frappe.throw(_("Job {0} has no locked sell rate (Transport Settings).").format(job.name))
	if not doc.allocations or not doc.stops:
		frappe.throw(_("A trip needs at least one job and one stop to be dispatched."))
	doc.trip_status = "Dispatched"


def on_submit(doc, method=None):
	"""A10: vehicle and driver On Trip; jobs Dispatched; DEPARTED event per job."""
	if not hooks_enabled():
		return
	frappe.db.set_value("Vehicle", doc.vehicle, "tms_current_status", "On Trip")
	frappe.db.set_value("Driver", doc.driver, "tms_current_status", "On Trip")
	for a in doc.allocations:
		frappe.db.set_value("Transport Job", a.transport_job, {"operational_status": "Dispatched", "trip_allocation_status": "Allocated"})
		frappe.db.set_value("Transport Trip Allocation", a.name, "allocation_status", "Loaded")
		request = frappe.db.get_value("Transport Job", a.transport_job, "transport_request")
		frappe.db.set_value("Transport Request", request, "operational_status", "In Progress")
		status_event(job_of(a.transport_job).get("logistics_job"), "DEPARTED", doc, key=f"DEP-{doc.name}-{a.transport_job}", location=doc.origin,
					 notes=_("Dispatched on trip {0}").format(doc.name), customer_visible=1)


def on_update_after_submit(doc, method=None):
	"""A11/A14 and S27-S31: react to stop and status changes made on a dispatched trip."""
	if not hooks_enabled():
		return
	before = doc.get_doc_before_save()
	old = {r.name: r for r in (before.stops if before else [])}
	for row in doc.stops:
		prev = old.get(row.name)
		_stop_changed(doc, row, prev)
	if doc.trip_status == "Interrupted" and not doc.recovery_trip:
		execution.s27_breakdown(doc)
	if doc.trip_status in ("Dispatched",) and any(r.actual_departure for r in doc.stops):
		doc.db_set("trip_status", "In Transit")
		doc.trip_status = "In Transit"
	if doc.trip_status in ("Dispatched", "In Transit") and doc.stops and all(r.stop_status in ("Completed", "Skipped", "Failed") for r in doc.stops):
		complete_trip(doc)


def _stop_changed(doc, row, prev):
	lj = job_of(row.transport_job).get("logistics_job")
	loc = row.location
	if row.actual_arrival and not (prev and prev.actual_arrival):
		status_event(lj, "ARRIVED", doc, when=row.actual_arrival, location=loc, key=f"ARR-{row.trip_stop_id}", source=_source(row), customer_visible=1)
		if row.stop_status in (None, "", "Planned"):
			frappe.db.set_value("Transport Trip Stop", row.name, "stop_status", "Arrived")
	if row.service_start and not (prev and prev.service_start):
		status_event(lj, "LOADING_STARTED", doc, when=row.service_start, location=loc, key=f"SVC-{row.trip_stop_id}")
	if row.service_end and not (prev and prev.service_end):
		status_event(lj, "LOADING_COMPLETED", doc, when=row.service_end, location=loc, key=f"SVE-{row.trip_stop_id}")
	if row.actual_departure and not (prev and prev.actual_departure):
		execution.s32_detention(doc, row)
		frappe.db.set_value("Transport Trip Stop", row.name, {"waiting_minutes": row.waiting_minutes, "free_minutes": row.free_minutes,
							"billable_waiting_minutes": row.billable_waiting_minutes, "carrier_payable_minutes": row.carrier_payable_minutes})
		status_event(lj, "DEPARTED", doc, when=row.actual_departure, location=loc, key=f"DEPS-{row.trip_stop_id}", customer_visible=1)
		if row.transport_job:
			field = "actual_pickup" if row.stop_type in ("Pickup", "Container Pickup") else "actual_delivery" if row.stop_type in ("Delivery", "Container Drop", "Empty Return") else None
			updates = {"operational_status": "In Transit"} if row.stop_type in ("Pickup", "Container Pickup") else {}
			if field:
				updates[field] = row.actual_departure if field == "actual_pickup" else row.actual_arrival or row.actual_departure
			if updates:
				frappe.db.set_value("Transport Job", row.transport_job, updates)
		if row.stop_status in ("Arrived", "In Service", None, "", "Planned"):
			frappe.db.set_value("Transport Trip Stop", row.name, "stop_status", "Completed")
			row.stop_status = "Completed"
	if row.stop_status == "On Hold" and not (prev and prev.stop_status == "On Hold"):
		execution.s29_border_hold(doc, row)
	if row.stop_status == "Failed" and not (prev and prev.stop_status == "Failed"):
		issue = make_issue(row.exception_type or "STOP_FAILED", "Stop Failed", "High", _("Stop {0} failed on trip {1}").format(row.location, doc.name),
						   description=row.failure_reason, trip=doc.name, transport_job=row.transport_job, stop_id=row.trip_stop_id, location=row.location)
		frappe.db.set_value("Transport Trip Stop", row.name, "issue", issue)
		status_event(lj, "STOP_FAILED", doc, location=loc, key=f"FAIL-{row.trip_stop_id}", notes=row.failure_reason)


def _source(row):
	return {"Driver App": "Driver App", "Telematics Geofence": "Telematics", "Manual": "Manual", "Integration": "Integration"}.get(row.arrival_source)


def complete_trip(doc):
	"""A14: vehicle/driver Available, odometer to Vehicle, post-trip checklist, Cost Allocation and Trip Settlement drafts."""
	doc.db_set("trip_status", "Completed")
	doc.trip_status = "Completed"
	frappe.db.set_value("Vehicle", doc.vehicle, "tms_current_status", "Available")
	if flt(doc.odometer_end):
		frappe.db.set_value("Vehicle", doc.vehicle, "last_odometer", int(flt(doc.odometer_end)))
	frappe.db.set_value("Driver", doc.driver, "tms_current_status", "Available")
	_create_checklist(doc, "Post-Trip", "post_trip_checklist")
	for a in doc.allocations:
		if a.allocation_status in ("Loaded", "Planned"):
			frappe.db.set_value("Transport Trip Allocation", a.name, "allocation_status", "Delivered")
		lj = job_of(a.transport_job).get("logistics_job")
		status_event(lj, "TRIP_COMPLETED", doc, key=f"TC-{doc.name}-{a.transport_job}")
		financial.release_billing(a.transport_job, "trip")
	if cint(setting("auto_create_cost_allocation", 0)):
		_draft_cost_allocation(doc)
	if cint(setting("require_trip_settlement", 0)) or any(frappe.db.get_value("Transport Service Profile", frappe.db.get_value("Transport Job", a.transport_job, "service_profile"), "trip_settlement_required") for a in doc.allocations):
		_draft_settlement(doc)


def _draft_cost_allocation(doc):
	if frappe.db.exists("Transport Cost Allocation", {"trip": doc.name, "docstatus": ["<", 2]}):
		return
	alloc = frappe.get_doc({"doctype": "Transport Cost Allocation", "trip": doc.name, "company": doc.company, "allocation_date": nowdate(),
							"allocation_basis": setting("default_allocation_basis", "Chargeable Weight"),
							"currency": frappe.get_cached_value("Company", doc.company, "default_currency"),
							"details": [{"transport_job": a.transport_job} for a in doc.allocations]})
	if doc.trip_type == "Own Fleet" and doc.facility:
		alloc.source_cost_center = frappe.db.get_value("Logistics Segment", doc.segment, "cost_center") if doc.segment else None
	alloc.flags.ignore_permissions = True
	alloc.insert()
	doc.db_set("cost_allocation_status", "Allocated")


def _draft_settlement(doc):
	if doc.trip_settlement or frappe.db.exists("Trip Settlement", {"trip": doc.name, "docstatus": ["<", 2]}):
		return
	st = frappe.get_doc({"doctype": "Trip Settlement", "trip": doc.name, "settlement_date": nowdate(),
						 "currency": frappe.get_cached_value("Company", doc.company, "default_currency")})
	st.flags.ignore_permissions = True
	st.insert()
	doc.db_set({"trip_settlement": st.name, "settlement_status": "Pending"})


def before_cancel(doc, method=None):
	if hooks_enabled() and frappe.db.exists("Proof of Delivery", {"trip": doc.name, "docstatus": 1}):
		frappe.throw(_("Trip {0} has verified proofs of delivery and cannot be cancelled.").format(doc.name))


def on_cancel(doc, method=None):
	if not hooks_enabled():
		return
	doc.db_set("trip_status", "Cancelled")
	frappe.db.set_value("Vehicle", doc.vehicle, "tms_current_status", "Available")
	frappe.db.set_value("Driver", doc.driver, "tms_current_status", "Available")
	for a in doc.allocations:
		frappe.db.set_value("Transport Job", a.transport_job, {"operational_status": "Planned", "trip_allocation_status": "Unallocated"})
	if doc.transporter_trip_order and frappe.db.get_value("Purchase Order", doc.transporter_trip_order, "docstatus") < 2:
		frappe.db.set_value("Purchase Order", doc.transporter_trip_order, "tms_tender_status", "Cancelled")


@frappe.whitelist()
def close_trip(name):
	"""Close gate (POD complete), then Closed. Needs a submitted Trip Settlement when Settings require it."""
	trip = frappe.get_doc("Transport Trip", name)
	if trip.trip_status != "Completed":
		frappe.throw(_("Only a completed trip can be closed."))
	if cint(setting("require_trip_settlement", 0)) and frappe.db.get_value("Trip Settlement", trip.trip_settlement, "docstatus") != 1:
		frappe.throw(_("Submit the Trip Settlement before closing the trip."))
	gates.check_gate(trip, "Close")
	trip.db_set({"trip_status": "Closed", "document_gate_status": trip.document_gate_status})
	return "Closed"
