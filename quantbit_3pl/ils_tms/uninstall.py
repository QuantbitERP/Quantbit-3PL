"""Remove everything TMS seeded that is not owned by a DocType or Custom Field of the module."""
import frappe

from quantbit_3pl.ils_tms.constants import DOCUMENT_TYPES, EVENT_TYPES, EXPENSE_ITEM_GROUP, GATES, ISSUE_TYPE, MODULE, WORKFLOW_NAMES


def before_uninstall():
	for name in WORKFLOW_NAMES:
		if frappe.db.exists("Workflow", name):
			frappe.delete_doc("Workflow", name, force=True, ignore_permissions=True)
	for code, *_rest in GATES:
		frappe.db.delete("Document Gate Override Log", {"document_gate": code})
		if frappe.db.exists("Document Gate", code):
			frappe.delete_doc("Document Gate", code, force=True, ignore_permissions=True)
	# custom fields owned by the module (also removed by Frappe with the module; explicit for cores that re-sync)
	frappe.db.delete("Custom Field", {"module": MODULE})
	for dt, field, values in (("Logistics Event Type", "event_code", [e[0] for e in EVENT_TYPES]),
							  ("Logistics Document Type", "document_type_code", [d[0] for d in DOCUMENT_TYPES])):
		for v in values:
			if frappe.db.exists(dt, v):
				try:
					frappe.delete_doc(dt, v, force=True, ignore_permissions=True)
				except Exception:
					pass
	for dt, name in (("Issue Type", ISSUE_TYPE), ("Item Group", EXPENSE_ITEM_GROUP)):
		if frappe.db.exists(dt, name):
			try:
				frappe.delete_doc(dt, name, force=True, ignore_permissions=True)
			except Exception:
				pass
	from quantbit_3pl.ils_tms.constants import ROLES
	for role in ROLES:
		if frappe.db.get_value("Role", role, "is_custom"):
			frappe.db.delete("Has Role", {"role": role})
			frappe.db.delete("Role", {"name": role})
	frappe.clear_cache()
