import frappe
from frappe.database.schema import validate_column_name
from frappe.model.rename_doc import rename_doc
from frappe.model.utils.rename_field import update_property_setters

FIELDS = {
	"Item": (
		"ils_section_1", "ils_charge_category", "ils_rate_basis", "ils_column_1_2", "ils_legacy_charge_code",
	),
	"UOM": ("ils_section_1", "ils_is_package", "ils_column_1_2", "ils_stackable"),
	"Contract": (
		"ils_section_1", "ils_company", "ils_service_type", "ils_column_1_2", "ils_contract_type",
		"ils_billing_profile",
	),
	"Integration Request": (
		"ils_section_1", "ils_direction", "ils_message_type", "ils_endpoint", "ils_column_1_2",
		"ils_idempotency_key", "ils_retry_count", "ils_next_retry_at",
	),
}


def execute():
	pending = []
	for doctype, fieldnames in FIELDS.items():
		columns = set(frappe.db.get_table_columns(doctype))
		for old_fieldname in fieldnames:
			document = frappe.db.exists("Custom Field", {
				"dt": doctype, "fieldname": old_fieldname, "module": "Logistics Core",
			})
			if not document:
				continue

			new_fieldname = f"custom_{old_fieldname}"
			if frappe.db.exists("Custom Field", {"dt": doctype, "fieldname": new_fieldname}) or (
				old_fieldname in columns and new_fieldname in columns
			):
				frappe.throw(f"Cannot rename {doctype}.{old_fieldname}. {new_fieldname} already exists.")

			pending.append((doctype, document, old_fieldname, new_fieldname, old_fieldname in columns))

	for doctype, document, old_fieldname, new_fieldname, rename_column in pending:
		if rename_column:
			validate_column_name(old_fieldname)
			validate_column_name(new_fieldname)
			# MariaDB renames the column in place, preserving its data and indexes.
			frappe.db.sql_ddl(
				f"ALTER TABLE `tab{doctype}` RENAME COLUMN `{old_fieldname}` TO `{new_fieldname}`"
			)

		new_name = f"{doctype}-{new_fieldname}"
		rename_doc(
			"Custom Field", document, new_name,
			force=True, ignore_permissions=True, show_alert=False, rebuild_search=False,
		)
		frappe.db.set_value("Custom Field", new_name, "fieldname", new_fieldname, update_modified=False)
		update_property_setters(doctype, old_fieldname, new_fieldname)
		frappe.clear_cache(doctype=doctype)
