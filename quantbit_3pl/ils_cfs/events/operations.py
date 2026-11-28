"""CFS Yard Operations hooks: Destuffing Order, Cargo Receipt, LCL Consolidation, Stuffing Order."""
import frappe
from frappe import _
from frappe.utils import flt

from quantbit_3pl.ils_cfs.common import (
    create_charge_entry,
    emit_status_event,
    post_stock_entry,
    resolve_company,
)


def destuffing_on_update(doc, method=None):
    prev = doc.get_doc_before_save()
    if prev and prev.status == doc.status:
        return
    if doc.status != "Completed":
        return

    company = resolve_company(doc)
    stock_rows = []
    for row in doc.get("items") or []:
        if row.get("item_code") and row.get("source_warehouse") and row.get("target_warehouse") and flt(row.get("quantity")) > 0:
            stock_rows.append({
                "item_code": row.item_code,
                "qty": flt(row.quantity),
                "s_warehouse": row.source_warehouse,
                "t_warehouse": row.target_warehouse,
            })
    if stock_rows:
        post_stock_entry(company, "Material Transfer", stock_rows, remarks=_("CFS Destuffing {0}").format(doc.name))

    emit_status_event(
        doc.get("logistics_job"),
        "DESTUFFED",
        doc=doc,
        notes=_("CFS Destuffing Order {0} completed").format(doc.name),
        key=f"CFS-DST-{doc.name}",
    )


def stuffing_on_update(doc, method=None):
    prev = doc.get_doc_before_save()
    if prev and prev.status == doc.status:
        return
    if doc.status not in ("Stuffed", "Sealed"):
        return

    if doc.status == "Stuffed":
        company = resolve_company(doc)
        stock_rows = []
        for row in doc.get("items") or []:
            if row.get("item_code") and row.get("source_warehouse") and row.get("target_warehouse") and flt(row.get("quantity")) > 0:
                stock_rows.append({
                    "item_code": row.item_code,
                    "qty": flt(row.quantity),
                    "s_warehouse": row.source_warehouse,
                    "t_warehouse": row.target_warehouse,
                })
        if stock_rows:
            post_stock_entry(company, "Material Transfer", stock_rows, remarks=_("CFS Stuffing {0}").format(doc.name))

        if doc.get("lcl_consolidation") and frappe.db.exists("CFS LCL Consolidation", doc.lcl_consolidation):
            frappe.db.set_value("CFS LCL Consolidation", doc.lcl_consolidation, "status", "Stuffed")

        emit_status_event(
            doc.get("logistics_job"),
            "STUFFED",
            doc=doc,
            notes=_("CFS Stuffing Order {0} stuffed").format(doc.name),
            key=f"CFS-STF-{doc.name}",
        )
        charge_item = frappe.db.get_value("Item", {"item_group": "Logistics Charges"}, "name")
        if doc.get("logistics_job") and charge_item:
            create_charge_entry(
                doc.logistics_job,
                doc,
                [{
                    "charge_code": charge_item,
                    "charge_type": "Revenue",
                    "quantity": 1,
                    "unit_rate": 0,
                    "total_amount": 0,
                    "source_line_key": f"CFS-STF-{doc.name}",
                }],
                notes=_("Stuffing charges for {0}").format(doc.name),
            )
