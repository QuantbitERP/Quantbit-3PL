"""Minimal master data for TMS tests. Everything is created inside the test transaction and rolled back."""
import frappe
from frappe.utils import add_days, add_to_date, now_datetime, nowdate

COMPANY = "Integrated Logistics Services Pvt Ltd"


def make(doctype, **values):
	doc = frappe.get_doc({"doctype": doctype, **values})
	doc.flags.ignore_permissions = True
	return doc.insert(ignore_if_duplicate=True)


def get_or_make(doctype, name, **values):
	if frappe.db.exists(doctype, name):
		return frappe.get_doc(doctype, name)
	return make(doctype, **values)


def settings(**values):
	s = frappe.get_doc("Transport Settings")
	base = dict(default_distance_uom="Kg" if False else "Nos", default_weight_uom="Kg", default_volume_uom="Nos", default_service_type=None,
				default_transport_mode=None, charge_item_group="Logistics Charges", expense_item_group="Transport Expenses",
				credit_check_on_request="Off", bill_on="POD Verified", billing_quantity_on_shortage="Delivered Quantity",
				auto_create_charge_entries=1, auto_resolve_customer_rate=1, allow_multi_job_trip=1, allow_multi_customer_trip=1,
				allow_job_without_transport_request=1, auto_create_cost_allocation=0, require_trip_settlement=0)
	for uom in ("Kg", "Nos"):
		if not frappe.db.exists("UOM", uom):
			make("UOM", uom_name=uom)
	base.update(values)
	s.update(base)
	s.flags.ignore_permissions = True
	s.flags.ignore_mandatory = True
	s.save()
	frappe.clear_document_cache("Transport Settings", "Transport Settings")
	return s


def build():
	"""Return a namespace of ready master records."""
	w = frappe._dict()
	frappe.set_user("Administrator")
	w.company = COMPANY
	w.mode = get_or_make("Logistics Transport Mode", "TROAD", mode_code="TROAD", mode_name="Road", active=1, mode_category="Road")
	w.service_type = get_or_make("Logistics Service Type", "TRT", service_code="TRT", service_name="Road Transport Test", active=1,
								 service_category="Road Transport", transport_mode=w.mode.name)
	w.settings = settings(default_service_type=w.service_type.name, default_transport_mode=w.mode.name)
	w.segment = get_or_make("Logistics Segment", "TSEG", segment_code="TSEG", segment_name="Test Segment", active=1, company=COMPANY)
	w.origin = get_or_make("Logistics Location", "TLOC-A", location_code="TLOC-A", location_name="Test A", active=1, location_type="Warehouse", country="India",
						   latitude=19.0, longitude=72.8)
	w.destination = get_or_make("Logistics Location", "TLOC-B", location_code="TLOC-B", location_name="Test B", active=1, location_type="Warehouse", country="India",
								latitude=18.5, longitude=73.8)
	w.customer = get_or_make("Customer", "TMS Test Customer", customer_name="TMS Test Customer", customer_type="Company", customer_group="Commercial", territory="India",
							 tms_allow_consolidated_trip=1, tms_allow_multi_customer_trip=1)
	w.carrier = get_or_make("Supplier", "TMS Test Carrier", supplier_name="TMS Test Carrier", supplier_group="Services", supplier_type="Company")
	w.vtype = get_or_make("Transport Vehicle Type", "TVT-1", vehicle_type_code="TVT-1", vehicle_type_name="Test 10T", vehicle_category="Truck",
						  maximum_weight=1000, maximum_volume=20, active=1)
	w.route = get_or_make("Transport Route", "TR-1", route_code="TR-1", route_name="A to B", origin=w.origin.name, destination=w.destination.name,
						  distance=150, transit_hours=4, hazardous_allowed=0, active=1)
	w.profile = get_or_make("Transport Service Profile", "TSP-1", service_profile_code="TSP-1", service_profile_name="FTL Test",
							logistics_service_type=w.service_type.name, service_mode="FTL", hazardous_allowed=0, active=1, pod_required=1)
	for code, name in (("VEH-REG", "Vehicle Registration"), ("INSURANCE", "Vehicle Insurance"), ("DRV-LICENCE", "Driver Licence")):
		get_or_make("Logistics Document Type", code, document_type_code=code, document_type_name=name, active=1, document_category="Compliance")
	w.vehicle = make_vehicle("TMS-TEST-1", w)
	w.driver = make_driver(w)
	return w


def make_vehicle(plate, w, expired=False):
	if not frappe.db.exists("UOM", "Litre"):
		make("UOM", uom_name="Litre")
	expiry = add_days(nowdate(), -5 if expired else 200)
	return make("Vehicle", license_plate=plate, make="Tata", model="T10", last_odometer=1000, fuel_type="Diesel", uom="Litre", company=COMPANY,
				tms_vehicle_type=w.vtype.name, tms_ownership="Market Hire", tms_transporter=w.carrier.name, tms_active=1,
				tms_maximum_weight=1000, tms_maximum_volume=20,
				tms_documents=[{"document_type": "VEH-REG", "document_number": "R1", "expiry_date": expiry},
							   {"document_type": "INSURANCE", "document_number": "I1", "expiry_date": add_days(nowdate(), 200)}])


def make_driver(w, expired=False):
	return make("Driver", full_name="Test Driver", status="Active", tms_driver_type="Freelance", license_number="DL1",
				expiry_date=add_days(nowdate(), -3 if expired else 300), tms_documents=[{"document_type": "DRV-LICENCE", "document_number": "DL1", "expiry_date": add_days(nowdate(), 300)}])


def trip_doc(w, weight=500, volume=5, **extra):
	return frappe.get_doc({
		"doctype": "Transport Trip", "trip_date": nowdate(), "company": COMPANY, "trip_type": "Market Hire", "transporter": w.carrier.name,
		"vehicle": w.vehicle.name, "vehicle_type": w.vtype.name, "driver": w.driver.name, "planned_start": add_to_date(now_datetime(), hours=2),
		"planned_end": add_to_date(now_datetime(), hours=6), "route": w.route.name, "origin": w.origin.name, "destination": w.destination.name,
		"allocations": [{"transport_job": "X", "allocated_weight": weight, "allocated_volume": volume, "number_of_packages": 1}],
		"stops": [{"sequence": 1, "stop_type": "Pickup", "location": w.origin.name}, {"sequence": 2, "stop_type": "Delivery", "location": w.destination.name}], **extra})
