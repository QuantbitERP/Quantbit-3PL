"""CFS Customs, Release Order, DO Amendment, Delivery & Gate-Out hooks."""
import frappe
from frappe import _
from frappe.utils import flt

from quantbit_3pl.ils_cfs.common import (
    check_document_gate,
    create_charge_entry,
    emit_status_event,
    post_stock_entry,
    resolve_company,
    upsert_service_link,
)


def customs_on_update(doc, method=None):
    prev = doc.get_doc_before_save()
    if prev and prev.status == doc.status:
        return
    if doc.status == "Out of Charge":
        emit_status_event(
            doc.get("logistics_job"),
            "CUSTOMS_CLEARED",
            doc=doc,
            notes=_("CFS Customs Entry {0} Out of Charge").format(doc.name),
            key=f"CFS-CUST-{doc.name}",
        )


def release_order_validate(doc, method=None):
    if doc.status != "Issued":
        return
    if doc.get("customs_entry"):
        ce_status = frappe.db.get_value("CFS Customs Entry", doc.customs_entry, "status")
        if ce_status != "Out of Charge":
            frappe.throw(_("Cannot issue Release Order: Customs Entry {0} is {1}, expected Out of Charge.").format(doc.customs_entry, ce_status))
    check_document_gate(doc, "Release")


def release_order_on_update(doc, method=None):
    prev = doc.get_doc_before_save()
    if prev and prev.status == doc.status:
        return
    if doc.status == "Issued":
        emit_status_event(
            doc.get("logistics_job"),
            "DO_ISSUED",
            doc=doc,
            notes=_("CFS Container Release Order {0} issued").format(doc.name),
            key=f"CFS-DO-{doc.name}",
        )


def do_amendment_on_update(doc, method=None):
    prev = doc.get_doc_before_save()
    if prev and prev.status == doc.status:
        return
    if doc.status == "Approved" and doc.get("release_order"):
        if doc.amendment_type == "Cancellation":
            frappe.db.set_value("CFS Container Release Order", doc.release_order, "status", "Cancelled")
        elif doc.amendment_type == "Validity Extension" and doc.get("new_valid_until"):
            frappe.db.set_value("CFS Container Release Order", doc.release_order, "valid_until", doc.new_valid_until)


def gate_out_validate(doc, method=None):
    if doc.status == "Gate Out Complete":
        check_document_gate(doc, "Gate Out")


def gate_out_on_update(doc, method=None):
    prev = doc.get_doc_before_save()
    if prev and prev.status == doc.status:
        return
    if doc.status != "Gate Out Complete":
        return

    if doc.get("release_order") and frappe.db.exists("CFS Container Release Order", doc.release_order):
        frappe.db.set_value("CFS Container Release Order", doc.release_order, "status", "Used")

    if doc.get("cargo_delivery") and frappe.db.exists("CFS Cargo Delivery", doc.cargo_delivery):
        frappe.db.set_value("CFS Cargo Delivery", doc.cargo_delivery, "status", "Delivered")

    company = resolve_company(doc)
    stock_rows = []
    for row in doc.get("items") or []:
        if row.get("item_code") and row.get("source_warehouse") and flt(row.get("quantity")) > 0:
            stock_rows.append({
                "item_code": row.item_code,
                "qty": flt(row.quantity),
                "s_warehouse": row.source_warehouse,
            })
    if stock_rows:
        post_stock_entry(company, "Material Issue", stock_rows, remarks=_("CFS Gate Out {0}").format(doc.name))

    job = doc.get("logistics_job")
    if job:
        upsert_service_link(job, doc.name, status="Completed")
        emit_status_event(
            job,
            "GATE_OUT_COMPLETE",
            doc=doc,
            notes=_("CFS Gate Out {0} complete").format(doc.name),
            key=f"CFS-GO-{doc.name}",
        )
        charge_item = frappe.db.get_value("Item", {"item_group": "Logistics Charges"}, "name")
        if charge_item:
            create_charge_entry(
                job,
                doc,
                [{
                    "charge_code": charge_item,
                    "charge_type": "Revenue",
                    "quantity": 1,
                    "unit_rate": 0,
                    "total_amount": 0,
                    "source_line_key": f"CFS-GO-{doc.name}",
                }],
                notes=_("Gate Out handling for {0}").format(doc.name),
            )
