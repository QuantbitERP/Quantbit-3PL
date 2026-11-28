"""Detects which logistics_core v0.3 prerequisites and optional apps are present.

TMS never modifies logistics_core. Code that depends on a missing prerequisite asks here first.
"""
import frappe


def has_field(doctype, fieldname):
	return bool(frappe.get_meta(doctype).has_field(fieldname))


def has_doctype(doctype):
	return bool(frappe.db.exists("DocType", doctype))


def hrms_installed():
	return "hrms" in frappe.get_installed_apps() or has_doctype("Expense Claim")


def core_status():
	"""Return {prerequisite: bool} for the v0.3 table of the spec."""
	meta = frappe.get_meta
	location_types = (meta("Logistics Location").get_field("location_type").options or "").split("\n")
	item_cat = meta("Item").get_field("custom_ils_charge_category")
	item_options = (item_cat.options or "").split("\n") if item_cat else []
	return {
		"location_types": all(t in location_types for t in ("Customer Site", "Depot", "Toll Post")),
		"location_address": has_field("Logistics Location", "address"),
		"document_type_applies_to": has_field("Logistics Document Type", "applies_to"),
		"document_type_expiry_fields": all(has_field("Logistics Document Type", f) for f in (
			"expiry_required", "blocking_on_expiry", "reminder_days_before_expiry", "attachment_required", "verification_required")),
		"checklist_template_item_fields": all(has_field("Logistics Checklist Item Template", f) for f in (
			"result_type", "min_value", "max_value", "uom", "critical", "photo_required_on_failure")),
		"checklist_job_optional": not meta("Logistics Checklist").get_field("logistics_job").reqd,
		"checklist_item_fields": all(has_field("Logistics Checklist Item", f) for f in ("measured_value", "uom", "critical")),
		"status_event_fields": all(has_field("Logistics Status Event", f) for f in (
			"event_source", "reported_at", "latitude", "longitude", "customer_visible")),
		"charge_entry_workflow": bool(frappe.db.exists("Workflow", {"document_type": "Logistics Charge Entry", "is_active": 1})),
		"item_charge_categories": all(c in item_options for c in ("Fuel", "Toll", "Driver Cost", "Detention", "Cancellation")),
	}
