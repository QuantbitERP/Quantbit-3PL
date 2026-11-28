"""CFS scheduled tasks (daily)."""
import frappe
from frappe.utils import getdate, nowdate


def daily():
    today = getdate(nowdate())
    for ro in frappe.get_all(
        "CFS Container Release Order",
        filters={"status": "Issued", "valid_until": ["<", today]},
        pluck="name",
    ):
        frappe.db.set_value("CFS Container Release Order", ro, "status", "Expired")
