"""Writes TMS charge lines into core Logistics Charge Entry (revenue and cost). Idempotent per source_line_key."""
import frappe
from frappe.utils import flt, nowdate


def _entry(job, kind, source_doc, approval=False):
	"""Open (Draft) Charge Entry to receive the line; a new one when the existing entry is already past Draft."""
	if kind == "Revenue" and job.get("charge_entry"):
		status = frappe.db.get_value("Logistics Charge Entry", job.charge_entry, "status")
		if status == "Draft":
			return frappe.get_doc("Logistics Charge Entry", job.charge_entry)
	tag = f"TMS {kind.lower()} lines for {job.name}"
	name = frappe.db.get_value("Logistics Charge Entry", {"logistics_job": job.logistics_job, "status": "Draft", "source_module": "TMS", "notes": tag}, "name")
	if name:
		return frappe.get_doc("Logistics Charge Entry", name)
	return frappe.get_doc({
		"doctype": "Logistics Charge Entry", "logistics_job": job.logistics_job, "company": job.company, "status": "Draft",
		"entry_date": nowdate(), "source_doctype": source_doc.doctype if source_doc else "Transport Job",
		"source_document": source_doc.name if source_doc else job.name, "source_module": "TMS", "segment": job.segment, "notes": tag,
	})


def add_line(job, kind, item, qty, rate, currency, key, source_doc=None, description=None, basis=None, approval=False, amount=None):
	"""Add a charge line unless a line with the same key exists on any entry of the job."""
	if frappe.db.exists("Logistics Charge Line", {"source_line_key": key, "parenttype": "Logistics Charge Entry"}):
		return None
	entry = _entry(job, kind, source_doc, approval)
	entry.append("charges", {
		"charge_code": item, "charge_type": kind, "quantity": flt(qty) or 1, "unit_rate": flt(rate), "currency": currency,
		"total_amount": flt(amount) if amount is not None else flt(qty) * flt(rate), "charge_description": description,
		"rate_basis": basis, "segment": job.segment, "billing_status": "Unbilled", "source_module": "TMS",
		"source_doctype": source_doc.doctype if source_doc else "Transport Job",
		"source_document": source_doc.name if source_doc else job.name, "source_line_key": key,
	})
	if approval:
		entry.tms_workflow_state = "Pending Approval"
	entry.flags.ignore_permissions = True
	entry.save()
	return entry.name


def cancel_lines(source_doctype, source_document):
	"""Cancel (never delete) Unbilled TMS lines created from a source document."""
	for line in frappe.get_all("Logistics Charge Line", filters={"source_doctype": source_doctype, "source_document": source_document,
			"source_module": "TMS", "billing_status": "Unbilled", "parenttype": "Logistics Charge Entry"}, fields=["name"]):
		frappe.db.set_value("Logistics Charge Line", line.name, "billing_status", "Cancelled", update_modified=False)
