import frappe

from quantbit_3pl.ils_tms.constants import (
	DOCUMENT_TYPES, EVENT_TYPES, EXPENSE_ITEM_GROUP, ISSUE_PRIORITIES, ISSUE_TYPE,
)


def execute():
	"""Item Group, Issue Type/Priorities, Event Types and Document Types the TMS code relies on."""
	# Item Group "Transport Expenses" sits under the same parent as core's "Logistics Charges".
	if not frappe.db.exists("Item Group", EXPENSE_ITEM_GROUP):
		parent = frappe.db.get_value("Item Group", "Logistics Charges", "parent_item_group") or "All Item Groups"
		frappe.get_doc({"doctype": "Item Group", "item_group_name": EXPENSE_ITEM_GROUP,
						"parent_item_group": parent, "is_group": 0}).insert(ignore_permissions=True)

	if not frappe.db.exists("Issue Type", ISSUE_TYPE):
		frappe.get_doc({"doctype": "Issue Type", "name": ISSUE_TYPE}).insert(ignore_permissions=True)
	for priority in ISSUE_PRIORITIES:
		if not frappe.db.exists("Issue Priority", priority):
			frappe.get_doc({"doctype": "Issue Priority", "name": priority}).insert(ignore_permissions=True)

	for code, name, category in EVENT_TYPES:
		if not frappe.db.exists("Logistics Event Type", code):
			frappe.get_doc({"doctype": "Logistics Event Type", "event_code": code, "event_name": name,
							"active": 1, "event_category": category}).insert(ignore_permissions=True)

	for code, name, category in DOCUMENT_TYPES:
		if not frappe.db.exists("Logistics Document Type", code):
			frappe.get_doc({"doctype": "Logistics Document Type", "document_type_code": code,
							"document_type_name": name, "active": 1, "document_category": category}).insert(ignore_permissions=True)

	# Core Reference Types used when a request's customer reference / PO are copied to the job
	for code, name in (("CUST_REF", "Customer Reference"), ("CUST_PO", "Customer Purchase Order")):
		if frappe.db.exists("DocType", "Logistics Reference Type") and not frappe.db.exists("Logistics Reference Type", code):
			frappe.get_doc({"doctype": "Logistics Reference Type", "reference_type_code": code,
							"reference_type_name": name, "active": 1, "reference_category": "Customer"}).insert(ignore_permissions=True)
