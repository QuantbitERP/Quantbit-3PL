import frappe
from frappe import _


def validate_charge_item(doc, method=None):
	if doc.item_group != "Logistics Charges":
		return

	if doc.is_stock_item:
		frappe.throw(_("Logistics charge items must be service items. Clear Maintain Stock."))
	if not doc.custom_ils_charge_category:
		frappe.throw(_("Charge Category is required for logistics charge items."))


def validate_logistics_contract(doc, method=None):
	if any(doc.get(field) for field in (
		"custom_ils_company", "custom_ils_contract_type", "custom_ils_service_type", "custom_ils_billing_profile",
	)):
		if not doc.custom_ils_company or not doc.custom_ils_contract_type:
			frappe.throw(_("Company and Contract Type are required for logistics contracts."))


def validate_logistics_message(doc, method=None):
	if any(doc.get(field) for field in (
		"custom_ils_message_type", "custom_ils_endpoint", "custom_ils_idempotency_key", "custom_ils_retry_count", "custom_ils_next_retry_at",
	)):
		if not doc.custom_ils_direction:
			frappe.throw(_("Direction is required for logistics messages."))
