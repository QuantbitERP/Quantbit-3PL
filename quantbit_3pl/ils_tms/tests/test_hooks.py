"""Hooks that create records: A03 (Logistics Job), A06 (Charge Entry), A15 (cost lines), A20 (settlement lines)."""
import frappe
from frappe.model.workflow import apply_workflow
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, add_to_date, now_datetime, nowdate

from quantbit_3pl.ils_tms.events import trip_settlement
from quantbit_3pl.ils_tms.tests import world


def _rate_world(w):
	w.basis = world.get_or_make("Logistics Rate Basis", "PERTRIP", basis_code="PERTRIP", basis_name="Per Trip", active=1)
	if not frappe.db.exists("Item Group", "Logistics Charges"):
		world.make("Item Group", item_group_name="Logistics Charges", parent_item_group="All Item Groups")
	w.item = world.get_or_make("Item", "TMS-FREIGHT", item_code="TMS-FREIGHT", item_name="Road Freight", item_group="Logistics Charges", stock_uom="Nos",
							   is_stock_item=0, custom_ils_charge_category="Road Freight")
	contract = world.make("Contract", party_type="Customer", party_name=w.customer.name, contract_terms="Test terms", custom_ils_company=w.company,
						  custom_ils_contract_type="Customer Revenue", start_date=add_days(nowdate(), -30), end_date=add_days(nowdate(), 300))
	rc = world.make("Transport Rate Contract", naming_series="TRC-.YYYY.-.#####", contract_name="Test Sell", contract=contract.name, currency="INR",
					rate_lines=[{"origin": w.origin.name, "destination": w.destination.name, "charge_item": w.item.name, "rate_basis": w.basis.name, "rate": 1200, "active": 1}])
	rc.submit()
	w.contract = rc
	return w


def _request(w, **extra):
	doc = frappe.get_doc({
		"doctype": "Transport Request", "naming_series": "TREQ-.YYYY.-.#####", "request_stage": "Order", "request_date": nowdate(), "requesting_module": "Manual",
		"company": w.company, "customer": w.customer.name, "service_profile": w.profile.name, "route": w.route.name, "segment": w.segment.name,
		"requested_pickup_from": add_to_date(now_datetime(), days=1), "requested_delivery_to": add_to_date(now_datetime(), days=2), "priority": "Normal",
		"customer_reference": "CR1", "customer_purchase_order": "PO1",
		"items": [{"item_description": "Pallets", "number_of_packages": 4, "gross_weight": 400, "volume": 3, "uom": "Kg"}],
		"stops": [{"sequence": 1, "stop_type": "Pickup", "location": w.origin.name}, {"sequence": 2, "stop_type": "Delivery", "location": w.destination.name}], **extra})
	doc.insert(ignore_permissions=True)
	apply_workflow(doc, "Submit")
	return frappe.get_doc("Transport Request", doc.name)


class TestHooks(IntegrationTestCase):
	def setUp(self):
		self.w = _rate_world(world.build())

	def tearDown(self):
		frappe.db.rollback()

	def test_a03_request_submit_creates_logistics_job_with_service_link_and_references(self):
		req = _request(self.w)
		self.assertTrue(req.logistics_job)
		job = frappe.get_doc("Logistics Job", req.logistics_job)
		self.assertTrue(any(s.service_reference == req.name for s in job.services))
		self.assertEqual({r.reference_number for r in job.references}, {"CR1", "PO1"})
		self.assertTrue(frappe.db.exists("Transport Job", {"transport_request": req.name}))
		self.assertEqual(req.operational_status in ("Confirmed", "Rate Pending"), True)

	def test_a06_job_submit_creates_revenue_charge_entry_with_tms_source(self):
		req = _request(self.w)
		job = frappe.get_doc("Transport Job", frappe.db.get_value("Transport Job", {"transport_request": req.name}))
		job.submit()
		job.reload()
		self.assertTrue(job.charge_entry)
		entry = frappe.get_doc("Logistics Charge Entry", job.charge_entry)
		self.assertEqual(entry.source_module, "TMS")
		self.assertEqual(entry.logistics_job, job.logistics_job)
		line = entry.charges[0]
		self.assertEqual((line.charge_code, line.charge_type, line.unit_rate), ("TMS-FREIGHT", "Revenue", 1200))

	def _job_and_trip(self):
		req = _request(self.w)
		job = frappe.get_doc("Transport Job", frappe.db.get_value("Transport Job", {"transport_request": req.name}))
		job.submit()
		trip = world.trip_doc(self.w)
		trip.allocations[0].transport_job = job.name
		trip.allocations[0].allocated_weight = 400
		trip.expenses = []
		trip.append("expenses", {"expense_item": self._expense_item(), "expense_date": nowdate(), "paid_by": "Company Card", "currency": "INR", "amount": 1000,
								 "line_approval": "Approved", "billable_to_customer": 0})
		trip.insert(ignore_permissions=True)
		return job, trip

	def _expense_item(self):
		if not frappe.db.exists("Item Group", "Transport Expenses"):
			world.make("Item Group", item_group_name="Transport Expenses", parent_item_group="All Item Groups")
		return world.get_or_make("Item", "TMS-FUEL", item_code="TMS-FUEL", item_name="Fuel", item_group="Transport Expenses", stock_uom="Nos", is_stock_item=0,
								 tms_expense_category="Fuel", tms_payable_to="Driver").name

	def test_a15_cost_allocation_submit_creates_cost_line_per_job(self):
		job, trip = self._job_and_trip()
		alloc = frappe.get_doc({"doctype": "Transport Cost Allocation", "naming_series": "TCA-.YYYY.-.#####", "trip": trip.name, "allocation_date": nowdate(),
								"allocation_basis": "Equal", "currency": "INR", "details": [{"transport_job": job.name}]})
		alloc.insert(ignore_permissions=True)
		self.assertEqual(alloc.total_trip_cost, 1000)
		alloc.submit()
		line = frappe.db.get_value("Logistics Charge Line", {"source_doctype": "Transport Cost Allocation", "source_document": alloc.name, "charge_type": "Cost"},
								   ["total_amount", "parent"], as_dict=True)
		self.assertEqual(line.total_amount, 1000)
		self.assertEqual(frappe.db.get_value("Transport Cost Allocation", alloc.name, "status"), "Posted")

	def test_a20_settlement_submit_rebills_billable_expense_as_revenue_line(self):
		job, trip = self._job_and_trip()
		rebill = world.get_or_make("Item", "TMS-REBILL", item_code="TMS-REBILL", item_name="Toll Rebill", item_group="Logistics Charges", stock_uom="Nos", is_stock_item=0, custom_ils_charge_category="Other").name
		item = frappe.get_doc("Item", self._expense_item())
		item.tms_billable_to_customer, item.tms_rebill_item = 1, rebill
		item.save(ignore_permissions=True)
		row = trip.expenses[0]
		frappe.db.set_value("Transport Trip Expense", row.name, {"billable_to_customer": 1, "transport_job": job.name})
		st = frappe.get_doc({"doctype": "Trip Settlement", "naming_series": "TSET-.YYYY.-.#####", "trip": trip.name, "settlement_date": nowdate(), "currency": "INR"})
		st.insert(ignore_permissions=True)
		trip_settlement.on_submit(st)
		self.assertTrue(frappe.db.exists("Logistics Charge Line", {"source_line_key": ["like", "REBILL-%"], "charge_type": "Revenue", "charge_code": rebill}))
		self.assertEqual(frappe.db.get_value("Transport Trip", trip.name, "settlement_status"), "Settled")
