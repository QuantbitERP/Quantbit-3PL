"""Trip Settlement hooks: A20 (+ S50, S51)."""
import frappe
from frappe import _
from frappe.utils import cint, flt, getdate, nowdate

from quantbit_3pl import ils_tms
from quantbit_3pl import ils_tms as _pkg  # noqa
from quantbit_3pl.ils_tms import charges, gates
from quantbit_3pl.ils_tms.compat import hrms_installed
from quantbit_3pl.ils_tms.exceptions import financial
from quantbit_3pl.ils_tms.settings import hooks_enabled, setting


def refresh_checks(doc):
	trip = frappe.get_doc("Transport Trip", doc.trip)
	doc.company, doc.trip_type, doc.transporter, doc.vehicle, doc.driver = trip.company, trip.trip_type, trip.transporter, trip.vehicle, trip.driver
	doc.actual_distance, doc.fuel_consumed = trip.actual_distance, trip.fuel_consumed
	totals = {"Fuel": 0.0, "Toll": 0.0, "Driver Allowance": 0.0, "all": 0.0, "driver_cash": 0.0, "unapproved": 0.0}
	for e in trip.expenses:
		amount = flt(e.company_currency_amount or e.amount)
		category = frappe.db.get_value("Item", e.expense_item, "tms_expense_category")
		if e.line_approval == "Rejected":
			continue
		if e.line_approval != "Approved":
			totals["unapproved"] += amount
		totals["all"] += amount
		if category in totals:
			totals[category] += amount
		if e.paid_by == "Driver Cash":
			totals["driver_cash"] += amount
	doc.driver_expenses, doc.fuel_cost, doc.toll_cost, doc.driver_allowance = totals["driver_cash"], totals["Fuel"], totals["Toll"], totals["Driver Allowance"]
	doc.unapproved_expenses = totals["unapproved"]
	doc.driver_balance = flt(doc.driver_advance) - totals["driver_cash"] - 0.0
	po_total = flt(frappe.db.get_value("Purchase Order", trip.transporter_trip_order, "base_grand_total")) if trip.transporter_trip_order else 0
	doc.purchase_order = trip.transporter_trip_order
	doc.transporter_payable = po_total
	doc.total_trip_cost = po_total + totals["all"]
	rev = frappe.db.sql("""select coalesce(sum(l.total_amount),0) from `tabLogistics Charge Line` l join `tabTransport Job` j on j.charge_entry=l.parent
		join `tabTransport Trip Allocation` a on a.transport_job=j.name where a.parent=%s and l.charge_type='Revenue' and l.billing_status!='Cancelled'""", trip.name)[0][0]
	doc.customer_revenue = flt(rev)
	det = frappe.db.sql("""select l.charge_type, coalesce(sum(l.total_amount),0) from `tabLogistics Charge Line` l where l.source_doctype='Transport Trip'
		and l.source_document=%s and l.source_line_key like 'DET-%%' group by l.charge_type""", trip.name)
	doc.detention_revenue = flt(next((a for t, a in det if t == "Revenue"), 0))
	doc.detention_cost = flt(next((a for t, a in det if t == "Cost"), 0))
	doc.pod_completeness_status = trip.pod_completeness_status
	doc.document_gate_status = trip.document_gate_status if trip.document_gate_status in ("Passed", "Failed", "Overridden") else "Passed"
	checklist = trip.post_trip_checklist and frappe.db.get_value("Logistics Checklist", trip.post_trip_checklist, ["status", "tms_dispatch_blocked"], as_dict=True)
	doc.checklist_status = "Pending" if checklist and checklist.status != "Completed" else "Failed" if checklist and checklist.tms_dispatch_blocked else "Passed"
	doc.expense_approval_status = "Approved" if not totals["unapproved"] else "Pending"
	pending_det = frappe.db.count("Logistics Charge Line", {"source_doctype": "Transport Trip", "source_document": trip.name, "source_line_key": ["like", "DET-%"]}) and \
		frappe.db.exists("Logistics Charge Entry", {"tms_workflow_state": "Pending Approval", "name": ["in", frappe.get_all("Logistics Charge Line", filters={"source_document": trip.name, "parenttype": "Logistics Charge Entry"}, pluck="parent") or [""]]})
	doc.detention_status = "Pending Approval" if pending_det else ("Approved" if (doc.detention_revenue or doc.detention_cost) else "None")
	doc.cost_allocation_status = trip.cost_allocation_status
	doc.transporter_bill_status = "Not Applicable" if trip.trip_type == "Own Fleet" else (
		"Billed" if frappe.db.exists("Purchase Invoice Item", {"purchase_order": trip.transporter_trip_order, "docstatus": 1}) else "Accrued" if frappe.db.exists("Logistics Cost Accrual", {"status": "Posted"}) and False else "Awaited")
	doc.open_exceptions = frappe.db.count("Issue", {"tms_trip": trip.name, "status": ["not in", ("Resolved", "Closed")]})


