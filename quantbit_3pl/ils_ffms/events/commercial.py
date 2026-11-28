"""FFMS Commercial hooks: Freight Rate Inquiry, Freight Quotation, Freight Booking."""
import frappe
from frappe import _
from frappe.utils import flt, getdate

from quantbit_3pl.ils_ffms.common import emit_status_event, ensure_logistics_job


def quotation_validate(doc, method=None):
    """Auto-calculate quote line totals and validate validity dates."""
    if doc.get("valid_from") and doc.get("valid_to") and getdate(doc.valid_to) < getdate(doc.valid_from):
        frappe.throw(_("Valid To date cannot be earlier than Valid From date."))
    total = 0.0
    for row in doc.get("charge_lines") or []:
        qty = flt(row.get("quantity")) or 1.0
        rate = flt(row.get("unit_rate"))
        row.amount = flt(row.get("amount")) or (qty * rate)
        total += flt(row.amount)
    if doc.meta.has_field("total_amount") and total:
        doc.total_amount = total


def quotation_on_update(doc, method=None):
    """When Quotation is Accepted and linked to Rate Inquiry, mark Inquiry as Converted."""
    if doc.status == "Accepted" and doc.get("rate_inquiry"):
        frappe.db.set_value("Freight Rate Inquiry", doc.rate_inquiry, "status", "Converted")


def booking_validate(doc, method=None):
    if doc.get("quotation"):
        q_status = frappe.db.get_value("Freight Quotation", doc.quotation, "status")
        if q_status in ("Rejected", "Expired"):
            frappe.throw(_("Cannot link a {0} Freight Quotation ({1}).").format(q_status, doc.quotation))


def booking_on_submit(doc, method=None):
    """Create Logistics Job + Parties and record BOOKING_RECEIVED status event."""
    job_name = ensure_logistics_job(doc)
    if job_name and doc.get("logistics_job") != job_name:
        doc.db_set("logistics_job", job_name)
    if doc.status == "Draft":
        doc.db_set("status", "Confirmed")
    emit_status_event(
        job_name or doc.get("logistics_job"),
        "BOOKING_RECEIVED",
        doc=doc,
        location=doc.get("origin_port"),
        notes=_("Freight Booking {0} confirmed").format(doc.name),
        key=f"FFMS-BK-{doc.name}",
    )


def booking_on_cancel(doc, method=None):
    if doc.status != "Cancelled":
        doc.db_set("status", "Cancelled")
    if doc.get("logistics_job"):
        emit_status_event(
            doc.logistics_job,
            "BOOKING_CANCELLED",
            doc=doc,
            notes=_("Freight Booking {0} cancelled").format(doc.name),
            key=f"FFMS-BKC-{doc.name}",
        )
