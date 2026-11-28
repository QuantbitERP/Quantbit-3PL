"""Planning: S11-S22. All take a Transport Trip unless noted."""
import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, get_datetime, getdate, nowdate

from quantbit_3pl.ils_tms import gates
from quantbit_3pl.ils_tms.exceptions import case, log_low, stop
from quantbit_3pl.ils_tms.settings import setting


def trip_jobs(trip):
	names = [a.transport_job for a in trip.get("allocations") or [] if a.transport_job]
	if not names:
		return []
	return frappe.get_all("Transport Job", filters={"name": ["in", names]}, fields=[
		"name", "customer", "transport_request", "dangerous_goods_classification", "temperature_class", "planned_delivery",
		"logistics_job", "route", "commercial_lock"])


def vehicle_limits(vehicle):
	v = frappe.db.get_value("Vehicle", vehicle, ["tms_maximum_weight", "tms_maximum_volume", "tms_vehicle_type"], as_dict=True) or {}
	vt = frappe.db.get_value("Transport Vehicle Type", v.get("tms_vehicle_type"), ["maximum_weight", "maximum_volume", "maximum_packages", "maximum_pallets"], as_dict=True) or {}
	return frappe._dict(weight=flt(v.get("tms_maximum_weight")) or flt(vt.get("maximum_weight")),
						volume=flt(v.get("tms_maximum_volume")) or flt(vt.get("maximum_volume")),
						packages=cint(vt.get("maximum_packages")), pallets=cint(vt.get("maximum_pallets")))


@case("S11", "Critical", "Prevent")
def s11_capacity(trip):
	"""S11 · Critical · Prevent — vehicle overloaded. Weight is a hard block that is never overridable; volume/packages use the Settings tolerance."""
	if not trip.vehicle:
		return
	limits = vehicle_limits(trip.vehicle)
	weight = sum(flt(a.allocated_weight) for a in trip.allocations)
	volume = sum(flt(a.allocated_volume) for a in trip.allocations)
	packages = sum(flt(a.number_of_packages) for a in trip.allocations)
	trip.allocated_weight, trip.allocated_volume = weight, volume
	trip.capacity_utilisation_percent = round(weight / limits.weight * 100, 2) if limits.weight else 0
	if limits.weight and weight > limits.weight:
		stop("S11", _("Allocated weight {0} exceeds the vehicle's legal payload {1}. This cannot be overridden.").format(weight, limits.weight))
	tolerance = flt(setting("capacity_tolerance_percent", 0)) if cint(setting("allow_vehicle_overbooking", 0)) else 0
	factor = 1 + tolerance / 100
	if limits.volume and volume > limits.volume * factor:
		stop("S11", _("Allocated volume {0} exceeds the vehicle capacity {1} (tolerance {2}%).").format(volume, limits.volume, tolerance))
	if limits.packages and packages > limits.packages * factor:
		stop("S11", _("Package count {0} exceeds the vehicle capacity {1} (tolerance {2}%).").format(packages, limits.packages, tolerance))


@case("S12", "High", "Prevent")
def s12_double_booking(trip):
	"""S12 · High · Prevent — vehicle or driver double-booked on overlapping planned times. Blocks; the planner reassigns."""
	if not (trip.planned_start and trip.planned_end):
		return
	for field in ("vehicle", "driver"):
		value = trip.get(field)
		if not value:
			continue
		clash = frappe.db.sql(f"""select name from `tabTransport Trip` where `{field}`=%s and docstatus<2 and name!=%s
			and trip_status not in ('Completed','Closed','Cancelled') and planned_start < %s and planned_end > %s limit 1""",
			(value, trip.name or "", trip.planned_end, trip.planned_start))
		if clash:
			stop("S12", _("{0} {1} is already booked on trip {2} in that period.").format(field.title(), value, clash[0][0]))


def vehicle_document_status(vehicle):
	rows = frappe.get_all("Transport Compliance Document", filters={"parent": vehicle, "parenttype": "Vehicle"}, fields=["document_type", "expiry_date", "status"])
	today = getdate(nowdate())
	if any(r.expiry_date and getdate(r.expiry_date) < today for r in rows):
		return "Expired"
	days = cint(setting("document_expiry_reminder_days", 30))
	if any(r.expiry_date and getdate(r.expiry_date) <= add_days(today, days) for r in rows):
		return "Expiring"
	return "Valid"


