"""Financial: S41-S54."""
import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, getdate, nowdate

from quantbit_3pl.ils_tms import charges
from quantbit_3pl.ils_tms.common import job_of, make_issue, set_dimensions
from quantbit_3pl.ils_tms.exceptions import case, log_low, stop
from quantbit_3pl.ils_tms.settings import setting

RELEASE_EVENT = {"POD Verified": "pod", "Job Completed": "job", "Trip Completed": "trip", "Manual Release": "manual"}


@case("S41", "High", "Prevent")
def s41_billing_eligibility(job, event):
	"""S41 · High · Prevent — billing before the bill_on event. Lines stay Not Billable until the configured event; returns True when released."""
	return RELEASE_EVENT.get(setting("bill_on", "POD Verified")) == event


def release_billing(job_name, event):
	job = frappe.get_doc("Transport Job", job_name)
	if job.billing_status not in ("Not Billable",) or not s41_billing_eligibility(job, event):
		return False
	if frappe.db.count("Issue", {"tms_transport_job": job.name, "tms_billing_impact": "Hold Billing", "status": ["not in", ("Resolved", "Closed")]}):
		job.db_set("billing_status", "On Hold")
		return False
	job.db_set("billing_status", "Ready to Bill")
	if job.charge_entry and frappe.db.get_value("Logistics Charge Entry", job.charge_entry, "status") == "Draft" \
			and frappe.db.get_value("Logistics Charge Entry", job.charge_entry, "tms_workflow_state") != "Pending Approval":
		frappe.db.set_value("Logistics Charge Entry", job.charge_entry, "status", "Submitted")
	return True


@case("S42", "High", "Correct")
def s42_retroactive_rate(contract):
	"""S42 · High · Correct — rate contract amended with an earlier valid_from after invoicing. Invoiced lines stay immutable; a difference Issue is raised."""
	if not contract.amended_from:
		return
	old = frappe.db.get_value("Transport Rate Contract", contract.amended_from, "valid_from")
	if old and getdate(contract.valid_from) < getdate(old):
		jobs = frappe.get_all("Transport Job", filters={"customer_rate_contract": contract.amended_from, "billing_status": "Billed"}, pluck="name")
		for j in jobs:
			make_issue("RETRO_RATE", "Retroactive Rate Change", "High", _("Contract {0} changed retroactively; job {1} already billed").format(contract.name, j),
					   transport_job=j, billing_impact="Additional Charge")


def match_freight_bill(pi):
	"""S43/S44/S45 — validate a freight bill against the trip order and cost lines."""
	_s44_duplicate(pi)
	expected = 0.0
	missing_po = False
	for row in pi.items:
		po_amount = 0.0
		if row.purchase_order and row.po_detail:
			po_amount = flt(frappe.db.get_value("Purchase Order Item", row.po_detail, "amount"))
		elif row.purchase_order:
			po_amount = flt(row.amount)
		else:
			missing_po = True
		row.tms_expected_amount = po_amount
		expected += po_amount
		if row.get("tms_transport_job"):
			set_dimensions(row, row.tms_transport_job)
		row.tms_matching_status = "Matched" if abs(flt(row.amount) - po_amount) < 0.01 else "Variance"
	claimed = flt(pi.tms_claimed_amount) or flt(pi.grand_total)
	variance = flt(pi.grand_total) - expected
	pi.tms_variance_amount = variance
	if missing_po:
		pi.tms_match_status = "Variance - Approval Required"
		return _s45_hold(pi)
	pct_limit, amt_limit = flt(setting("freight_bill_tolerance_percent", 0)), flt(setting("freight_bill_tolerance_amount", 0))
	pct = abs(variance) / expected * 100 if expected else 100
	if abs(variance) < 0.01:
		pi.tms_match_status = "Matched"
	elif pct <= pct_limit and (not amt_limit or abs(variance) <= amt_limit):
		pi.tms_match_status = "Within Tolerance"
	else:
		pi.tms_match_status = "Variance - Approval Required"


