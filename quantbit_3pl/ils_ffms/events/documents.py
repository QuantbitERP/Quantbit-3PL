"""FFMS Documentation & Customs hooks: HBL/HAWB, MBL/MAWB, Customs Declaration."""
import frappe
from frappe import _

from quantbit_3pl.ils_ffms.common import emit_status_event


def hbl_on_update(doc, method=None):
    prev = doc.get_doc_before_save()
    if prev and prev.status == doc.status:
        return
    if doc.status == "Issued":
        if doc.get("document_number") and frappe.db.exists("Freight Document Number", doc.document_number):
            frappe.db.set_value("Freight Document Number", doc.document_number, "status", "Issued")
        emit_status_event(
            doc.get("logistics_job"),
            "DOCUMENT_ISSUED",
            doc=doc,
            notes=_("{0} {1} issued").format(doc.document_type, doc.name),
            key=f"FFMS-DOC-{doc.name}",
        )
    elif doc.status == "Surrendered" and doc.get("document_number"):
        if frappe.db.exists("Freight Document Number", doc.document_number):
            frappe.db.set_value("Freight Document Number", doc.document_number, "status", "Surrendered")


def mbl_on_update(doc, method=None):
    prev = doc.get_doc_before_save()
    if prev and prev.status == doc.status:
        return
    if doc.status == "Verified" and doc.get("freight_shipment"):
        job = frappe.db.get_value("Freight Shipment", doc.freight_shipment, "logistics_job")
        emit_status_event(
            job,
            "MBL_RECEIVED",
            doc=doc,
            notes=_("{0} {1} verified").format(doc.document_type, doc.name),
            key=f"FFMS-MBL-{doc.name}",
        )


def customs_on_update(doc, method=None):
    prev = doc.get_doc_before_save()
    if prev and prev.status == doc.status:
        return
    if doc.status == "Cleared":
        job = doc.get("logistics_job") or (
            frappe.db.get_value("Freight Shipment", doc.freight_shipment, "logistics_job")
            if doc.get("freight_shipment")
            else None
        )
        emit_status_event(
            job,
            "CUSTOMS_CLEARED",
            doc=doc,
            notes=_("Freight Customs Declaration {0} cleared").format(doc.name),
            key=f"FFMS-CUST-{doc.name}",
        )
