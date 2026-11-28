"""Transport Job hooks: A06 (+ S08, S10, S47, S53, S55, S59)."""
import frappe
from frappe import _
from frappe.utils import cint, flt, now_datetime

from quantbit_3pl import ils_tms
from quantbit_3pl.ils_tms import charges, gates, rates
from quantbit_3pl.ils_tms.common import status_event
from quantbit_3pl.ils_tms.events.transport_request import job_context, resolve_job_sell
from quantbit_3pl.ils_tms.exceptions import financial, master_data, order_intake
from quantbit_3pl.ils_tms.settings import hooks_enabled, setting


def validate(doc, method=None):
	if not hooks_enabled():
		return
	if not doc.job_date:
		doc.job_date = frappe.utils.nowdate()
	if doc.transport_request:
		req = frappe.db.get_value("Transport Request", doc.transport_request, ["logistics_job", "company", "customer", "billing_party", "branch", "segment", "service_profile", "docstatus"], as_dict=True)
		if req.docstatus != 1 and doc.is_new():
			frappe.throw(_("Transport Request {0} must be submitted first.").format(doc.transport_request))
		for field in ("logistics_job", "company", "customer", "branch", "segment", "service_profile"):
			doc.set(field, doc.get(field) or req.get(field))
		doc.billing_party = doc.billing_party or req.billing_party or doc.customer
	if doc.container_number:
		master_data.s59_container_number(doc.container_number)
	master_data.s55_blocked_party("Customer", doc.customer)
	if doc.transporter:
		master_data.s55_blocked_party("Supplier", doc.transporter)
	if doc.docstatus == 0 and not setting("allow_job_without_transport_request") and not doc.transport_request:
		frappe.throw(_("Transport Settings do not allow a job without a Transport Request."))
	_estimates(doc)
	if doc.operational_status == "Cancelled" and not doc.cancellation_reason:
		frappe.throw(_("Cancellation Reason is mandatory."))


def _estimates(doc):
	if doc.charge_entry:
		rows = frappe.get_all("Logistics Charge Line", filters={"parent": doc.charge_entry, "billing_status": ["!=", "Cancelled"]}, fields=["charge_type", "total_amount"])
		doc.estimated_sell_amount = sum(flt(r.total_amount) for r in rows if r.charge_type == "Revenue")
	for row in frappe.get_all("Logistics Charge Line", filters={"source_doctype": "Transport Job", "source_document": doc.name or "", "charge_type": "Cost"}, fields=["total_amount"]):
		doc.estimated_buy_amount = flt(doc.estimated_buy_amount) + flt(row.total_amount)
	financial.s47_currency_margin(doc)


def on_submit(doc, method=None):
	"""A06: Charge Entry (source_module TMS) with freight, fuel and extras; dimensions default into the lines."""
	if not hooks_enabled():
		return
	doc.db_set("operational_status", "Open")
	status_event(doc.logistics_job, "ORDER_RECEIVED", doc, key=f"JOB-{doc.name}", notes=_("Transport Job {0} created").format(doc.name))
	if not cint(setting("auto_create_charge_entries", 0)) or doc.charge_entry:
		return
	results = resolve_job_sell(doc)
	if not results:
		return
	entry = frappe.get_doc({"doctype": "Logistics Charge Entry", "logistics_job": doc.logistics_job, "company": doc.company, "status": "Draft",
							"entry_date": frappe.utils.nowdate(), "source_doctype": "Transport Job", "source_document": doc.name,
							"source_module": "TMS", "segment": doc.segment, "notes": f"TMS revenue lines for {doc.name}"})
	freight_total = 0.0
	for item, best in results.items():
		contract, line = best[0], best[1]
		qty = rates.quantity_for(frappe.db.get_value("Logistics Rate Basis", line.rate_basis, "basis_name") or line.rate_basis, line, doc)
		amount = rates.line_amount(line, qty)
		freight_total += amount
		entry.append("charges", _line(doc, item, qty, line.rate, contract.currency, amount, line.rate_basis, f"SELL-{doc.name}-{line.rate_line_id}", line.uom))
		if cint(setting("auto_calculate_fuel_surcharge", 0)) and line.fuel_surcharge_rule:
			rule = frappe.get_doc("Fuel Surcharge Rule", line.fuel_surcharge_rule)
			pct = rates.fuel_surcharge_percent(rule, doc.planned_pickup or doc.job_date)
			if pct:
				entry.append("charges", _line(doc, rule.charge_item, 1, amount * pct / 100, rule.currency, amount * pct / 100, rule.rate_basis, f"FUEL-{doc.name}-{line.rate_line_id}"))
	entry.flags.ignore_permissions = True
	entry.insert()
	doc.db_set({"charge_entry": entry.name, "sell_currency": next(iter(results.values()))[0].currency, "estimated_sell_amount": sum(flt(c.total_amount) for c in entry.charges)})
	frappe.db.set_value("Transport Request", doc.transport_request, "operational_status", "Confirmed")


def _line(doc, item, qty, rate, currency, amount, basis, key, uom=None):
	return {"charge_code": item, "charge_type": "Revenue", "quantity": flt(qty) or 1, "unit_rate": flt(rate), "currency": currency, "total_amount": flt(amount),
			"rate_basis": basis, "uom": uom, "segment": doc.segment, "billing_status": "Unbilled", "source_doctype": "Transport Job",
			"source_document": doc.name, "source_module": "TMS", "source_line_key": key}


def before_cancel(doc, method=None):
	if hooks_enabled():
		financial.s53_cancel_job(doc)


def on_cancel(doc, method=None):
	if not hooks_enabled():
		return
	if order_intake.s10_cancellation_charge(doc):
		item = frappe.db.get_value("Item", {"item_name": ["like", "%Cancellation%"], "disabled": 0, "is_stock_item": 0}, "name")
		if item and doc.charge_entry:
			charges.add_line(doc, "Revenue", item, 1, 0, doc.sell_currency or frappe.get_cached_value("Company", doc.company, "default_currency"), f"CANCEL-{doc.name}", doc,
							 _("Cancellation charge"), approval=True)
			doc.db_set("cancellation_charge_applied", 1)
	if doc.charge_entry:
		for line in frappe.get_all("Logistics Charge Line", filters={"parent": doc.charge_entry, "billing_status": "Unbilled", "source_line_key": ["not like", "CANCEL-%"]}, pluck="name"):
			frappe.db.set_value("Logistics Charge Line", line, "billing_status", "Cancelled", update_modified=False)
	doc.db_set("operational_status", "Cancelled")
	status_event(doc.logistics_job, "JOB_CANCELLED", doc, key=f"CXL-{doc.name}", notes=doc.cancellation_reason)


def complete_job(job_name):
	"""Move a delivered job to Completed through the Complete gate (POD verified)."""
	job = frappe.get_doc("Transport Job", job_name)
	if job.operational_status not in ("Delivered", "Partially Delivered"):
		return False
	gates.check_gate(job, "Complete")
	job.db_set({"operational_status": "Completed", "document_gate_status": job.document_gate_status})
	financial.release_billing(job.name, "job")
	return True