@case("S13", "Critical", "Gate")
def s13_vehicle_documents(trip):
	"""S13 · Critical · Gate — registration/permit/insurance/fitness expired. Dispatch gate blocks; override only by role with reason."""
	status = vehicle_document_status(trip.vehicle) if trip.vehicle else "Valid"
	trip.vehicle_document_status = status
	gate = gates.get_gate("Transport Trip", "Dispatch")
	if status == "Expired" and not (gate and gates.override_exists(trip, gate)):
		stop("S13", _("Vehicle {0} has an expired compliance document. Dispatch is blocked.").format(trip.vehicle))
	if status == "Expired":
		trip.vehicle_document_status = "Overridden"
	gates.check_gate(trip, "Dispatch")


@case("S14", "Critical", "Gate")
def s14_driver_documents(trip):
	"""S14 · Critical · Gate — licence/DG certificate expired, or DG cargo with an uncertified driver. Blocks dispatch."""
	if not trip.driver:
		return
	d = frappe.db.get_value("Driver", trip.driver, ["expiry_date", "tms_hazardous_certified", "tms_hazardous_certificate_expiry", "status"], as_dict=True)
	today = getdate(nowdate())
	trip.driver_document_status = "Valid"
	if d.status != "Active":
		stop("S14", _("Driver {0} is {1}.").format(trip.driver, d.status))
	if d.expiry_date and getdate(d.expiry_date) < today:
		trip.driver_document_status = "Expired"
		stop("S14", _("The licence of driver {0} expired on {1}.").format(trip.driver, d.expiry_date))
	rows = frappe.get_all("Transport Compliance Document", filters={"parent": trip.driver, "parenttype": "Driver"}, fields=["document_type", "expiry_date"])
	if any(r.expiry_date and getdate(r.expiry_date) < today for r in rows):
		trip.driver_document_status = "Expired"
		stop("S14", _("Driver {0} has an expired compliance document.").format(trip.driver))
	if any(j.dangerous_goods_classification for j in trip_jobs(trip)):
		if not d.tms_hazardous_certified or (d.tms_hazardous_certificate_expiry and getdate(d.tms_hazardous_certificate_expiry) < today):
			trip.driver_document_status = "Expired"
			stop("S14", _("Dangerous goods on the trip need a driver with a valid DG certificate."))


@case("S15", "High", "Prevent")
def s15_maintenance(trip):
	"""S15 · High · Prevent — maintenance overdue by date/odometer. Blocks when the rule is blocking and Settings say so; else warns."""
	if not trip.vehicle:
		return
	v = frappe.db.get_value("Vehicle", trip.vehicle, ["tms_next_service_date", "tms_next_service_odometer", "last_odometer", "tms_vehicle_type", "tms_ownership"], as_dict=True)
	overdue = (v.tms_next_service_date and getdate(v.tms_next_service_date) < getdate(nowdate())) or (
		flt(v.tms_next_service_odometer) and flt(v.last_odometer) >= flt(v.tms_next_service_odometer))
	if not overdue:
		return
	blocking = frappe.db.exists("Maintenance Rule", {"active": 1, "blocking_when_overdue": 1, "vehicle_type": ["in", (v.tms_vehicle_type, "")]}) \
		or frappe.db.exists("Maintenance Rule", {"active": 1, "blocking_when_overdue": 1, "vehicle_type": ["is", "not set"]})
	if blocking and cint(setting("block_on_overdue_maintenance", 0)):
		stop("S15", _("Vehicle {0} is overdue for maintenance and a blocking rule applies.").format(trip.vehicle))
	frappe.msgprint(_("Vehicle {0} is overdue for maintenance.").format(trip.vehicle), indicator="orange")


@case("S16", "Critical", "Gate")
def s16_pre_trip_inspection(trip):
	"""S16 · Critical · Gate — pre-trip inspection failed a critical item. Dispatch blocked."""
	if trip.pre_trip_checklist and frappe.db.get_value("Logistics Checklist", trip.pre_trip_checklist, "tms_dispatch_blocked"):
		stop("S16", _("Pre-trip inspection {0} failed a critical item. Dispatch is blocked.").format(trip.pre_trip_checklist))