def validate(doc, method=None):
	if not hooks_enabled():
		return
	refresh_checks(doc)
	if doc.docstatus == 0 and doc.settlement_status not in ("Ready", "Settled"):
		doc.settlement_status = "Draft" if not doc.get_doc_before_save() else doc.settlement_status
	ok = (doc.pod_completeness_status == "Complete" and doc.checklist_status != "Failed" and doc.expense_approval_status == "Approved"
		  and doc.detention_status != "Pending Approval" and doc.cost_allocation_status in ("Allocated", "Posted") and not doc.open_exceptions)
	if doc.settlement_status == "Ready" and not ok:
		frappe.msgprint(_("Checks are still failing; the settlement cannot be settled until they pass or are overridden."), indicator="orange")


def _checks_failed(doc):
	return [label for label, bad in (
		(_("POD completeness"), doc.pod_completeness_status != "Complete"), (_("Checklist"), doc.checklist_status == "Failed"),
		(_("Expense approval"), doc.expense_approval_status != "Approved"), (_("Detention approval"), doc.detention_status == "Pending Approval"),
		(_("Cost allocation"), doc.cost_allocation_status not in ("Allocated", "Posted")), (_("Open exceptions"), bool(doc.open_exceptions))) if bad]


def before_submit(doc, method=None):
	if not hooks_enabled():
		return
	refresh_checks(doc)
	financial.s50_driver_advance(doc)
	failed = _checks_failed(doc)
	gate = gates.get_gate("Transport Trip", "Close")
	if failed and not (gate and gates.override_exists(doc, gate)):
		frappe.throw(_("Settlement is blocked: {0}. Fix them or log a Document Gate override.").format(", ".join(failed)))
	doc.settlement_status = "Settled"


def on_submit(doc, method=None):
	"""A20: allowance lines, payments (HRMS only), billable expenses -> revenue lines, trip Settled."""
	if not hooks_enabled():
		return
	trip = frappe.get_doc("Transport Trip", doc.trip)
	_allowance_lines(trip)
	for e in trip.expenses:
		if e.billable_to_customer and e.transport_job and e.line_approval == "Approved":
			job = frappe.get_doc("Transport Job", e.transport_job)
			rebill = frappe.db.get_value("Item", e.expense_item, "tms_rebill_item")
			if rebill:
				name = charges.add_line(job, "Revenue", rebill, 1, e.amount, e.currency, f"REBILL-{e.trip_expense_id}", trip, e.description or _("Re-billed expense"), amount=e.amount)
				if name:
					frappe.db.set_value("Transport Trip Expense", e.name, "charge_entry", name)
	if not hrms_installed() and flt(doc.driver_allowance):
		frappe.msgprint(_("HRMS is not installed: pay the driver allowance and reimbursements manually."), indicator="orange")
	frappe.db.set_value("Transport Trip", trip.name, {"settlement_status": "Settled", "trip_settlement": doc.name})
	if trip.trip_status == "Completed":
		from quantbit_3pl.ils_tms.events.transport_trip import close_trip
		try:
			close_trip(trip.name)
		except frappe.ValidationError:
			pass


def _allowance_lines(trip):
	"""Apply Driver Allowance Rule and write allowance rows (paid_by Driver Cash) once."""
	if any(e.get("description", "") and str(e.description).startswith("Allowance:") for e in trip.expenses):
		return
	dtype = frappe.db.get_value("Driver", trip.driver, "tms_driver_type")
	rules = frappe.get_all("Driver Allowance Rule", filters={"active": 1, "effective_from": ["<=", nowdate()]}, fields=["*"])
	hours = (frappe.utils.get_datetime(trip.actual_end or trip.planned_end) - frappe.utils.get_datetime(trip.actual_start or trip.planned_start)).total_seconds() / 3600 if trip.planned_start else 0
	for r in rules:
		if r.effective_to and getdate(r.effective_to) < getdate(nowdate()):
			continue
		if (r.company and r.company != trip.company) or (r.route and r.route != trip.route) or (r.vehicle_type and r.vehicle_type != trip.vehicle_type):
			continue
		if r.driver_type and r.driver_type != dtype:
			continue
		if flt(r.minimum_hours) and hours < flt(r.minimum_hours):
			continue
		if flt(r.minimum_distance) and flt(trip.actual_distance) < flt(r.minimum_distance):
			continue
		qty = flt(trip.actual_distance) if "km" in (r.rate_basis or "").lower() else 1
		trip.append("expenses", {"expense_item": r.expense_item, "expense_date": nowdate(), "paid_by": "Driver Cash", "description": f"Allowance: {r.rule_name}",
								 "currency": r.currency, "amount": flt(r.amount) * qty, "quantity": qty, "line_approval": "Approved", "approved_by": frappe.session.user})
	if trip.is_dirty() if hasattr(trip, "is_dirty") else True:
		trip.flags.ignore_permissions = True
		trip.flags.ignore_validate_update_after_submit = True
		trip.save()
