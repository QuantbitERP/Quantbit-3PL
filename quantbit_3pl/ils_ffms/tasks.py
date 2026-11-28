"""FFMS scheduled tasks (daily)."""
import frappe
from frappe.utils import getdate, nowdate


def daily():
    today = getdate(nowdate())
    for q in frappe.get_all(
        "Freight Quotation",
        filters={"status": "Sent", "valid_to": ["<", today]},
        pluck="name",
    ):
        frappe.db.set_value("Freight Quotation", q, "status", "Expired")

    for inq in frappe.get_all(
        "Freight Rate Inquiry",
        filters={"status": ["in", ["Open", "Quoted"]], "valid_until": ["<", today]},
        pluck="name",
    ):
        frappe.db.set_value("Freight Rate Inquiry", inq, "status", "Lapsed")