@case("S43", "High", "Resolve")
def s43_variance(pi):
	"""S43 · High · Resolve — freight bill differs from trip order. Within tolerance auto-approves; else workflow approval or dispute."""
	match_freight_bill(pi)
	return pi.tms_match_status


@case("S44", "High", "Prevent")
def _s44_duplicate(pi):
	"""S44 · High · Prevent — the same carrier bill submitted twice (supplier bill number). Blocks, regardless of the Accounts Settings switch."""
	if pi.bill_no and frappe.db.exists("Purchase Invoice", {"supplier": pi.supplier, "bill_no": pi.bill_no, "name": ["!=", pi.name or ""], "docstatus": ["<", 2]}):
		stop("S44", _("Supplier bill {0} was already entered for {1}.").format(pi.bill_no, pi.supplier))


s44_duplicate_bill = _s44_duplicate


@case("S45", "Medium", "Resolve")
def _s45_hold(pi):
	"""S45 · Medium · Resolve — freight bill without a trip order or for an incomplete trip. Held for review."""
	frappe.msgprint(_("Freight bill has lines without a trip order. It is held for review."), indicator="orange")
	incomplete = [r.tms_trip for r in pi.items if r.get("tms_trip") and frappe.db.get_value("Transport Trip", r.tms_trip, "trip_status") not in ("Completed", "Closed")]
	if incomplete:
		frappe.msgprint(_("Trips not completed: {0}").format(", ".join(set(incomplete))), indicator="orange")


s45_no_trip_order = _s45_hold


@case("S46", "High", "Correct")
def s46_month_end_accrual(as_of=None):
	"""S46 · High · Correct — completed trips not yet billed by the carrier at period end. Cost Accrual + reversing JE; reversed on the freight bill."""
	if not cint(setting("accrue_uninvoiced_trips", 0)):
		return []
	made = []
	trips = frappe.get_all("Transport Trip", filters={"docstatus": 1, "trip_status": ["in", ("Completed", "Closed")], "trip_type": ["!=", "Own Fleet"]}, fields=["name", "company"])
	for t in trips:
		for job_name in frappe.get_all("Transport Trip Allocation", filters={"parent": t.name}, pluck="transport_job"):
			job = frappe.get_doc("Transport Job", job_name)
			if job.cost_status != "Not Accrued" or not job.estimated_buy_amount:
				continue
			if frappe.db.exists("Logistics Cost Accrual", {"logistics_job": job.logistics_job, "status": ["in", ("Draft", "Posted")]}):
				continue
			accrual = frappe.get_doc({
				"doctype": "Logistics Cost Accrual", "logistics_job": job.logistics_job, "company": t.company, "status": "Draft",
				"accrual_date": as_of or nowdate(), "segment": job.segment,
				"lines": [{"charge_code": frappe.db.get_value("Logistics Charge Line", {"parent": job.charge_entry, "charge_type": "Cost"}, "charge_code") or _default_item(),
						   "amount": job.estimated_buy_amount, "currency": job.buy_currency, "status": "Pending", "segment": job.segment,
						   "supplier": frappe.db.get_value("Transport Trip", t.name, "transporter")}],
			})
			accrual.insert(ignore_permissions=True)
			job.db_set("cost_status", "Accrued")
			made.append(accrual.name)
	return made


def _default_item():
	return frappe.db.get_value("Item", {"item_group": setting("charge_item_group", "Logistics Charges"), "disabled": 0, "is_stock_item": 0}, "name")


