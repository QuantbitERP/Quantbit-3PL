"""Evaluation of core Document Gates for TMS stages (core stores the gate, TMS evaluates it)."""
import frappe
from frappe import _
from frappe.utils import getdate, nowdate

from quantbit_3pl.ils_tms.compat import has_field


def get_gate(doctype, stage):
	return frappe.db.get_value("Document Gate", {"applicable_doctype": doctype, "gate_stage": stage, "active": 1}, "name")


def compliance_ok(rows, doctype_code):
	"""A valid, unexpired compliance document of this type exists in `rows`."""
	for row in rows or []:
		if row.document_type != doctype_code:
			continue
		if row.get("status") in ("Rejected", "Expired"):
			continue
		if row.get("expiry_date") and getdate(row.expiry_date) < getdate(nowdate()):
			continue
		return True
	return False


def missing_for_trip(trip, gate):
	missing = []
	vehicle = frappe.get_doc("Vehicle", trip.vehicle) if trip.vehicle else None
	driver = frappe.get_doc("Driver", trip.driver) if trip.driver else None
	jobs = [a.transport_job for a in trip.get("allocations") or [] if a.transport_job]
	for req in frappe.get_doc("Document Gate", gate).required_documents:
		code = req.document_type
		if not req.mandatory:
			continue
		if code == "POD":
			if not _all_pods_verified(jobs):
				missing.append(code)
		elif code.startswith("DRV-"):
			if code == "DRV-LICENCE" and driver and driver.expiry_date and getdate(driver.expiry_date) >= getdate(nowdate()):
				continue
			if not (driver and compliance_ok(driver.get("tms_documents"), code)):
				missing.append(code)
		elif not (vehicle and compliance_ok(vehicle.get("tms_documents"), code)):
			missing.append(code)
	return missing


def _all_pods_verified(jobs):
	return bool(jobs) and all(
		frappe.db.exists("Proof of Delivery", {"transport_job": j, "docstatus": 1, "pod_status": "Verified"}) for j in jobs)


def missing_for_job(job, gate):
	missing = []
	for req in frappe.get_doc("Document Gate", gate).required_documents:
		if req.mandatory and req.document_type == "POD" and job.pod_required and not _all_pods_verified([job.name]):
			missing.append("POD")
	return missing


def override_exists(doc, gate):
	return bool(frappe.db.exists("Document Gate Override Log", {
		"document_gate": gate, "source_doctype": doc.doctype, "source_document": doc.name}))


def check_gate(doc, stage, status_field="document_gate_status"):
	"""Evaluate the gate; raise unless an override was logged. Sets the status field. Returns missing list."""
	gate = get_gate(doc.doctype, stage)
	if not gate:
		return []
	missing = missing_for_job(doc, gate) if doc.doctype == "Transport Job" else missing_for_trip(doc, gate)
	if not missing:
		doc.set(status_field, "Passed")
		return []
	if override_exists(doc, gate):
		doc.set(status_field, "Overridden")
		return missing
	doc.set(status_field, "Failed")
	frappe.throw(_("Document Gate {0} ({1}) failed. Missing or invalid: {2}. A Transport Operations Manager can override with a reason.")
				 .format(gate, stage, ", ".join(missing)), title=_("Gate Failed"))


@frappe.whitelist()
def override_gate(doctype, name, stage, reason):
	"""Log a gate override. Only Transport Operations Manager / TMS Administrator may do this."""
	if not {"Transport Operations Manager", "TMS Administrator", "System Manager"} & set(frappe.get_roles()):
		frappe.throw(_("Only a Transport Operations Manager can override a gate."), frappe.PermissionError)
	if not (reason or "").strip():
		frappe.throw(_("A reason is required to override a gate."))
	gate = get_gate(doctype, stage)
	if not gate:
		frappe.throw(_("No active Document Gate for {0} / {1}.").format(doctype, stage))
	doc = frappe.get_doc(doctype, name)
	missing = (missing_for_job(doc, gate) if doctype == "Transport Job" else
			   [] if doctype not in ("Transport Trip",) else missing_for_trip(doc, gate))
	log = frappe.get_doc({
		"doctype": "Document Gate Override Log", "document_gate": gate, "approved_by": frappe.session.user,
		"override_at": frappe.utils.now_datetime(), "source_doctype": doctype, "source_document": name,
		"override_reason": reason, "missing_documents": ", ".join(missing),
	}).insert(ignore_permissions=True)
	return log.name
