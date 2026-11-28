"""CFS Gate hooks: CFS Container Advice, CFS Gate In, CFS Container Damage Report."""
import frappe
from frappe import _
from frappe.utils import cint, flt

from quantbit_3pl.ils_cfs.common import (
    check_document_gate,
    create_charge_entry,
    emit_status_event,
    ensure_logistics_job,
    post_stock_entry,
    resolve_company,
    upsert_service_link,
)


def advice_on_update(doc, method=None):
    prev = doc.get_doc_before_save()
    if prev and prev.status == doc.status:
        return
    if doc.status in ("Sent", "Acknowledged", "Arrived"):
        auto_job = cint(frappe.db.get_single_value("CFS Settings", "auto_create_logistics_job"))
        job = doc.get("logistics_job")
        if auto_job and not job:
            job = ensure_logistics_job(doc)
            if job:
                doc.db_set("logistics_job", job)
        if job:
            upsert_service_link(job, doc.name, status="Active")
            emit_status_event(
                job,
                "CONTAINER_ADVICE_RECEIVED",
                doc=doc,
                notes=_("CFS Container Advice {0} ({1})").format(doc.name, doc.status),
                key=f"CFS-ADV-{doc.name}",
            )


def gate_in_validate(doc, method=None):
    if doc.status == "Gate In Complete":
        check_document_gate(doc, "Gate In")


def gate_in_on_update(doc, method=None):
    prev = doc.get_doc_before_save()
    if prev and prev.status == doc.status:
        return
    if doc.status != "Gate In Complete":
        return

    job = doc.get("logistics_job")
    if job:
        upsert_service_link(job, doc.name, status="Active")

    # Seal discrepancy -> auto-create Damage Report
    if doc.get("seal_status") in ("Broken", "Missing"):
        if not frappe.db.exists("CFS Container Damage Report", {"gate_in": doc.name}):
            dr = frappe.new_doc("CFS Container Damage Report")
            dr.update({
                "gate_in": doc.name,
                "container_number": doc.get("container_number"),
                "damage_category": "Door/Seal",
                "status": "Reported",
                "description": _("Auto-created from Gate In {0}: Seal status {1}").format(doc.name, doc.seal_status),
            })
            dr.insert(ignore_permissions=True)

    # Stock Entry (Material Receipt) when cargo_lines carry item_code + target_warehouse
    company = resolve_company(doc)
    stock_rows = []
    for row in doc.get("cargo_lines") or []:
        if row.get("item_code") and row.get("target_warehouse") and flt(row.get("quantity")) > 0:
            stock_rows.append({
                "item_code": row.item_code,
                "qty": flt(row.quantity),
                "t_warehouse": row.target_warehouse,
            })
    if stock_rows:
        post_stock_entry(company, "Material Receipt", stock_rows, remarks=_("CFS Gate In {0}").format(doc.name))

    emit_status_event(
        job,
        "GATE_IN_COMPLETE",
        doc=doc,
        notes=_("CFS Gate In {0} complete").format(doc.name),
        key=f"CFS-GI-{doc.name}",
    )

    charge_item = frappe.db.get_value("Item", {"item_group": "Logistics Charges"}, "name")
    if job and charge_item:
        create_charge_entry(
            job,
            doc,
            [{
                "charge_code": charge_item,
                "charge_type": "Revenue",
                "quantity": 1,
                "unit_rate": 0,
                "total_amount": 0,
                "source_line_key": f"CFS-GI-{doc.name}",
            }],
            notes=_("Gate In handling for {0}").format(doc.name),
        )
