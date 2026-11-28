"""CFS Storage Accrual & Billing Batch hooks."""
import frappe
from frappe import _
from frappe.utils import flt

from quantbit_3pl.ils_cfs.common import create_charge_entry


def storage_accrual_on_update(doc, method=None):
    prev = doc.get_doc_before_save()
    if prev and prev.status == doc.status:
        return
    if doc.status != "Approved":
        return

    job = doc.get("logistics_job")
    if not job:
        return
    charge_item = frappe.db.get_value("Item", {"item_group": "Logistics Charges"}, "name")
    if not charge_item:
        return

    lines = []
    for row in doc.get("lines") or []:
        amt = flt(row.get("amount"))
        if amt <= 0:
            continue
        lines.append({
            "charge_code": charge_item,
            "charge_type": "Revenue",
            "quantity": flt(row.get("chargeable_days")) or 1.0,
            "unit_rate": flt(row.get("rate")) or amt,
            "total_amount": amt,
            "source_line_key": f"CFS-SA-{doc.name}-{row.idx}",
        })
    create_charge_entry(job, doc, lines, notes=_("CFS Storage Accrual {0}").format(doc.name))


def billing_batch_on_update(doc, method=None):
    if doc.status != "Completed":
        return
    jobs = {line.logistics_job for line in (doc.get("lines") or []) if line.get("logistics_job")}
    for job in jobs:
        for sa in frappe.get_all(
            "CFS Storage Accrual",
            filters={"logistics_job": job, "status": "Approved"},
            pluck="name",
        ):
            frappe.db.set_value("CFS Storage Accrual", sa, "status", "Billed")
