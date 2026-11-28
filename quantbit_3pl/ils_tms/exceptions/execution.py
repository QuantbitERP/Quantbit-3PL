"""Execution: S23-S34 and S60."""
import frappe
from frappe import _
from frappe.utils import add_to_date, cint, flt, get_datetime, getdate, nowdate, now_datetime

from quantbit_3pl import ils_tms
from quantbit_3pl.ils_tms import charges
from quantbit_3pl.ils_tms.common import haversine_m, job_of, location_point, make_issue, minutes_between, status_event
from quantbit_3pl.ils_tms.exceptions import case, log_low, stop
from quantbit_3pl.ils_tms.settings import setting

ACTIVE_TRIPS = ("Dispatched", "In Transit")


@case("S23", "Medium", "Detect")
def s23_late_events():
	"""S23 · Medium · Detect — expected arrival/departure not received by planned time + tolerance. Status Event LATE once per stop."""
	tolerance = cint(setting("late_arrival_tolerance_minutes", 0))
	cutoff = add_to_date(now_datetime(), minutes=-tolerance)
	rows = frappe.db.sql("""select s.parent trip, s.trip_stop_id, s.transport_job, s.location, s.planned_arrival from `tabTransport Trip Stop` s
		join `tabTransport Trip` t on t.name=s.parent where t.docstatus=1 and t.trip_status in ('Dispatched','In Transit')
		and s.actual_arrival is null and s.planned_arrival is not null and s.planned_arrival < %s and s.stop_status in ('Planned', NULL, '')""", cutoff, as_dict=True)
	for r in rows:
		lj = job_of(r.transport_job).get("logistics_job")
		status_event(lj, "LATE", frappe._dict(doctype="Transport Trip", name=r.trip), location=r.location, key=f"LATE-{r.trip_stop_id}",
					 notes=_("Expected arrival {0} not received.").format(r.planned_arrival), customer_visible=1)


@case("S24", "Medium", "Detect")
def s24_route_deviation(trip, stop_row, latitude, longitude):
	"""S24 · Medium · Detect — telematics position beyond tolerance of the planned leg. Issue (High for DG or high-value cargo)."""
	tolerance_m = flt(setting("route_deviation_tolerance_km", 0)) * 1000
	prev, nxt = _leg(trip, stop_row)
	deviation = _distance_to_leg(latitude, longitude, location_point(prev), location_point(nxt))
	if deviation is None:
		return None
	stop_row.deviation_distance = round(deviation / 1000, 3)
	stop_row.route_deviation = 1 if deviation > tolerance_m else 0
	if stop_row.route_deviation and cint(setting("auto_create_route_deviation_exception", 0)):
		risky = any(frappe.db.get_value("Transport Job", a.transport_job, "dangerous_goods_classification") for a in trip.allocations if a.transport_job)
		stop_row.issue = make_issue("ROUTE_DEVIATION", "Route Deviation", "High" if risky else "Medium",
			_("Trip {0} deviated {1} km from the planned route").format(trip.name, stop_row.deviation_distance), trip=trip.name,
			transport_job=stop_row.transport_job, stop_id=stop_row.trip_stop_id)
	return deviation


def _leg(trip, stop_row):
	rows = sorted(trip.stops, key=lambda r: r.sequence or 0)
	idx = next((i for i, r in enumerate(rows) if r.name == stop_row.name), 0)
	prev = rows[idx - 1].location if idx else trip.origin
	return prev, stop_row.location


