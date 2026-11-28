"""FFMS Billing & D&D hooks."""
import frappe
from frappe import _
from frappe.utils import flt

from quantbit_3pl.ils_ffms.common import create_charge_entry


def dd_on_update(doc, method=None):
    prev = doc.get_doc_before_save()
    if prev and prev.status == doc.status:
        return
    if doc.status == "Billed" and doc.get("logistics_job") and flt(doc.get("total_amount")) > 0:
        dd_item = frappe.db.get_value("Item", {"item_group": "Logistics Charges"}, "name")
        if dd_item:
            create_charge_entry(
                doc.logistics_job,
                doc,
                [{
                    "charge_code": dd_item,
                    "charge_type": "Revenue",
                    "quantity": 1,
                    "unit_rate": flt(doc.total_amount),
                    "total_amount": flt(doc.total_amount),
                    "source_line_key": f"FFMS-DD-{doc.name}",
                }],
                notes=_("Demurrage/Detention {0}").format(doc.name),
            )


def billing_batch_on_update(doc, method=None):
    """When Logistics Billing Batch completes, mark linked FFMS P&L as Invoiced."""
    if doc.status != "Completed":
        return
    jobs = set()
    for line in doc.get("lines") or []:
        if line.get("logistics_job"):
            jobs.add(line.logistics_job)
    for job in jobs:
        for pnl in frappe.get_all(
            "Freight Profit and Loss Statement",
            filters={"logistics_job": job, "status": "Confirmed"},
            pluck="name",
        ):
            frappe.db.set_value("Freight Profit and Loss Statement", pnl, "status", "Invoiced")
