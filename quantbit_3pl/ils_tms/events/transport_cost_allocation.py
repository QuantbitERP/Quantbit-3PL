"""Transport Cost Allocation hooks: A15 (+ S48, S49)."""
import frappe
from frappe import _
from frappe.utils import flt

from quantbit_3pl import ils_tms
from quantbit_3pl.ils_tms import charges
from quantbit_3pl.ils_tms.exceptions import financial
from quantbit_3pl.ils_tms.settings import hooks_enabled, setting


def _basis_quantity(basis, job):
	return {"Chargeable Weight": flt(job.chargeable_weight), "Weight": flt(job.cargo_weight), "Volume": flt(job.cargo_volume),
			"Distance": flt(frappe.db.get_value("Transport Route", job.route, "distance")) if job.route else 0,
			"Pallets": flt(frappe.db.get_value("Transport Request", job.transport_request, "total_pallets")), "Packages": flt(job.number_of_packages),
			"Revenue": flt(job.estimated_sell_amount), "Equal": 1}.get(basis, 0)


def trip_cost(trip):
	"""Trip order (subcontracted) or own-fleet cost, plus approved expenses, in the allocation currency."""
	total = 0.0
	if trip.transporter_trip_order:
		total += flt(frappe.db.get_value("Purchase Order", trip.transporter_trip_order, "base_grand_total"))
	for e in trip.expenses:
		if e.line_approval == "Approved" and e.paid_by != "Transporter":
			total += flt(e.company_currency_amount or e.amount)
	return total


def validate(doc, method=None):
	if not hooks_enabled():
		return
	trip = frappe.get_doc("Transport Trip", doc.trip)
	doc.company = trip.company
	doc.total_trip_cost = trip_cost(trip)
	if not doc.details:
		for a in trip.allocations:
			doc.append("details", {"transport_job": a.transport_job})
	for row in doc.details:
		job = frappe.get_doc("Transport Job", row.transport_job)
		row.logistics_job, row.customer, row.segment = job.logistics_job, job.customer, job.segment
		if not row.cost_center and job.segment:
			row.cost_center = frappe.db.get_value("Logistics Segment", job.segment, "cost_center")
		if doc.allocation_basis != "Manual":
			row.basis_quantity = _basis_quantity(doc.allocation_basis, job)
	financial.s48_split_cost(doc)
	doc.status = doc.status if doc.status in ("Posted", "Reversed", "Cancelled") else ("Allocated" if not flt(doc.unallocated_cost) else "Draft")
	if trip.trip_type == "Own Fleet" and not doc.source_cost_center and doc.docstatus == 1:
		frappe.throw(_("Source Cost Center is mandatory for own-fleet trips."))


def before_submit(doc, method=None):
	if hooks_enabled() and abs(flt(doc.unallocated_cost)) > 0.009:
		frappe.throw(_("Unallocated cost of {0} must be zero to submit.").format(doc.unallocated_cost))


def on_submit(doc, method=None):
	"""A15: subcontracted -> Charge Entry cost line per job; own fleet -> Journal Entry with job dimensions."""
	if not hooks_enabled():
		return
	trip = frappe.get_doc("Transport Trip", doc.trip)
	item = frappe.db.get_value("Item", {"item_group": setting("charge_item_group", "Logistics Charges"), "custom_ils_charge_category": "Road Freight", "disabled": 0}, "name")
	if trip.trip_type != "Own Fleet":
		for row in doc.details:
			if not flt(row.allocated_amount):
				continue
			job = frappe.get_doc("Transport Job", row.transport_job)
			name = charges.add_line(job, "Cost", item, 1, row.allocated_amount, doc.currency, f"ALLOC-{row.allocation_line_id}", doc,
									_("Trip {0} cost share").format(trip.name), amount=row.allocated_amount)
			if name:
				frappe.db.set_value("Transport Cost Allocation Detail", row.name, "charge_entry", name)
			job.db_set("estimated_buy_amount", flt(job.estimated_buy_amount) + flt(row.allocated_amount))
	elif setting("internal_fleet_cost_posting_enabled"):
		je = financial.s49_own_fleet_cost(doc)
		if je:
			doc.db_set("journal_entry", je)
	doc.db_set("status", "Posted")
	frappe.db.set_value("Transport Trip", doc.trip, "cost_allocation_status", "Posted")


def on_cancel(doc, method=None):
	if not hooks_enabled():
		return
	if doc.journal_entry and frappe.db.get_value("Journal Entry", doc.journal_entry, "docstatus") == 1:
		je = frappe.get_doc("Journal Entry", doc.journal_entry)
		je.flags.ignore_permissions = True
		je.cancel()
	charges.cancel_lines("Transport Cost Allocation", doc.name)
	doc.db_set("status", "Cancelled")
	frappe.db.set_value("Transport Trip", doc.trip, "cost_allocation_status", "Pending")