def _distance_to_leg(lat, lon, a, b):
	if None in a or None in b:
		return None
	candidates = [haversine_m(lat, lon, *a), haversine_m(lat, lon, *b)]
	# distance to the great-circle segment approximated by sampling
	for i in range(1, 20):
		t = i / 20
		candidates.append(haversine_m(lat, lon, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
	return min(candidates)


@case("S25", "Medium", "Detect")
def s25_gps_silence():
	"""S25 · Medium · Detect — no GPS position for too long during a trip. Alerts the dispatcher; Issue for high-value cargo."""
	minutes = cint(setting("telematics_silence_alert_minutes", 0))
	if not (cint(setting("enable_telematics", 0)) and minutes):
		return
	cutoff = add_to_date(now_datetime(), minutes=-minutes)
	for t in frappe.get_all("Transport Trip", filters={"docstatus": 1, "trip_status": ["in", ACTIVE_TRIPS], "telematics_tracking_enabled": 1}, fields=["name", "vehicle", "last_position_at"]):
		last = t.last_position_at or frappe.db.get_value("Vehicle", t.vehicle, "tms_last_position_at")
		if last and get_datetime(last) > cutoff:
			continue
		high_value = frappe.db.exists("Transport Request", {"high_value_cargo": 1, "name": ["in", frappe.get_all("Transport Job", filters={"name": ["in", frappe.get_all("Transport Trip Allocation", filters={"parent": t.name}, pluck="transport_job")]}, pluck="transport_request")]})
		if high_value:
			make_issue("GPS_SILENCE", "GPS Silence", "High", _("No GPS position for trip {0}").format(t.name), trip=t.name)
		else:
			frappe.publish_realtime("msgprint", _("No GPS position received for trip {0} for {1} min.").format(t.name, minutes), after_commit=True)
			log_low("S25", f"{t.name} silent")


@case("S26", "High", "Detect")
def s26_temperature(trip, temperature):
	"""S26 · High · Detect — temperature outside the class range ± tolerance. Status Event + Issue; customer notified."""
	tolerance = flt(setting("temperature_excursion_tolerance", 0))
	for a in trip.allocations:
		tc = a.transport_job and frappe.db.get_value("Transport Job", a.transport_job, "temperature_class")
		if not tc:
			continue
		lo, hi = frappe.db.get_value("Temperature Class", tc, ["min_temp_celsius", "max_temp_celsius"])
		if temperature < flt(lo) - tolerance or temperature > flt(hi) + tolerance:
			lj = job_of(a.transport_job).get("logistics_job")
			status_event(lj, "EXCEPTION", trip, notes=_("Temperature {0} outside {1}..{2}").format(temperature, lo, hi), key=f"TEMP-{trip.name}-{int(temperature)}", customer_visible=1)
			make_issue("TEMP_EXCURSION", "Temperature Excursion", "High", _("Temperature excursion {0} on {1}").format(temperature, trip.name),
					   trip=trip.name, transport_job=a.transport_job, billing_impact="Hold Billing")


@case("S27", "High", "Correct")
def s27_breakdown(trip):
	"""S27 · High · Correct — breakdown en route (trip Interrupted). Recovery trip with the remaining stops; allocations Transferred; repair or carrier claim."""
	if trip.recovery_trip:
		return trip.recovery_trip
	remaining = [s for s in trip.stops if s.stop_status not in ("Completed",)]
	recovery = frappe.get_doc({
		"doctype": "Transport Trip", "trip_date": nowdate(), "company": trip.company, "trip_type": trip.trip_type,
		"transporter": trip.transporter, "vehicle": trip.vehicle, "vehicle_type": trip.vehicle_type, "driver": trip.driver,
		"planned_start": now_datetime(), "planned_end": add_to_date(now_datetime(), hours=8), "original_trip": trip.name,
		"route": trip.route, "segment": trip.segment, "facility": trip.facility,
		"allocations": [{"transport_job": a.transport_job, "allocated_weight": a.allocated_weight, "allocated_volume": a.allocated_volume,
						 "number_of_packages": a.number_of_packages} for a in trip.allocations if a.allocation_status not in ("Delivered",)],
		"stops": [{"sequence": i + 1, "stop_type": s.stop_type, "location": s.location, "transport_job": s.transport_job} for i, s in enumerate(remaining)],
	})
	recovery.flags.ignore_permissions = True
	recovery.insert()
	trip.db_set("recovery_trip", recovery.name)
	for a in trip.allocations:
		if a.allocation_status not in ("Delivered",):
			frappe.db.set_value("Transport Trip Allocation", a.name, {"allocation_status": "Transferred", "transferred_to_trip": recovery.name})
	for a in trip.allocations:
		lj = job_of(a.transport_job).get("logistics_job")
		status_event(lj, "TRIP_INTERRUPTED", trip, notes=trip.interrupted_reason, key=f"INT-{trip.name}", customer_visible=1)
	return recovery.name


@case("S28", "Critical", "Resolve")
def s28_accident(trip, description):
	"""S28 · Critical · Resolve — accident, cargo damage or theft. Critical Issue, vehicle Out of Service, insurance claim draft, trip interrupted."""
	issue = make_issue("ACCIDENT", "Accident, Damage or Theft", "Critical", _("Accident reported on trip {0}").format(trip.name), description=description,
					   trip=trip.name, billing_impact="Hold Billing", liable="Third Party")
	frappe.db.set_value("Vehicle", trip.vehicle, "tms_current_status", "Out of Service")
	policy = frappe.db.get_value("Vehicle Insurance Policy", {"vehicle": trip.vehicle, "docstatus": 1, "status": ["in", ("Active", "Expiring")]}, "name")
	claim = None
	if policy:
		claim = frappe.get_doc({"doctype": "Vehicle Insurance Claim", "claim_number": f"CLM-{trip.name}", "insurance_policy": policy, "vehicle": trip.vehicle,
								"trip": trip.name, "issue": issue, "incident_datetime": now_datetime(), "incident_description": description or issue, "status": "Draft"})
		if not frappe.db.exists("Vehicle Insurance Claim", claim.claim_number):
			claim.insert(ignore_permissions=True)
	if trip.trip_status != "Interrupted":
		trip.db_set({"trip_status": "Interrupted", "interrupted_reason": description or "Accident"})
	return issue, claim.name if claim and claim.name else None


@case("S29", "Medium", "Detect")
def s29_border_hold(trip, stop_row):
	"""S29 · Medium · Detect — held at border or customs (stop On Hold). Status Event; waiting charged per detention rule liability."""
	status_event(job_of(stop_row.transport_job).get("logistics_job"), "STOP_ON_HOLD", trip, location=stop_row.location,
				 key=f"HOLD-{stop_row.trip_stop_id}", notes=stop_row.failure_reason)


@case("S30", "Low", "Detect")
def s30_offline_times(device_time, source="Driver App"):
	"""S30 · Low · Detect — driver app offline. Both device and server times are stored; events are ordered by actual time."""
	log_low("S30", f"device {device_time} server {now_datetime()} via {source}")
	return {"event_datetime": device_time or now_datetime(), "reported_at": now_datetime()}


@case("S31", "Low", "Prevent")
def s31_skipped_stop(trip, stop_row):
	"""S31 · Low · Prevent — stop skipped or resequenced: needs an exception type; mandatory route stops cannot be skipped."""
	if stop_row.stop_status != "Skipped":
		return
	if not stop_row.exception_type:
		stop("S31", _("Row {0}: choose an exception type to skip a stop.").format(stop_row.idx))
	if trip.route and frappe.db.exists("Transport Route Stop", {"parent": trip.route, "location": stop_row.location, "mandatory_stop": 1}):
		stop("S31", _("Row {0}: this stop is mandatory on route {1} and cannot be skipped.").format(stop_row.idx, trip.route))
	status_event(job_of(stop_row.transport_job).get("logistics_job"), "STOP_SKIPPED", trip, location=stop_row.location, key=f"SKIP-{stop_row.trip_stop_id}")


def find_detention_rule(rule_type, customer, transporter, stop_row, trip):
	if rule_type.startswith("Customer"):
		sited = frappe.db.get_value("Logistics Location", stop_row.location, "tms_detention_rule")
		preferred = sited or (customer and frappe.db.get_value("Customer", customer, "tms_default_detention_rule"))
		if preferred and frappe.db.get_value("Detention Rule", preferred, "active"):
			return frappe.get_doc("Detention Rule", preferred)
	filters = {"active": 1, "rule_type": rule_type, "effective_from": ["<=", nowdate()]}
	filters["customer" if rule_type.startswith("Customer") else "transporter"] = customer if rule_type.startswith("Customer") else transporter
	for rule in frappe.get_all("Detention Rule", filters=filters, fields=["name", "location", "route", "vehicle_type", "stop_type", "effective_to"]):
		if rule.effective_to and getdate(rule.effective_to) < getdate(nowdate()):
			continue
		if rule.location and rule.location != stop_row.location:
			continue
		if rule.route and rule.route != trip.route:
			continue
		if rule.vehicle_type and rule.vehicle_type != trip.vehicle_type:
			continue
		if rule.stop_type not in (None, "", "Any", stop_row.stop_type):
			continue
		return frappe.get_doc("Detention Rule", rule.name)
	return None


def _billable(rule, waiting, free_default):
	free = cint(rule.free_minutes) if rule else cint(free_default)
	over = max(0, waiting - free)
	if not rule or not over:
		return 0, 0.0
	blocks = over / max(cint(rule.calculation_period_minutes), 1)
	blocks = {"Up": -(-over // max(cint(rule.calculation_period_minutes), 1)), "Down": over // max(cint(rule.calculation_period_minutes), 1)}.get(rule.rounding_method, round(blocks))
	amount = blocks * flt(rule.rate_per_period)
	if rule.minimum_amount:
		amount = max(amount, flt(rule.minimum_amount))
	if rule.maximum_amount:
		amount = min(amount, flt(rule.maximum_amount))
	return over, amount


@case("S32", "Medium", "Detect")
def s32_detention(trip, stop_row):
	"""S32 · Medium · Detect — waiting beyond free time. Revenue and cost lines; approval if the rule requires; none if the vehicle was late."""
	if not (stop_row.actual_arrival and stop_row.actual_departure):
		return
	start = get_datetime(stop_row.actual_arrival)
	appt = get_datetime(stop_row.appointment_time) if stop_row.appointment_time else None
	rule = None
	job = frappe.get_doc("Transport Job", stop_row.transport_job) if stop_row.transport_job else None
	sell = find_detention_rule("Customer (Sell)", job.customer if job else None, None, stop_row, trip)
	buy = find_detention_rule("Transporter (Buy)", None, trip.transporter, stop_row, trip) if trip.trip_type != "Own Fleet" else None
	rule = sell or buy
	clock_start = start
	if rule and appt and rule.clock_start == "Appointment Time":
		clock_start = appt
	elif rule and appt and rule.clock_start.startswith("Later"):
		clock_start = max(start, appt)
	end = get_datetime(stop_row.service_end if (rule and rule.clock_end == "Service End" and stop_row.service_end) else stop_row.actual_departure)
	waiting = max(0, minutes_between(clock_start, end))
	stop_row.waiting_minutes = waiting
	location_free = frappe.db.get_value("Logistics Location", stop_row.location, "tms_customer_free_minutes") or 0
	stop_row.free_minutes = cint(sell.free_minutes) if sell else cint(location_free)
	late = bool(appt and sell and sell.exclude_if_vehicle_late and start > add_to_date(appt, minutes=cint(setting("late_arrival_tolerance_minutes", 0))))
	billable, revenue = _billable(sell, waiting, location_free)
	payable, cost = _billable(buy, waiting, 0)
	stop_row.billable_waiting_minutes = 0 if late else billable
	stop_row.carrier_payable_minutes = payable
	if not cint(setting("auto_calculate_detention", 0)):
		return
	if sell and revenue and not late and job:
		charges.add_line(job, "Revenue", sell.charge_item, 1, revenue, sell.currency, f"DET-REV-{stop_row.trip_stop_id}", trip,
						 _("Detention {0} min at {1}").format(billable, stop_row.location), approval=bool(sell.approval_required), amount=revenue)
	if buy and cost and job:
		charges.add_line(job, "Cost", buy.charge_item, 1, cost, buy.currency, f"DET-COST-{stop_row.trip_stop_id}", trip,
						 _("Carrier detention {0} min at {1}").format(payable, stop_row.location), approval=bool(buy.approval_required), amount=cost)


@case("S33", "Medium", "Detect")
def s33_no_show():
	"""S33 · Medium · Detect — dock appointment not arrived by slot + tolerance. Marked No Show; no-show charge if contracted."""
	cutoff = add_to_date(now_datetime(), minutes=-cint(setting("late_arrival_tolerance_minutes", 0)))
	for a in frappe.get_all("Dock Appointment", filters={"appointment_status": ["in", ("Requested", "Confirmed")], "scheduled_arrival": ["<", cutoff], "actual_arrival": ["is", "not set"]}, pluck="name"):
		doc = frappe.get_doc("Dock Appointment", a)
		doc.appointment_status = "No Show"
		doc.flags.ignore_permissions = True
		doc.save()


@case("S34", "Critical", "Gate")
def s34_seal(pod, raise_issue=True):
	"""S34 · Critical · Gate — seal number differs or seal broken. POD cannot be verified; Critical Issue raised."""
	job_seal = frappe.db.get_value("Transport Job", pod.transport_job, "seal_number")
	mismatch = bool(job_seal and pod.seal_number_at_delivery and job_seal.strip() != pod.seal_number_at_delivery.strip())
	broken = bool(pod.seal_number_at_delivery and not pod.seal_intact)
	if (mismatch or broken) and raise_issue and not pod.is_new():
		make_issue("SEAL_MISMATCH", "Seal Mismatch or Broken", "Critical", _("Seal problem on {0}").format(pod.transport_job),
				   transport_job=pod.transport_job, pod=pod.name, billing_impact="Hold Billing")
	return mismatch or broken


@case("S60", "High", "Detect")
def s60_container_free_time():
	"""S60 · High · Detect — shipping-line free time about to run out (D-2) or passed. Alert and demurrage/detention charge to the liable party."""
	horizon = add_to_date(nowdate(), days=2)
	for cm in frappe.get_all("Container Movement", filters={"status": ["in", ("Planned", "In Progress")], "container_status": ["not in", ("Returned", "Off-Hired")]},
			fields=["name", "container_number", "free_time_until", "return_by_date", "logistics_job", "transport_job"]):
		due = cm.free_time_until or cm.return_by_date
		if not due or getdate(due) > getdate(horizon):
			continue
		severity_text = _("Free time for container {0} ends {1}").format(cm.container_number, due)
		make_issue("CONTAINER_FREE_TIME", "Container Free Time Expiring", "High", severity_text, transport_job=cm.transport_job,
				   liable="Customer", billing_impact="Additional Charge" if getdate(due) < getdate(nowdate()) else "None")
