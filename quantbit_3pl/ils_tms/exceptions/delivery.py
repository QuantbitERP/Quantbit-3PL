"""Delivery: S35-S40."""
import frappe
from frappe import _
from frappe.utils import cint, flt

from quantbit_3pl.ils_tms.common import haversine_m, job_of, location_point, make_issue, status_event
from quantbit_3pl.ils_tms.exceptions import case, stop
from quantbit_3pl.ils_tms.settings import setting


@case("S35", "High", "Resolve")
def s35_refused(pod):
	"""S35 · High · Resolve — consignee refuses delivery. Job Failed; Issue; a Redelivery job draft (new job, not new request)."""
	if pod.delivery_status not in ("Refused", "Failed"):
		return None
	make_issue("DELIVERY_REFUSED", "Delivery Refused", "High", _("Delivery {0} for {1}").format(pod.delivery_status.lower(), pod.transport_job),
			   transport_job=pod.transport_job, pod=pod.name, billing_impact="Additional Charge")
	frappe.db.set_value("Transport Job", pod.transport_job, "operational_status", "Failed")
	job = frappe.get_doc("Transport Job", pod.transport_job)
	if frappe.db.exists("Transport Job", {"parent_transport_job": job.name, "job_purpose": "Redelivery", "docstatus": ["<", 2]}):
		return None
	redo = frappe.copy_doc(job)
	redo.update({"job_purpose": "Redelivery", "parent_transport_job": job.name, "operational_status": "Open", "pod_status": "Pending",
				 "billing_status": "Not Billable", "cost_status": "Not Accrued", "trip_allocation_status": "Unallocated",
				 "charge_entry": None, "docstatus": 0, "commercial_lock": 0})
	redo.insert(ignore_permissions=True)
	return redo.name


@case("S36", "High", "Resolve")
def s36_shortage(pod):
	"""S36 · High · Resolve — short, damaged or rejected quantity. Issue per line; billing quantity per Settings/Customer."""
	for item in pod.items:
		item.short_quantity = max(0, flt(item.expected_quantity) - flt(item.delivered_quantity))
	for item in pod.items:
		if item.short_quantity or flt(item.damaged_quantity) or flt(item.rejected_quantity):
			if not item.exception_type:
				stop("S36", _("Row {0}: choose an exception type for the short, damaged or rejected quantity.").format(item.idx))


def raise_line_issues(pod):
	for item in pod.items:
		qty = flt(item.short_quantity) + flt(item.damaged_quantity) + flt(item.rejected_quantity)
		if qty:
			make_issue(item.exception_type or "POD_LINE", item.exception_type or "POD Line Exception", "High",
					   _("{0}: {1} short/damaged/rejected").format(pod.transport_job, qty), transport_job=pod.transport_job, pod=pod.name,
					   quantity=qty, billing_impact="Reduce Charge", liable="Transporter")


def billing_basis(customer):
	return frappe.db.get_value("Customer", customer, "tms_billing_quantity_on_shortage") or setting("billing_quantity_on_shortage", "Delivered Quantity")


@case("S37", "High", "Gate")
def s37_geofence(pod):
	"""S37 · High · Gate — POD captured away from the delivery site. Verification needs a logged override."""
	pod.geofence_match = 1
	if not (pod.latitude and pod.longitude and pod.delivery_location):
		return True
	radius = cint(frappe.db.get_value("Logistics Location", pod.delivery_location, "tms_geofence_radius_m")) or 0
	lat, lon = location_point(pod.delivery_location)
	distance = haversine_m(pod.latitude, pod.longitude, lat, lon)
	if radius and distance is not None and distance > radius:
		pod.geofence_match = 0
	return bool(pod.geofence_match)


@case("S38", "Medium", "Detect")
def s38_pod_overdue():
	"""S38 · Medium · Detect — delivered stop without POD after pod_due_hours. Reminder; job stays not billable."""
	hours = cint(setting("pod_due_hours", 0))
	if not hours:
		return
	rows = frappe.db.sql("""select name, logistics_job from `tabTransport Job` where docstatus=1 and pod_required=1
		and operational_status in ('Delivered','Partially Delivered') and pod_status in ('Pending','Received')
		and actual_delivery < date_sub(now(), interval %s hour)""", hours, as_dict=True)
	for job in rows:
		make_issue("POD_OVERDUE", "POD Overdue", "Medium", _("POD not received for {0}").format(job.name), transport_job=job.name, billing_impact="Hold Billing")


@case("S39", "High", "Correct")
def s39_dispute(pod):
	"""S39 · High · Correct — customer disputes POD after billing. Issue; correction lines go to Charge Entry; the invoice is untouched."""
	job = frappe.db.get_value("Transport Job", pod.transport_job, ["billing_status", "logistics_job"], as_dict=True)
	status_event(job.logistics_job, "POD_DISPUTED", pod, key=f"DISP-{pod.name}", notes=pod.dispute_reason)
	return make_issue("POD_DISPUTE", "POD Disputed", "High", _("POD {0} disputed").format(pod.name), description=pod.dispute_reason,
					  transport_job=pod.transport_job, pod=pod.name, billing_impact="Reduce Charge" if job.billing_status == "Billed" else "Hold Billing")


@case("S40", "Medium", "Prevent")
def s40_unsigned(pod):
	"""S40 · Medium · Prevent — unsigned POD where signature/photo/temperature log is required. Blocks verification."""
	flags = frappe.db.get_value("Customer", frappe.db.get_value("Transport Job", pod.transport_job, "customer"),
								["tms_signed_pod_required", "tms_pod_photo_required", "tms_temperature_log_required"], as_dict=True) or {}
	if pod.delivery_status in ("Refused", "Failed"):
		return
	if flags.get("tms_signed_pod_required") and not (pod.signature or pod.signed_document):
		stop("S40", _("This customer requires a signed POD."))
	if flags.get("tms_pod_photo_required") and not frappe.db.count("File", {"attached_to_doctype": "Proof of Delivery", "attached_to_name": pod.name}):
		stop("S40", _("This customer requires at least one POD photo attachment."))
	if flags.get("tms_temperature_log_required") and pod.temperature_at_delivery in (None, ""):
		stop("S40", _("This customer requires a temperature reading at delivery."))
