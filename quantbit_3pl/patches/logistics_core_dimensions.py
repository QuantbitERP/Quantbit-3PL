import frappe
from erpnext.accounts.doctype.accounting_dimension.accounting_dimension import (
	make_dimension_in_accounting_doctypes,
)


def execute():
	for doctype in ("Logistics Segment", "Logistics Job"):
		name = frappe.db.exists("Accounting Dimension", {"document_type": doctype})
		if name:
			dimension = frappe.get_doc("Accounting Dimension", name)
		else:
			dimension = frappe.get_doc({"doctype": "Accounting Dimension", "document_type": doctype})
			dimension.insert(ignore_permissions=True)
		# Apply the standard ERPNext fields during install even if no worker
		# is running yet. ERPNext's queued job can also safely rerun this.
		make_dimension_in_accounting_doctypes(dimension)
		custom_field = f"Journal Entry-{dimension.fieldname}"
		if frappe.db.exists("Custom Field", custom_field):
			frappe.db.set_value("Custom Field", custom_field, "insert_after", "finance_book")
			frappe.clear_cache(doctype="Journal Entry")
