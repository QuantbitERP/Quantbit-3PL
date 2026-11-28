import frappe

from quantbit_3pl.ils_tms.constants import PORTAL_ROLES, ROLES


def execute():
	"""pre_model_sync: roles must exist before DocType permissions reference them."""
	for role in ROLES:
		if frappe.db.exists("Role", role):
			continue
		frappe.get_doc({
			"doctype": "Role", "role_name": role, "desk_access": 0 if role in PORTAL_ROLES else 1,
			"is_custom": 1,
		}).insert(ignore_permissions=True)