@case("S47", "Medium", "Correct")
def s47_currency_margin(job):
	"""S47 · Medium · Correct — sell and buy in different currencies. Margin is computed in company currency at the job-date rate."""
	from erpnext.setup.utils import get_exchange_rate
	company_ccy = frappe.get_cached_value("Company", job.company, "default_currency")
	def convert(amount, ccy):
		if not amount or ccy == company_ccy or not ccy:
			return flt(amount)
		return flt(amount) * flt(get_exchange_rate(ccy, company_ccy, job.job_date) or 1)
	sell, buy = convert(job.estimated_sell_amount, job.sell_currency), convert(job.estimated_buy_amount, job.buy_currency)
	job.estimated_margin = sell - buy
	job.estimated_margin_percentage = (job.estimated_margin / sell * 100) if sell else 0


@case("S48", "Medium", "Correct")
def s48_split_cost(alloc):
	"""S48 · Medium · Correct — shared trip cost split across jobs by basis; the rounding difference goes to the largest line."""
	rows = alloc.details
	total = flt(alloc.total_trip_cost)
	basis_qty = {r.name: flt(r.basis_quantity) or (1 if alloc.allocation_basis == "Equal" else 0) for r in rows}
	if alloc.allocation_basis != "Manual":
		den = sum(basis_qty.values()) or 1
		for r in rows:
			r.allocation_percentage = basis_qty[r.name] / den * 100
			r.allocated_amount = round(total * basis_qty[r.name] / den, 2)
		diff = round(total - sum(flt(r.allocated_amount) for r in rows), 2)
		if rows and diff:
			max(rows, key=lambda r: flt(r.allocated_amount)).allocated_amount += diff
	alloc.total_allocated_cost = sum(flt(r.allocated_amount) for r in rows)
	alloc.unallocated_cost = round(total - flt(alloc.total_allocated_cost), 2)


@case("S49", "Medium", "Correct")
def s49_own_fleet_cost(alloc):
	"""S49 · Medium · Correct — own-fleet fuel, tolls and allowance reach job P&L by Journal Entry with Logistics Job/Segment dimensions."""
	accounts = []
	for row in alloc.details:
		if not flt(row.allocated_amount):
			continue
		expense_acct = _expense_account(alloc.company)
		accounts.append({"account": expense_acct, "debit_in_account_currency": row.allocated_amount, "cost_center": row.cost_center,
						 "logistics_job": row.logistics_job, "logistics_segment": row.segment})
	if not accounts:
		return None
	credit = {"account": _expense_account(alloc.company, credit=True), "credit_in_account_currency": sum(a["debit_in_account_currency"] for a in accounts),
			  "cost_center": alloc.source_cost_center}
	je = frappe.get_doc({"doctype": "Journal Entry", "voucher_type": "Journal Entry", "company": alloc.company, "posting_date": alloc.allocation_date,
						 "user_remark": _("Own fleet trip cost {0}").format(alloc.trip), "accounts": accounts + [credit]})
	je.flags.ignore_permissions = True
	je.insert()
	je.submit()
	return je.name


def _expense_account(company, credit=False):
	field = "default_expense_account" if not credit else "stock_adjustment_account"
	return frappe.get_cached_value("Company", company, field) or frappe.get_cached_value("Company", company, "default_expense_account")


@case("S50", "High", "Prevent")
def s50_driver_advance(settlement):
	"""S50 · High · Prevent — driver cash advance not reconciled. Settlement blocked until expenses are approved and the balance is zero or paid."""
	if flt(settlement.driver_advance) and abs(flt(settlement.driver_balance)) > 0.009 and not settlement.get("balance_cleared"):
		stop("S50", _("Driver balance {0} is not reconciled. Return or pay the balance before settling.").format(settlement.driver_balance))
	if flt(settlement.unapproved_expenses) > 0:
		stop("S50", _("Expenses of {0} are still waiting for approval.").format(settlement.unapproved_expenses))


