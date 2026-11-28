"""Hard-stop cases of the exception catalogue: S05, S11, S13, S14, S16, S17, S21, S34."""
from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from quantbit_3pl.ils_tms.events import proof_of_delivery
from quantbit_3pl.ils_tms.exceptions import execution, order_intake, planning
from quantbit_3pl.ils_tms.tests import world


class TestHardStops(IntegrationTestCase):
	def setUp(self):
		self.w = world.build()

	def tearDown(self):
		frappe.db.rollback()

	def test_s05_dangerous_goods_on_route_that_forbids_it(self):
		dg = world.get_or_make("Dangerous Goods Classification", "DG3", dg_class_code="DG3", dg_class_name="Flammable", active=1, segregation_group="G3")
		req = frappe.get_doc({"doctype": "Transport Request", "route": self.w.route.name, "service_profile": self.w.profile.name,
							  "dangerous_goods_classification": dg.name, "items": []})
		with self.assertRaises(frappe.ValidationError):
			order_intake.s05_dangerous_goods(req)

	def test_s11_weight_over_payload_is_a_hard_stop(self):
		trip = world.trip_doc(self.w, weight=1500)
		with self.assertRaises(frappe.ValidationError):
			planning.s11_capacity(trip)
		self.assertIsNone(planning.s11_capacity(world.trip_doc(self.w, weight=900)))

	def test_s13_expired_vehicle_document_blocks_dispatch(self):
		vehicle = world.make_vehicle("TMS-EXP-1", self.w, expired=True)
		trip = world.trip_doc(self.w, vehicle=vehicle.name)
		with self.assertRaises(frappe.ValidationError):
			planning.s13_vehicle_documents(trip)

	def test_s14_expired_driver_licence_blocks_dispatch(self):
		driver = world.make_driver(self.w, expired=True)
		trip = world.trip_doc(self.w, driver=driver.name)
		with self.assertRaises(frappe.ValidationError):
			planning.s14_driver_documents(trip)

	def test_s16_failed_critical_pre_trip_item_blocks_dispatch(self):
		trip = world.trip_doc(self.w, pre_trip_checklist="CHK-1")
		with patch("frappe.db.get_value", return_value=1):
			with self.assertRaises(frappe.ValidationError):
				planning.s16_pre_trip_inspection(trip)

	def test_s17_different_dg_segregation_groups_cannot_share_a_vehicle(self):
		world.get_or_make("Dangerous Goods Classification", "DGA", dg_class_code="DGA", dg_class_name="A", active=1, segregation_group="SA")
		world.get_or_make("Dangerous Goods Classification", "DGB", dg_class_code="DGB", dg_class_name="B", active=1, segregation_group="SB")
		jobs = [frappe._dict(dangerous_goods_classification="DGA", temperature_class=None), frappe._dict(dangerous_goods_classification="DGB", temperature_class=None)]
		with patch.object(planning, "trip_jobs", return_value=jobs):
			with self.assertRaises(frappe.ValidationError):
				planning.s17_compatibility(world.trip_doc(self.w))

	def test_s21_permit_expiring_before_planned_delivery_blocks_dispatch(self):
		trip = world.trip_doc(self.w)
		job = frappe._dict(transport_request="REQ-X")
		permit = frappe._dict(transit_permit_number="EWB1", transit_permit_valid_to=frappe.utils.add_to_date(trip.planned_end, hours=-1), route=self.w.route.name)
		real = frappe.db.get_value
		def fake(doctype, *a, **k):
			return permit if doctype == "Transport Request" else real(doctype, *a, **k)
		with patch.object(planning, "trip_jobs", return_value=[job]), patch("frappe.db.get_value", side_effect=fake):
			with self.assertRaises(frappe.ValidationError):
				planning.s21_transit_permit(trip)

	def test_s34_seal_mismatch_stops_verification(self):
		pod = frappe.get_doc({"doctype": "Proof of Delivery", "transport_job": "JOB-X", "seal_number_at_delivery": "S2", "seal_intact": 1, "geofence_match": 1,
							  "delivery_status": "Delivered in Full", "received_by_name": "R"})
		pod.name = "POD-TEST"
		real = frappe.db.get_value
		def fake(doctype, *a, **k):
			return "S1" if doctype == "Transport Job" else real(doctype, *a, **k)
		with patch("frappe.db.get_value", side_effect=fake):
			self.assertTrue(execution.s34_seal(pod, raise_issue=False))
			with patch.object(proof_of_delivery.delivery, "s40_unsigned"):
				with self.assertRaises(frappe.ValidationError):
					proof_of_delivery.before_submit(pod)
