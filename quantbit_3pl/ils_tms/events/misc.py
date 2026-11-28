"""Small hooks: Insurance A23, Container Movement, Rate Exception, Issue A21, Checklist A22, Charge Entry A25, Vehicle, Driver, PO."""
import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, getdate, nowdate, now_datetime

from quantbit_3pl.ils_tms import charges
from quantbit_3pl.ils_tms.common import job_of, make_issue, new_id, status_event
from quantbit_3pl.ils_tms.exceptions import financial, master_data
from quantbit_3pl.ils_tms.settings import hooks_enabled, setting


# ---- Vehicle Insurance Policy (A23) ---------------------------------------------------------------
def policy_status(doc):
	today = getdate(nowdate())
	if doc.docstatus == 0:
		return "Draft"
	if doc.docstatus == 2:
		return "Cancelled"
	if doc.status == "Renewed":
		return "Renewed"
	if getdate(doc.valid_to) < today:
		return "Expired"
	if getdate(doc.valid_to) <= add_days(today, cint(setting("document_expiry_reminder_days", 30))):
		return "Expiring"
	return "Active"


def policy_validate(doc, method=None):
	if getdate(doc.valid_to) < getdate(doc.valid_from):
		frappe.throw(_("Valid To is before Valid From."))
	doc.status = policy_status(doc)


def policy_on_submit(doc, method=None):
	"""A23: sync insurance fields and an INSURANCE compliance document to the Vehicle."""
	if not hooks_enabled():
		return
	doc.db_set("status", policy_status(doc))
	if frappe.db.exists("Vehicle Insurance Policy", {"renewal_policy": doc.name}):
		pass
	veh = frappe.get_doc("Vehicle", doc.vehicle)
	veh.insurance_company, veh.policy_no, veh.start_date, veh.end_date = doc.insurance_company, doc.policy_number, doc.valid_from, doc.valid_to
	row = next((r for r in veh.tms_documents if r.document_type == "INSURANCE"), None)
	if not row:
		row = veh.append("tms_documents", {"document_type": "INSURANCE"})
	row.document_number, row.issue_date, row.expiry_date, row.attachment = doc.policy_number, doc.valid_from, doc.valid_to, doc.policy_document
	veh.flags.ignore_permissions = True
	veh.save()


# ---- Container Movement ---------------------------------------------------------------------------
def container_validate(doc, method=None):
	if hooks_enabled():
		master_data.s59_container_number(doc.container_number)
		if doc.carrier:
			master_data.s55_blocked_party("Supplier", doc.carrier)
		if doc.from_location and doc.from_location == doc.to_location:
			frappe.throw(_("From and To locations must differ."))


def container_on_update(doc, method=None):
	if not hooks_enabled() or not doc.logistics_job:
		return
	before = doc.get_doc_before_save()
	if (not before or before.container_status != doc.container_status) and doc.container_status:
		status_event(doc.logistics_job, "CONTAINER_MOVED", doc, key=f"CM-{doc.name}-{doc.container_status}", location=doc.to_location,
					 notes=f"{doc.container_number}: {doc.container_status}")


# ---- Rate Exception -------------------------------------------------------------------------------
def rate_exception_on_update(doc, method=None):
	"""Approval writes the rate into the job's Charge Entry and unblocks the commercial lock."""
	if not hooks_enabled() or doc.get("workflow_state") != "Approved" or not doc.transport_request:
		return
	rate = flt(doc.approved_rate) or flt(doc.requested_rate)
	if doc.direction != "Sell" or not rate:
		return
	jobs = [doc.transport_job] if doc.transport_job else frappe.get_all("Transport Job", filters={"transport_request": doc.transport_request, "docstatus": 1}, pluck="name")
	for name in jobs:
		job = frappe.get_doc("Transport Job", name)
		charges.add_line(job, "Revenue", doc.charge_item, 1, rate, doc.currency, f"EXC-{doc.name}-{name}", doc, doc.exception_reason, amount=rate)
		job.db_set({"commercial_lock": 1, "commercial_locked_by": frappe.session.user, "commercial_locked_at": now_datetime()})
		if not job.charge_entry:
			entry = frappe.db.get_value("Logistics Charge Line", {"source_line_key": f"EXC-{doc.name}-{name}"}, "parent")
			job.db_set("charge_entry", entry)
	frappe.db.set_value("Transport Request", doc.transport_request, "operational_status", "Confirmed")


