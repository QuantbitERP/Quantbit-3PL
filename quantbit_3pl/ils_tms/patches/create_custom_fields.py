import frappe

from quantbit_3pl.ils_tms.constants import MODULE
from quantbit_3pl.ils_tms.custom_fields_data import CUSTOM_FIELDS

HRMS_LINKS = {"Expense Claim", "Employee Advance", "Additional Salary", "Salary Component", "Expense Claim Type"}


def execute():
	"""Create tms_ custom fields on standard/core doctypes. Idempotent: an existing field is never touched."""
	for doctype, fields in CUSTOM_FIELDS.items():
		if not frappe.db.exists("DocType", doctype):
			print(f"skip custom fields on {doctype}: DocType missing")
			continue
		meta = frappe.get_meta(doctype)
		anchor = _anchor(meta)
		created = 0
		for df in fields:
			if frappe.db.exists("Custom Field", {"dt": doctype, "fieldname": df["fieldname"]}) or meta.has_field(df["fieldname"]):
				anchor = df["fieldname"]
				continue
			row = dict(df)
			if row.get("fieldtype") == "Link" and row.get("options") in HRMS_LINKS:
				row.update(fieldtype="Data", options=None)
			# explicit insert_after (item rows) wins when the anchor exists
			if row.get("insert_after") and meta.has_field(row["insert_after"]):
				pass
			else:
				row["insert_after"] = anchor
			row["dt"] = doctype
			row["module"] = MODULE
			frappe.get_doc({"doctype": "Custom Field", **row}).insert(ignore_permissions=True)
			anchor = df["fieldname"]
			created += 1
		if created:
			frappe.clear_cache(doctype=doctype)


def _anchor(meta):
	"""Last field of the host form, so the Transport tab/section lands at the end."""
	fields = [f.fieldname for f in meta.fields if f.fieldtype not in ("Column Break",)]
	return fields[-1]
