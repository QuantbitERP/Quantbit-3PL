"""Own-record access for portal roles (Driver Portal User, Transporter Portal User)."""
import frappe

from quantbit_3pl.ils_tms.constants import PORTAL_ROLES, ROLES


def _portal_only(user):
	roles = set(frappe.get_roles(user))
	if "System Manager" in roles or user == "Administrator":
		return None
	staff = (set(ROLES) - set(PORTAL_ROLES)) & roles
	if staff:
		return None
	return roles & set(PORTAL_ROLES) or None


def _driver_names(user):
	return frappe.get_all("Driver", filters={"tms_portal_user": user}, pluck="name")


def _supplier_names(user):
	return frappe.get_all("Portal User", filters={"user": user, "parenttype": "Supplier"}, pluck="parent")


def _in(values):
	return "(" + ",".join(frappe.db.escape(v) for v in values) + ")" if values else "('')"


def trip_query(user=None):
	user = user or frappe.session.user
	if _portal_only(user) and "Driver Portal User" in _portal_only(user):
		return f"`tabTransport Trip`.driver in {_in(_driver_names(user))}"


def pod_query(user=None):
	user = user or frappe.session.user
	if _portal_only(user) and "Driver Portal User" in _portal_only(user):
		return f"`tabProof of Delivery`.owner = {frappe.db.escape(user)}"


def po_query(user=None):
	user = user or frappe.session.user
	if _portal_only(user) and "Transporter Portal User" in _portal_only(user):
		return f"`tabPurchase Order`.supplier in {_in(_supplier_names(user))} and ifnull(`tabPurchase Order`.tms_trip,'') != ''"


def pi_query(user=None):
	user = user or frappe.session.user
	if _portal_only(user) and "Transporter Portal User" in _portal_only(user):
		return f"`tabPurchase Invoice`.supplier in {_in(_supplier_names(user))} and `tabPurchase Invoice`.tms_is_freight_bill = 1"


def trip_has_permission(doc, user=None, permission_type=None):
	user = user or frappe.session.user
	portal = _portal_only(user)
	if portal and "Driver Portal User" in portal:
		return doc.driver in _driver_names(user)
	return None


def pod_has_permission(doc, user=None, permission_type=None):
	user = user or frappe.session.user
	portal = _portal_only(user)
	if portal and "Driver Portal User" in portal:
		return doc.owner == user or (doc.trip and frappe.db.get_value("Transport Trip", doc.trip, "driver") in _driver_names(user))
	return None


def po_has_permission(doc, user=None, permission_type=None):
	user = user or frappe.session.user
	portal = _portal_only(user)
	if portal and "Transporter Portal User" in portal:
		return doc.supplier in _supplier_names(user) and bool(doc.get("tms_trip"))
	return None


def pi_has_permission(doc, user=None, permission_type=None):
	user = user or frappe.session.user
	portal = _portal_only(user)
	if portal and "Transporter Portal User" in portal:
		return doc.supplier in _supplier_names(user) and bool(doc.get("tms_is_freight_bill"))
	return None
