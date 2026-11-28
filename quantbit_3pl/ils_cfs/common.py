"""Shared ERPNext-standard helpers for CFS event handlers."""
import frappe
from frappe import _
from frappe.utils import flt, now_datetime, nowdate


def resolve_company(doc=None):
    if doc and doc.get("company"):
        return doc.company
    return (
        frappe.defaults.get_user_default("Company")
        or frappe.db.get_single_value("Global Defaults", "default_company")
        or frappe.db.get_value("Company", {}, "name")
    )


def resolve_currency(company=None):
    if company:
        curr = frappe.db.get_value("Company", company, "default_currency")
        if curr:
            return curr
    return frappe.db.get_single_value("Global Defaults", "default_currency") or "INR"


def emit_status_event(logistics_job, event_code, doc=None, location=None, notes=None, key=None):
    """Idempotently record a Logistics Status Event when Event Type exists."""
    if not logistics_job or not frappe.db.exists("Logistics Job", logistics_job):
        return None
    if not frappe.db.exists("Logistics Event Type", event_code):
        return None
    tag = f"[{key}] " if key else ""
    if key and frappe.db.exists(
        "Logistics Status Event",
        {"logistics_job": logistics_job, "event_type": event_code, "notes": ["like", f"{tag}%"]},
    ):
        return None
    event = frappe.new_doc("Logistics Status Event")
    event.update({
        "logistics_job": logistics_job,
        "event_type": event_code,
        "event_datetime": now_datetime(),
        "location": location,
        "source_doctype": doc.doctype if doc else None,
        "source_document": doc.name if doc else None,
        "segment": frappe.db.get_value("Logistics Job", logistics_job, "segment"),
        "recorded_by": frappe.session.user,
        "notes": f"{tag}{notes or ''}".strip(),
    })
    event.insert(ignore_permissions=True)
    return event.name


def ensure_logistics_job(doc, job_type="Import"):
    """Create or return linked Logistics Job for a CFS Container Advice."""
    if doc.get("logistics_job") and frappe.db.exists("Logistics Job", doc.logistics_job):
        return doc.logistics_job
    company = resolve_company(doc)
    service_type = frappe.db.get_value("Logistics Service Type", {}, "name")
    customer = doc.get("customer") or frappe.db.get_value("Customer", {}, "name")
    if not (company and service_type and customer):
        return None
    job = frappe.new_doc("Logistics Job")
    job.update({
        "job_type": job_type,
        "status": "Open",
        "company": company,
        "service_type": service_type,
        "customer": customer,
        "expected_start_date": nowdate(),
        "notes": _("Auto-created from CFS Container Advice {0}").format(doc.name),
    })
    job.insert(ignore_permissions=True)
    return job.name


def upsert_service_link(logistics_job, service_reference, status="Active"):
    if not logistics_job or not frappe.db.exists("Logistics Job", logistics_job):
        return
    job = frappe.get_doc("Logistics Job", logistics_job)
    for row in job.get("services") or []:
        if row.service_reference == service_reference:
            if row.status != status:
                row.status = status
                job.save(ignore_permissions=True)
            return
    if not job.service_type:
        return
    job.append("services", {
        "service_type": job.service_type,
        "service_reference": service_reference,
        "status": status,
        "segment": job.segment,
    })
    job.save(ignore_permissions=True)


def create_charge_entry(logistics_job, source_doc, lines, notes=None):
    """Idempotently create a Logistics Charge Entry for CFS."""
    if not logistics_job or not lines:
        return None
    existing = frappe.db.get_value(
        "Logistics Charge Entry",
        {
            "logistics_job": logistics_job,
            "source_doctype": source_doc.doctype,
            "source_document": source_doc.name,
            "source_module": "CFS",
            "status": ["!=", "Cancelled"],
        },
        "name",
    )
    if existing:
        return existing
    company = resolve_company(source_doc) or frappe.db.get_value("Logistics Job", logistics_job, "company")
    currency = resolve_currency(company)
    entry = frappe.new_doc("Logistics Charge Entry")
    entry.update({
        "logistics_job": logistics_job,
        "company": company,
        "status": "Draft",
        "entry_date": nowdate(),
        "source_doctype": source_doc.doctype,
        "source_document": source_doc.name,
        "source_module": "CFS",
        "notes": notes or _("CFS charges for {0} {1}").format(source_doc.doctype, source_doc.name),
    })
    for row in lines:
        if not row.get("charge_code"):
            continue
        qty = flt(row.get("quantity")) or 1.0
        rate = flt(row.get("unit_rate"))
        amt = flt(row.get("total_amount")) or (qty * rate)
        entry.append("charges", {
            "charge_code": row["charge_code"],
            "charge_type": row.get("charge_type") or "Revenue",
            "quantity": qty,
            "unit_rate": rate,
            "currency": row.get("currency") or currency,
            "total_amount": amt,
            "billing_status": "Unbilled",
            "source_doctype": source_doc.doctype,
            "source_document": source_doc.name,
            "source_module": "CFS",
            "source_line_key": row.get("source_line_key"),
        })
    if not entry.charges:
        return None
    entry.insert(ignore_permissions=True)
    return entry.name


def check_document_gate(doc, stage):
    gate = frappe.db.get_value(
        "Document Gate",
        {"applicable_doctype": doc.doctype, "gate_stage": stage, "active": 1},
        "name",
    )
    if not gate:
        return
    if frappe.db.exists(
        "Document Gate Override Log",
        {"document_gate": gate, "source_doctype": doc.doctype, "source_document": doc.name},
    ):
        return
    gate_doc = frappe.get_doc("Document Gate", gate)
    job = doc.get("logistics_job")
    missing = []
    for req in gate_doc.get("required_documents") or []:
        if not req.mandatory:
            continue
        if job and frappe.db.exists(
            "Logistics Job Document",
            {"parent": job, "document_type": req.document_type},
        ):
            continue
        missing.append(req.document_type)
    if missing:
        frappe.throw(
            _("Document Gate {0} ({1}) blocked {2}: missing {3}").format(
                gate, stage, doc.name, ", ".join(missing)
            )
        )


def post_stock_entry(company, purpose, items, remarks=None):
    """Create and submit an ERPNext Stock Entry when valid item & warehouse rows are provided."""
    if not (company and items):
        return None
    se = frappe.new_doc("Stock Entry")
    se.stock_entry_type = purpose
    se.company = company
    se.remarks = remarks or ""
    for row in items:
        if not row.get("item_code"):
            continue
        se.append("items", row)
    if not se.items:
        return None
    se.insert(ignore_permissions=True)
    se.submit()
    return se.name