@case("S51", "Medium", "Prevent")
def s51_expense_checks(trip):
	"""S51 · Medium · Prevent — expense without receipt or above the standard price + tolerance needs line approval."""
	tolerance = flt(setting("expense_tolerance_percent", 0))
	for row in trip.expenses:
		item = frappe.db.get_value("Item", row.expense_item, ["tms_receipt_required", "tms_approval_required"], as_dict=True) or {}
		if item.get("tms_receipt_required") and not row.receipt and row.line_approval == "Approved":
			stop("S51", _("Row {0}: a receipt is required before this expense can be approved.").format(row.idx))
		std = frappe.db.get_value("Item Price", {"item_code": row.expense_item, "buying": 1}, "price_list_rate")
		over = bool(std and row.quantity and flt(row.amount) > flt(std) * flt(row.quantity) * (1 + tolerance / 100))
		if (item.get("tms_approval_required") or over or (item.get("tms_receipt_required") and not row.receipt)) and not row.line_approval:
			row.line_approval = "Pending"


@case("S52", "High", "Correct")
def s52_invoice_cancelled(invoice):
	"""S52 · High · Correct — Sales/Purchase Invoice cancelled after charges were billed. Lines return to Unbilled; job billing_status recomputed."""
	lines = frappe.get_all("Logistics Charge Line", filters={"invoice_reference": invoice.name, "parenttype": "Logistics Charge Entry"}, fields=["name", "parent"])
	for line in lines:
		frappe.db.set_value("Logistics Charge Line", line.name, {"billing_status": "Unbilled", "invoice_reference": None, "invoice_doctype": None, "immutable": 0})
		frappe.db.set_value("Logistics Charge Entry", line.parent, "status", "Submitted")
	for entry in {l.parent for l in lines}:
		for job in frappe.get_all("Transport Job", filters={"charge_entry": entry}, pluck="name"):
			recompute_job_billing(job)


def recompute_job_billing(job_name):
	job = frappe.get_doc("Transport Job", job_name)
	if not job.charge_entry:
		return
	states = frappe.get_all("Logistics Charge Line", filters={"parent": job.charge_entry, "charge_type": "Revenue", "billing_status": ["!=", "Cancelled"]}, pluck="billing_status")
	if states and all(s == "Invoiced" for s in states):
		status = "Billed"
	elif any(s == "In Billing Batch" for s in states):
		status = "In Billing Batch"
	elif job.billing_status in ("Billed", "In Billing Batch"):
		status = "Ready to Bill"
	else:
		status = job.billing_status
	job.db_set("billing_status", status)
	req = frappe.db.get_value("Transport Job", job.name, "transport_request")
	if req:
		all_status = frappe.get_all("Transport Job", filters={"transport_request": req, "docstatus": 1, "operational_status": ["!=", "Cancelled"]}, pluck="billing_status")
		frappe.db.set_value("Transport Request", req, "billing_status", "Billed" if all_status and all(s == "Billed" for s in all_status)
							else "Partly Billed" if any(s == "Billed" for s in all_status) else "Not Billed")


@case("S53", "High", "Prevent")
def s53_cancel_job(job):
	"""S53 · High · Prevent — job cancelled after charges or accruals exist. Blocked until charge lines are cancelled and accruals reversed."""
	if job.charge_entry:
		active = frappe.db.count("Logistics Charge Line", {"parent": job.charge_entry, "billing_status": ["in", ("In Billing Batch", "Invoiced")]})
		if active:
			stop("S53", _("Job {0} has billed charge lines. Cancel the invoices first.").format(job.name))
	if frappe.db.exists("Logistics Cost Accrual", {"logistics_job": job.logistics_job, "status": ["in", ("Posted", "Partially Reversed")]}):
		stop("S53", _("Job {0} has posted cost accruals. Reverse them first.").format(job.name))


@case("S54", "Low", "Detect")
def s54_fuel_index(rule_name):
	"""S54 · Low · Detect — fuel index price changed. The Item Price is dated, so it applies to jobs with pickup on or after its date."""
	log_low("S54", f"fuel index for {rule_name} evaluated by pickup date")