# ---- Issue (A21) ----------------------------------------------------------------------------------
def issue_after_save(doc, method=None):
	if not hooks_enabled() or not doc.get("tms_transport_job"):
		return
	job = doc.tms_transport_job
	open_count = frappe.db.count("Issue", {"tms_transport_job": job, "status": ["not in", ("Resolved", "Closed")]})
	frappe.db.set_value("Transport Job", job, "open_exceptions", open_count)
	lj = doc.tms_logistics_job or job_of(job).get("logistics_job")
	if method == "after_insert":
		event = status_event(lj, "EXCEPTION", doc, key=f"ISS-{doc.name}", notes=doc.subject, location=doc.get("tms_location"))
		if event:
			doc.db_set("tms_status_event", event, update_modified=False)
	hold = frappe.db.count("Issue", {"tms_transport_job": job, "tms_billing_impact": "Hold Billing", "status": ["not in", ("Resolved", "Closed")]})
	status = frappe.db.get_value("Transport Job", job, "billing_status")
	if hold and status in ("Not Billable", "Ready to Bill"):
		frappe.db.set_value("Transport Job", job, "billing_status", "On Hold")
	elif not hold and status == "On Hold":
		frappe.db.set_value("Transport Job", job, "billing_status", "Not Billable")
		_release_if_reached(job)


def _release_if_reached(job_name):
	job = frappe.db.get_value("Transport Job", job_name, ["pod_status", "operational_status"], as_dict=True)
	event = {"POD Verified": job.pod_status == "Verified", "Job Completed": job.operational_status == "Completed"}.get(setting("bill_on"), False)
	if event:
		financial.release_billing(job_name, {"POD Verified": "pod", "Job Completed": "job"}[setting("bill_on")])


# ---- Logistics Checklist (A22) ----------------------------------------------------------------------
def checklist_on_update(doc, method=None):
	"""Critical failure -> dispatch blocked, vehicle In Maintenance, Asset Repair draft (own/leased)."""
	if not hooks_enabled() or not doc.get("tms_vehicle"):
		return
	failed_critical, failed_any = False, False
	tpl_items = {i.line_id: i for i in frappe.get_doc("Logistics Checklist Template", doc.checklist_template).items} if doc.checklist_template else {}
	for row in doc.items:
		if row.result == "Fail":
			failed_any = True
			critical = row.get("critical") or (tpl_items.get(row.template_line_id) and tpl_items[row.template_line_id].blocking) or row.mandatory
			failed_critical = failed_critical or bool(critical)
	result = "Fail" if failed_critical else "Pass with Defects" if failed_any else "Pass"
	updates = {"tms_overall_result": result, "tms_dispatch_blocked": 1 if failed_critical else 0}
	if failed_critical and not doc.tms_asset_repair:
		repair = _repair_draft(doc)
		if repair:
			updates["tms_asset_repair"] = repair
	for k, v in updates.items():
		doc.set(k, v)
	frappe.db.set_value("Logistics Checklist", doc.name, updates, update_modified=False)
	if failed_critical:
		frappe.db.set_value("Vehicle", doc.tms_vehicle, "tms_current_status", "In Maintenance")
	elif doc.tms_dispatch_blocked is False and result != "Fail":
		pass


def _repair_draft(doc):
	v = frappe.db.get_value("Vehicle", doc.tms_vehicle, ["tms_ownership", "tms_asset", "tms_transporter"], as_dict=True)
	if v.tms_ownership in ("Own", "Leased") and v.tms_asset:
		repair = frappe.get_doc({"doctype": "Asset Repair", "asset": v.tms_asset, "failure_date": now_datetime(), "tms_vehicle": doc.tms_vehicle,
								 "tms_service_type": "Inspection Defect", "tms_priority": "High", "tms_source_checklist": doc.name, "tms_vehicle_out_of_service": 1,
								 "description": _("Critical inspection failure on checklist {0}").format(doc.name)})
		repair.flags.ignore_permissions = True
		repair.insert()
		return repair.name
	if v.tms_transporter:
		frappe.get_doc({"doctype": "ToDo", "description": _("Critical inspection failure on {0}; notify transporter {1}.").format(doc.tms_vehicle, v.tms_transporter),
						"reference_type": "Logistics Checklist", "reference_name": doc.name, "priority": "High"}).insert(ignore_permissions=True)
	return None