@case("S17", "Critical", "Prevent")
def s17_compatibility(trip):
	"""S17 · Critical · Prevent — incompatible cargo on one vehicle: DG segregation group, temperature class vs compartment."""
	jobs = trip_jobs(trip)
	groups = {}
	for j in jobs:
		if j.dangerous_goods_classification:
			groups[j.dangerous_goods_classification] = frappe.db.get_value("Dangerous Goods Classification", j.dangerous_goods_classification, "segregation_group")
	segregation = {g for g in groups.values() if g}
	if len(segregation) > 1:
		stop("S17", _("Dangerous goods with different segregation groups ({0}) cannot share a vehicle.").format(", ".join(sorted(segregation))))
	classes = {j.temperature_class for j in jobs if j.temperature_class}
	if not classes:
		return
	vehicle = frappe.get_doc("Vehicle", trip.vehicle)
	for tc in classes:
		lo, hi = frappe.db.get_value("Temperature Class", tc, ["min_temp_celsius", "max_temp_celsius"])
		ok = False
		if vehicle.tms_compartments:
			for c in vehicle.tms_compartments:
				if c.temperature_class == tc or (c.minimum_temperature is not None and c.maximum_temperature is not None
						and flt(c.minimum_temperature) <= flt(lo) and flt(c.maximum_temperature) >= flt(hi)):
					ok = True
		else:
			ok = bool(vehicle.tms_temperature_controlled)
		if not ok:
			stop("S17", _("Vehicle {0} has no compartment that can hold temperature class {1}.").format(trip.vehicle, tc))
	if len(classes) > 1 and not vehicle.tms_compartments:
		stop("S17", _("Cargo of different temperature classes needs a multi-compartment vehicle."))


@case("S18", "High", "Gate")
def s18_driver_hours(trip):
	"""S18 · High · Gate — driver over the daily driving limit or without minimum rest. Blocks dispatch; override with reason."""
	if not (trip.driver and trip.planned_start and trip.planned_end):
		return
	limit, rest = cint(setting("max_driving_minutes_per_day", 0)), cint(setting("min_rest_minutes_between_trips", 0))
	gate = gates.get_gate("Transport Trip", "Dispatch")
	if gate and gates.override_exists(trip, gate):
		return
	start = get_datetime(trip.planned_start)
	others = frappe.db.sql("""select name, planned_start, planned_end from `tabTransport Trip` where driver=%s and docstatus<2 and name!=%s
		and trip_status not in ('Cancelled') and date(planned_start)=%s""", (trip.driver, trip.name or "", start.date()), as_dict=True)
	total = sum((get_datetime(o.planned_end) - get_datetime(o.planned_start)).total_seconds() / 60 for o in others)
	total += (get_datetime(trip.planned_end) - start).total_seconds() / 60
	if limit and total > limit:
		stop("S18", _("Driver {0} would drive {1} min on {2}; the daily limit is {3} min.").format(trip.driver, int(total), start.date(), limit))
	if rest:
		prev = frappe.db.sql("""select max(planned_end) from `tabTransport Trip` where driver=%s and docstatus<2 and name!=%s
			and trip_status!='Cancelled' and planned_end<=%s""", (trip.driver, trip.name or "", trip.planned_start))[0][0]
		if prev and (start - get_datetime(prev)).total_seconds() / 60 < rest:
			stop("S18", _("Driver {0} has less than {1} min rest before this trip.").format(trip.driver, rest))


@case("S19", "High", "Detect")
def s19_tender_response():
	"""S19 · High · Detect — transporter rejected the trip order or did not answer by the deadline (scheduler). Planner notified with the next transporter."""
	now = frappe.utils.now_datetime()
	overdue = frappe.get_all("Purchase Order", filters={"tms_tender_status": "Tendered", "tms_tender_deadline": ["<", now], "docstatus": ["<", 2]}, fields=["name", "tms_trip", "supplier"])
	for po in overdue:
		frappe.db.set_value("Purchase Order", po.name, "tms_tender_status", "Expired", update_modified=False)
		notify_next_transporter(po)
	for po in frappe.get_all("Purchase Order", filters={"tms_tender_status": "Rejected", "docstatus": ["<", 2]}, fields=["name", "tms_trip", "supplier"]):
		if not frappe.db.exists("ToDo", {"reference_type": "Purchase Order", "reference_name": po.name, "status": "Open"}):
			notify_next_transporter(po)


