"""Dock Appointment hooks: A26."""
import frappe
from frappe import _
from frappe.utils import get_datetime, now_datetime

from quantbit_3pl import ils_tms
from quantbit_3pl.ils_tms import charges
from quantbit_3pl.ils_tms.common import job_of, minutes_between, status_event
from quantbit_3pl.ils_tms.settings import hooks_enabled

EVENT = {"Confirmed": "APPOINTMENT_CONFIRMED", "Arrived": "APPOINTMENT_ARRIVED", "Completed": "APPOINTMENT_COMPLETED", "No Show": "APPOINTMENT_NO_SHOW"}


def validate(doc, method=None):
	if doc.scheduled_departure and doc.scheduled_arrival and get_datetime(doc.scheduled_departure) < get_datetime(doc.scheduled_arrival):
		frappe.throw(_("Scheduled departure is before scheduled arrival."))
	doc.late_minutes = max(0, minutes_between(doc.scheduled_arrival, doc.actual_arrival)) if doc.actual_arrival else 0
	if doc.actual_arrival and doc.late_minutes and doc.appointment_status == "Arrived":
		doc.appointment_status = "Late" if doc.late_minutes > 0 else doc.appointment_status
	if not (doc.vehicle or doc.vehicle_registration_number) and doc.appointment_status in ("Arrived", "Docked"):
		frappe.throw(_("Enter the vehicle or its registration number."))


def on_update(doc, method=None):
	"""Status Event, trip stop appointment time, no-show charge."""
	if not hooks_enabled():
		return
	before = doc.get_doc_before_save()
	if before and before.appointment_status == doc.appointment_status:
		return
	lj = job_of(doc.transport_job).get("logistics_job")
	code = EVENT.get(doc.appointment_status) or ("APPOINTMENT_ARRIVED" if doc.appointment_status == "Late" else None)
	if code:
		status_event(lj, code, doc, key=f"APPT-{doc.name}-{doc.appointment_status}", notes=doc.appointment_status)
	if doc.trip and doc.trip_stop_id:
		row = frappe.db.get_value("Transport Trip Stop", {"parent": doc.trip, "trip_stop_id": doc.trip_stop_id}, "name")
		if row:
			updates = {"appointment": doc.name, "appointment_time": doc.scheduled_arrival}
			if doc.actual_arrival:
				updates["actual_arrival"] = doc.actual_arrival
				updates["arrival_source"] = "Manual"
			frappe.db.set_value("Transport Trip Stop", row, updates, update_modified=False)
	if doc.appointment_status == "No Show" and doc.transport_job:
		_no_show_charge(doc)


def _no_show_charge(doc):
	job = frappe.get_doc("Transport Job", doc.transport_job)
	item = frappe.db.get_value("Item", {"item_name": ["like", "%No%Show%"], "disabled": 0, "is_stock_item": 0}, "name")
	if not item:
		return
	line = frappe.db.sql("""select l.rate, c.currency from `tabTransport Rate Line` l join `tabTransport Rate Contract` c on c.name=l.parent
		where c.docstatus=1 and c.rate_direction='Sell' and c.party=%s and l.charge_item=%s and l.active=1 limit 1""", (job.customer, item), as_dict=True)
	if line:
		charges.add_line(job, "Revenue", item, 1, line[0].rate, line[0].currency, f"NOSHOW-{doc.name}", doc, _("No-show at {0}").format(doc.facility), approval=True)
