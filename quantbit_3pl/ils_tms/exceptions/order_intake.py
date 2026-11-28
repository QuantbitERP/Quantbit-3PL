"""Order intake: S01-S10."""
import frappe
from frappe import _
from frappe.utils import add_to_date, cint, flt, get_datetime, getdate, now_datetime

from quantbit_3pl.ils_tms.common import status_event
from quantbit_3pl.ils_tms.exceptions import case, log_low, stop
from quantbit_3pl.ils_tms.settings import setting


@case("S01", "Medium", "Prevent")
def s01_duplicate_order(doc):
	"""S01 · Medium · Prevent — same order received twice (API, import or re-keyed). Rejects; returns the existing request."""
	if doc.external_reference:
		existing = frappe.db.get_value("Transport Request", {
			"customer": doc.customer, "external_reference": doc.external_reference,
			"name": ["!=", doc.name or ""], "docstatus": ["<", 2]}, "name")
		if existing:
			stop("S01", _("Request {0} already exists for customer reference {1}.").format(existing, doc.external_reference))
	window = cint(setting("duplicate_check_window_hours", 0))
	if window and doc.customer and doc.route and doc.requested_pickup_from:
		near = frappe.db.sql("""select name from `tabTransport Request` where customer=%s and route=%s and docstatus<2
			and name!=%s and requested_pickup_from between %s and %s limit 1""",
			(doc.customer, doc.route, doc.name or "", add_to_date(get_datetime(doc.requested_pickup_from), hours=-window),
			 add_to_date(get_datetime(doc.requested_pickup_from), hours=window)))
		if near:
			frappe.msgprint(_("Possible duplicate of {0}: same customer, route and pickup window.").format(near[0][0]),
							indicator="orange", alert=True)


def existing_request_for(customer, external_reference):
	"""For the API caller: the request that already carries this customer reference."""
	return frappe.db.get_value("Transport Request", {"customer": customer, "external_reference": external_reference,
													  "docstatus": ["<", 2]}, "name")


@case("S02", "High", "Prevent")
def s02_credit_limit(doc):
	"""S02 · High · Prevent — customer over credit limit. Returns True when the request must go to Credit Hold."""
	mode = setting("credit_check_on_request", "Warn")
	if mode == "Off" or not doc.customer:
		return False
	from erpnext.selling.doctype.customer.customer import get_credit_limit, get_customer_outstanding
	limit = flt(get_credit_limit(doc.customer, doc.company))
	if not limit:
		return False
	outstanding = flt(get_customer_outstanding(doc.customer, doc.company, ignore_outstanding_sales_order=False))
	if outstanding <= limit:
		return False
	message = _("Customer {0} is over the credit limit ({1} of {2}).").format(doc.customer, outstanding, limit)
	if mode == "Block":
		return True
	frappe.msgprint(message, indicator="orange")
	return False


@case("S03", "Medium", "Prevent")
def s03_required_references(doc):
	"""S03 · Medium · Prevent — customer reference or PO missing where the customer requires it. Blocks submit."""
	flags = frappe.db.get_value("Customer", doc.customer, ["tms_customer_reference_required", "tms_purchase_order_required"], as_dict=True) or {}
	if flags.get("tms_customer_reference_required") and not doc.customer_reference:
		stop("S03", _("Customer Reference is mandatory for {0}.").format(doc.customer))
	if flags.get("tms_purchase_order_required") and not doc.customer_purchase_order:
		stop("S03", _("Customer Purchase Order is mandatory for {0}.").format(doc.customer))


@case("S04", "Medium", "Prevent")
def s04_windows(doc):
	"""S04 · Medium · Prevent — pickup in the past, delivery before pickup, window shorter than route transit."""
	if doc.requested_pickup_from and doc.is_new() and get_datetime(doc.requested_pickup_from) < now_datetime():
		stop("S04", _("Requested pickup is in the past."))
	if doc.requested_pickup_from and doc.requested_delivery_to and get_datetime(doc.requested_delivery_to) < get_datetime(doc.requested_pickup_from):
		stop("S04", _("Delivery window ends before pickup starts."))
	if doc.route and doc.requested_pickup_from and doc.requested_delivery_to:
		hours = flt(frappe.db.get_value("Transport Route", doc.route, "transit_hours"))
		available = (get_datetime(doc.requested_delivery_to) - get_datetime(doc.requested_pickup_from)).total_seconds() / 3600
		if hours and available < hours:
			frappe.msgprint(_("The delivery window ({0} h) is shorter than the route transit time ({1} h).").format(round(available, 1), hours),
							indicator="orange")


