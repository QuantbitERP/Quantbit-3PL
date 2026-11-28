import frappe

from quantbit_3pl.patches import logistics_core_custom_fields


def execute():
	"""Place existing logistics charge fields on Item's standard Details tab."""
	extra_tab = frappe.db.exists(
		"Custom Field",
		{"dt": "Item", "fieldname": "ils_tab_details", "fieldtype": "Tab Break", "module": "Logistics Core"},
	)
	if extra_tab:
		logistics_core_custom_fields.execute()
		frappe.delete_doc("Custom Field", extra_tab, ignore_permissions=True)