# ---- Logistics Charge Entry (A25) -----------------------------------------------------------------
def charge_entry_validate(doc, method=None):
	"""Detention/exception lines wait in Pending Approval before billing."""
	if doc.get("source_module") != "TMS" or doc.get("tms_workflow_state") != "Pending Approval":
		return
	if doc.status in ("Submitted", "In Billing Batch", "Invoiced"):
		frappe.throw(_("This charge entry is waiting for approval and cannot be billed yet."))


def charge_entry_after_update(doc, method=None):
	"""Approved entries become billable again when the billing event has been reached."""
	if doc.get("source_module") == "TMS" and doc.get("tms_workflow_state") == "Approved" and doc.status == "Draft":
		job = frappe.db.get_value("Transport Job", {"charge_entry": doc.name}, "name")
		if job and frappe.db.get_value("Transport Job", job, "billing_status") == "Ready to Bill":
			frappe.db.set_value("Logistics Charge Entry", doc.name, "status", "Submitted")


# ---- Vehicle / Driver -----------------------------------------------------------------------------
def doc_row_status(row, reminder_days):
	if row.get("status") in ("Rejected", "Pending Verification") and not row.get("expiry_date"):
		return row.status
	if not row.expiry_date:
		return row.get("status") or "Valid"
	today = getdate(nowdate())
	if getdate(row.expiry_date) < today:
		return "Expired"
	if getdate(row.expiry_date) <= add_days(today, reminder_days):
		return "Expiring"
	return "Valid" if row.get("status") != "Pending Verification" else "Pending Verification"


def apply_document_rows(doc):
	days = cint(setting("document_expiry_reminder_days", 30))
	for row in doc.get("tms_documents") or []:
		if not row.line_id:
			row.line_id = new_id()
		row.status = doc_row_status(row, days) if row.status != "Rejected" else row.status
		_check_type_requirements(row)


def _check_type_requirements(row):
	meta = frappe.get_meta("Logistics Document Type")
	if meta.has_field("expiry_required") and frappe.db.get_value("Logistics Document Type", row.document_type, "expiry_required") and not row.expiry_date:
		frappe.throw(_("Row {0}: Expiry Date is mandatory for {1}.").format(row.idx, row.document_type))
	if meta.has_field("attachment_required") and frappe.db.get_value("Logistics Document Type", row.document_type, "attachment_required") and not row.attachment:
		frappe.throw(_("Row {0}: an attachment is mandatory for {1}.").format(row.idx, row.document_type))


def vehicle_validate(doc, method=None):
	if not hooks_enabled():
		return
	apply_document_rows(doc)
	for c in doc.get("tms_compartments") or []:
		if not c.compartment_id:
			c.compartment_id = new_id()
	master_data.s56_vehicle_disposed(doc)
	if doc.tms_transporter:
		master_data.s55_blocked_party("Supplier", doc.tms_transporter)


def driver_validate(doc, method=None):
	if not hooks_enabled():
		return
	apply_document_rows(doc)
	if doc.tms_hazardous_certified and not doc.tms_hazardous_certificate_expiry:
		frappe.throw(_("DG certificate expiry is mandatory for a certified driver."))


# ---- Purchase Order -------------------------------------------------------------------------------
def po_validate(doc, method=None):
	if not hooks_enabled():
		return
	master_data.s55_blocked_party("Supplier", doc.supplier)
	from quantbit_3pl.ils_tms.common import set_dimensions
	for row in doc.items:
		if row.get("tms_transport_job"):
			set_dimensions(row, row.tms_transport_job)


def po_on_update(doc, method=None):
	"""Tender answer: Accepted copies the transporter's vehicle and driver to a planned trip."""
	if not hooks_enabled() or not doc.get("tms_trip"):
		return
	if doc.tms_tender_status == "Accepted" and not doc.tms_accepted_at:
		doc.db_set("tms_accepted_at", now_datetime(), update_modified=False)
	if doc.tms_tender_status == "Accepted" and doc.tms_vehicle:
		trip = frappe.db.get_value("Transport Trip", doc.tms_trip, ["docstatus", "vehicle", "driver"], as_dict=True)
		if trip and trip.docstatus == 0:
			frappe.db.set_value("Transport Trip", doc.tms_trip, {"vehicle": doc.tms_vehicle, "driver": doc.tms_driver or trip.driver}, update_modified=False)