@case("S05", "Critical", "Prevent")
def s05_dangerous_goods(doc):
	"""S05 · Critical · Prevent — DG cargo on a route or service profile that does not allow it. Hard block."""
	has_dg = doc.dangerous_goods_classification or any(i.dangerous_goods_classification for i in doc.get("items") or [])
	if not has_dg:
		return
	if doc.route and not frappe.db.get_value("Transport Route", doc.route, "hazardous_allowed"):
		stop("S05", _("Route {0} does not allow dangerous goods.").format(doc.route))
	if doc.service_profile and not frappe.db.get_value("Transport Service Profile", doc.service_profile, "hazardous_allowed"):
		stop("S05", _("Service profile {0} does not allow dangerous goods.").format(doc.service_profile))


@case("S06", "High", "Resolve")
def s06_no_rate(request, direction="Sell", charge_item=None, job=None):
	"""S06 · High · Resolve — no valid sell or buy rate. Rate Resolution Log is written; a Rate Exception draft is created."""
	item = charge_item or frappe.db.get_value("Item", {"item_group": setting("charge_item_group", "Logistics Charges"),
													   "custom_ils_charge_category": "Road Freight", "disabled": 0}, "name")
	if not item:
		frappe.log_error(f"No Road Freight charge item available for rate exception on {request.name}", "TMS S06")
		return None
	filters = {"transport_request": request.name, "direction": direction, "charge_item": item, "docstatus": ["<", 2]}
	if direction == "Sell" and frappe.db.exists("Transport Rate Exception", filters):
		return frappe.db.get_value("Transport Rate Exception", filters, "name")
	doc = frappe.get_doc({
		"doctype": "Transport Rate Exception", "direction": direction, "transport_request": request.name,
		"transport_job": job, "customer": request.customer if direction == "Sell" else None,
		"transporter": request.get("transporter_preference") if direction == "Buy" else None, "route": request.route,
		"vehicle_type": request.get("required_vehicle_type"), "charge_item": item, "requested_rate": 0,
		"currency": frappe.get_cached_value("Company", request.company, "default_currency"),
		"exception_reason": _("No valid {0} rate found on the planned pickup date.").format(direction.lower()),
		"valid_for": "This Request",
	})
	doc.insert(ignore_permissions=True)
	return doc.name


@case("S07", "Low", "Detect")
def s07_several_rates(detail):
	"""S07 · Low · Detect — several rate lines match; chosen by rate type priority, contract priority, specificity. Logged."""
	log_low("S07", detail)


@case("S08", "Medium", "Correct")
def s08_rate_date(doc):
	"""S08 · Medium · Correct — the rate date is the planned pickup; the resolved line is stored on the job and never repriced."""
	return getdate(doc.get("planned_pickup") or doc.get("requested_pickup_from") or doc.get("request_date"))


@case("S09", "High", "Correct")
def s09_change_after_planning(request):
	"""S09 · High · Correct — customer changes quantity/dates after planning. Blocked once a job is dispatched; change is recorded."""
	if _dispatched_jobs(request.name):
		stop("S09", _("Request {0} has dispatched jobs and cannot be changed or cancelled.").format(request.name))
	status_event(request.logistics_job, "ORDER_CHANGED", request, notes=f"{request.name} amended or cancelled", key=f"CHG-{request.name}-{request.modified}")


def _dispatched_jobs(request):
	return frappe.get_all("Transport Job", filters={"transport_request": request, "docstatus": 1,
		"operational_status": ["in", ("Dispatched", "In Transit", "Delivered", "Partially Delivered", "Completed")]}, pluck="name")


@case("S10", "High", "Correct")
def s10_cancellation_charge(job):
	"""S10 · High · Correct — customer cancels. Free before the cancellation point; after it a cancellation charge line is due."""
	point = setting("cancellation_charge_after", "Never")
	order = ["Vehicle Assigned", "Dispatched", "Arrived at Pickup"]
	if point == "Never":
		return False
	state = job.operational_status
	reached = {"Vehicle Assigned": state in ("Planned", "Dispatched", "In Transit"),
			   "Dispatched": state in ("Dispatched", "In Transit"),
			   "Arrived at Pickup": state == "In Transit"}
	return bool(reached.get(point)) and point in order
