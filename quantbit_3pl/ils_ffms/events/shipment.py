"""FFMS Execution hooks: Freight Schedule, Carrier Booking Confirmation, Freight Shipment."""
import frappe
from frappe import _
from frappe.utils import flt

from quantbit_3pl.ils_ffms.common import (
    check_document_gate,
    create_charge_entry,
    emit_status_event,
    upsert_service_link,
)


def schedule_on_update(doc, method=None):
    """Cascade ETD/ETA updates on Freight Schedule to active Freight Shipments."""
    prev = doc.get_doc_before_save()
    if not prev:
        return
    if prev.get("etd") == doc.get("etd") and prev.get("eta") == doc.get("eta"):
        return
    shipments = frappe.get_all(
        "Freight Shipment",
        filters={"freight_schedule": doc.name, "status": ["not in", ["Completed", "Cancelled"]]},
        fields=["name", "logistics_job"],
    )
    for sh in shipments:
        updates = {}
        if doc.get("etd"):
            updates["etd"] = doc.etd
        if doc.get("eta"):
            updates["eta"] = doc.eta
        if updates:
            frappe.db.set_value("Freight Shipment", sh.name, updates)
        emit_status_event(
            sh.logistics_job,
            "SCHEDULE_CHANGED",
            doc=doc,
            notes=_("Schedule {0} updated ETD/ETA").format(doc.name),
            key=f"FFMS-SCH-{doc.name}-{sh.name}-{doc.etd}",
        )


def shipment_validate(doc, method=None):
    if doc.status in ("Delivered", "Completed"):
        check_document_gate(doc, "Delivery")


def shipment_on_update(doc, method=None):
    """Sync Logistics Job Service Link, Booking status, Charge Entry, and P&L."""
    prev = doc.get_doc_before_save()
    prev_status = prev.status if prev else None
    if doc.status == prev_status:
        return

    job = doc.get("logistics_job")
    if doc.status == "Confirmed":
        if doc.get("freight_booking"):
            bk_status = frappe.db.get_value("Freight Booking", doc.freight_booking, "status")
            if bk_status == "Confirmed":
                frappe.db.set_value("Freight Booking", doc.freight_booking, "status", "Shipment Created")
        upsert_service_link(job, doc.name, status="Active")
        emit_status_event(
            job,
            "SHIPMENT_CREATED",
            doc=doc,
            location=doc.get("origin_port"),
            notes=_("Freight Shipment {0} confirmed").format(doc.name),
            key=f"FFMS-SH-{doc.name}",
        )

    elif doc.status == "Delivered":
        upsert_service_link(job, doc.name, status="Completed")
        emit_status_event(
            job,
            "DELIVERED",
            doc=doc,
            location=doc.get("destination_port"),
            notes=_("Freight Shipment {0} delivered").format(doc.name),
            key=f"FFMS-DEL-{doc.name}",
        )
        _create_shipment_charges(doc)

    elif doc.status == "Completed":
        upsert_service_link(job, doc.name, status="Completed")
        _create_or_update_pnl(doc)


def _create_shipment_charges(doc):
    job = doc.get("logistics_job")
    if not job or not doc.get("freight_booking"):
        return
    quotation = frappe.db.get_value("Freight Booking", doc.freight_booking, "quotation")
    if not quotation:
        return
    q_doc = frappe.get_doc("Freight Quotation", quotation)
    lines = []
    for row in q_doc.get("charge_lines") or []:
        if row.get("charge_code"):
            lines.append({
                "charge_code": row.charge_code,
                "charge_type": "Revenue",
                "quantity": flt(row.get("quantity")) or 1.0,
                "unit_rate": flt(row.get("unit_rate")),
                "currency": q_doc.get("currency"),
                "total_amount": flt(row.get("amount")),
                "source_line_key": f"FFMS-Q-{q_doc.name}-{row.idx}",
            })
    create_charge_entry(job, doc, lines, notes=_("Freight Shipment {0} revenue charges").format(doc.name))


def _create_or_update_pnl(doc):
    if frappe.db.exists("Freight Profit and Loss Statement", {"freight_shipment": doc.name}):
        return
    job = doc.get("logistics_job")
    if not job:
        return
    rev = 0.0
    cost = 0.0
    entries = frappe.get_all("Logistics Charge Entry", filters={"logistics_job": job, "status": ["!=", "Cancelled"]}, pluck="name")
    if entries:
        for line in frappe.get_all(
            "Logistics Charge Line",
            filters={"parent": ["in", entries], "billing_status": ["!=", "Cancelled"]},
            fields=["charge_type", "total_amount"],
        ):
            if line.charge_type == "Revenue":
                rev += flt(line.total_amount)
            elif line.charge_type == "Cost":
                cost += flt(line.total_amount)
    pnl = frappe.new_doc("Freight Profit and Loss Statement")
    pnl.update({
        "freight_shipment": doc.name,
        "logistics_job": job,
        "status": "Draft",
        "total_revenue": rev,
        "total_cost": cost,
        "net_profit": rev - cost,
    })
    pnl.insert(ignore_permissions=True)
