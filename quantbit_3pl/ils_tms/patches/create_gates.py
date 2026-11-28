import frappe

from quantbit_3pl.ils_tms.constants import GATES


def execute():
	"""Document Gate records replace the boolean flags of v0.1 (dispatch, close, job completion)."""
	for code, name, doctype, stage, requirements in GATES:
		if frappe.db.exists("Document Gate", code):
			continue
		frappe.get_doc({
			"doctype": "Document Gate", "gate_code": code, "gate_name": name, "active": 1,
			"applicable_doctype": doctype, "gate_stage": stage,
			"required_documents": [
				{"document_type": dt, "mandatory": mandatory, "line_id": f"{code}-{dt}"} for dt, mandatory in requirements
				if frappe.db.exists("Logistics Document Type", dt)
			],
		}).insert(ignore_permissions=True)
