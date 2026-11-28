"""Integration Request (telematics) inbound: A12 (+ S24, S26)."""
import json

import frappe
from frappe.utils import cint, flt, get_datetime, now_datetime

from quantbit_3pl.ils_tms.common import haversine_m, location_point, status_event
from quantbit_3pl.ils_tms.exceptions import execution
from quantbit_3pl.ils_tms.settings import hooks_enabled, setting


def after_insert(doc, method=None):
	"""Position, geofence arrival, deviation and temperature checks for an inbound telematics message."""
	if not hooks_enabled() or not cint(setting("enable_telematics", 0)):
		return
	if doc.get("custom_ils_direction") != "Inbound" or not doc.get("custom_ils_endpoint"):
		return
	provider = frappe.db.get_value("Telematics Provider", {"integration_endpoint": doc.custom_ils_endpoint, "active": 1}, ["name", "vehicle_identifier_field"], as_dict=True)
	if not provider:
		return
	try:
		data = json.loads(doc.data or "{}")
	except ValueError:
		return
	vehicle = _find_vehicle(provider, data)
	if not vehicle:
		return
	at = get_datetime(data.get("timestamp")) if data.get("timestamp") else now_datetime()
	lat, lng = flt(data.get("latitude")), flt(data.get("longitude"))
	frappe.db.set_value("Vehicle", vehicle, {"tms_last_position_lat": lat, "tms_last_position_lng": lng, "tms_last_position_at": at}, update_modified=False)
	trip_name = frappe.db.get_value("Transport Trip", {"vehicle": vehicle, "docstatus": 1, "trip_status": ["in", ("Dispatched", "In Transit")]}, "name")
	if not trip_name:
		return
	trip = frappe.get_doc("Transport Trip", trip_name)
	frappe.db.set_value("Transport Trip", trip.name, "last_position_at", at, update_modified=False)
	for row in sorted(trip.stops, key=lambda r: r.sequence or 0):
		if row.stop_status in ("Completed", "Skipped", "Failed"):
			continue
		if not row.actual_arrival:
			plat, plng = location_point(row.location)
			radius = cint(frappe.db.get_value("Logistics Location", row.location, "tms_geofence_radius_m")) or 200
			d = haversine_m(lat, lng, plat, plng)
			if d is not None and d <= radius:
				frappe.db.set_value("Transport Trip Stop", row.name, {"actual_arrival": at, "arrival_source": "Telematics Geofence", "stop_status": "Arrived"})
				status_event(frappe.db.get_value("Transport Job", row.transport_job, "logistics_job") if row.transport_job else None, "ARRIVED", trip,
							 when=at, location=row.location, key=f"ARR-{row.trip_stop_id}", source="Telematics", latitude=lat, longitude=lng, customer_visible=1)
		if row.stop_status in (None, "", "Planned"):
			dev = execution.s24_route_deviation(trip, row, lat, lng)
			if dev is not None:
				frappe.db.set_value("Transport Trip Stop", row.name, {"deviation_distance": row.deviation_distance, "route_deviation": row.route_deviation, "issue": row.issue}, update_modified=False)
		break
	if data.get("temperature") is not None:
		execution.s26_temperature(trip, flt(data["temperature"]))


def _find_vehicle(provider, data):
	field = {"Telematics Vehicle ID": "tms_telematics_vehicle_id", "License Plate": "license_plate", "Chassis No": "chassis_no"}.get(provider.vehicle_identifier_field)
	key = data.get("vehicle_id") or data.get("vehicle")
	return frappe.db.get_value("Vehicle", {field: key}, "name") if field and key else None