def notify_next_transporter(po):
	nxt = next_transporter(po.tms_trip, po.supplier)
	text = _("Trip order {0} was not accepted by {1}. Next transporter by contract priority: {2}.").format(po.name, po.supplier, nxt or _("none found"))
	planners = frappe.get_all("Has Role", filters={"role": "Transport Planner", "parenttype": "User"}, pluck="parent")
	for user in set(planners) - {"Administrator"}:
		frappe.get_doc({"doctype": "ToDo", "allocated_to": user, "reference_type": "Purchase Order", "reference_name": po.name,
						"description": text, "priority": "High"}).insert(ignore_permissions=True)
	if not planners:
		log_low("S19", text)


def next_transporter(trip, excluding):
	rows = frappe.get_all("Transport Rate Contract", filters={"docstatus": 1, "rate_direction": "Buy", "party": ["!=", excluding],
		"valid_to": [">=", nowdate()], "valid_from": ["<=", nowdate()]}, fields=["party"], order_by="priority asc", limit=1)
	return rows[0].party if rows else None


@case("S20", "Medium", "Resolve")
def s20_market_hire_rate(trip):
	"""S20 · Medium · Resolve — market-hire vehicle without a contract rate. A Buy Rate Exception draft is raised for approval."""
	if trip.trip_type != "Market Hire":
		return
	from quantbit_3pl.ils_tms.exceptions.order_intake import s06_no_rate
	from quantbit_3pl.ils_tms.rates import resolve
	for j in trip_jobs(trip):
		req = frappe.get_doc("Transport Request", j.transport_request)
		ctx = frappe._dict(origin=frappe.db.get_value("Transport Job", j.name, "origin"), destination=frappe.db.get_value("Transport Job", j.name, "destination"),
						   route=trip.route, vehicle_type=trip.vehicle_type, weight=0, volume=0, distance=0, quantity=0)
		if not resolve("Buy", trip.transporter, trip.company, trip.planned_start or nowdate(), ctx, logistics_job=j.logistics_job):
			s06_no_rate(req, direction="Buy", job=j.name)


@case("S21", "Critical", "Gate")
def s21_transit_permit(trip):
	"""S21 · Critical · Gate — transit permit / e-Way Bill missing, or expiring before planned delivery. Blocks dispatch."""
	for j in trip_jobs(trip):
		req = frappe.db.get_value("Transport Request", j.transport_request, ["transit_permit_number", "transit_permit_valid_to", "route"], as_dict=True)
		if not req:
			continue
		cross = req.route and frappe.db.get_value("Transport Route", req.route, "cross_border")
		if (cross or req.transit_permit_number) and not req.transit_permit_number:
			stop("S21", _("Transport Request {0} needs a transit permit / e-Way Bill number.").format(j.transport_request))
		if req.transit_permit_number and trip.planned_end and req.transit_permit_valid_to and get_datetime(req.transit_permit_valid_to) < get_datetime(trip.planned_end):
			stop("S21", _("Transit permit {0} expires before the planned delivery.").format(req.transit_permit_number))


@case("S22", "Medium", "Prevent")
def s22_sharing(trip):
	"""S22 · Medium · Prevent — consolidation rules: several jobs, several customers, customer forbids sharing."""
	jobs = trip_jobs(trip)
	if len(jobs) > 1 and not cint(setting("allow_multi_job_trip", 0)):
		stop("S22", _("Transport Settings do not allow more than one job on a trip."))
	customers = {j.customer for j in jobs}
	if len(customers) > 1:
		if not cint(setting("allow_multi_customer_trip", 0)):
			stop("S22", _("Transport Settings do not allow jobs of several customers on one trip."))
		for c in customers:
			if not frappe.db.get_value("Customer", c, "tms_allow_multi_customer_trip"):
				stop("S22", _("Customer {0} does not allow its cargo to share a vehicle with other customers.").format(c))
	if len(jobs) > 1:
		for c in customers:
			if not frappe.db.get_value("Customer", c, "tms_allow_consolidated_trip"):
				stop("S22", _("Customer {0} does not allow consolidated trips.").format(c))
