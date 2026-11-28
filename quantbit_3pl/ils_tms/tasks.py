"""Scheduler entry points (A16, A24 and the Detect cases)."""
import frappe
from frappe.utils import add_days, cint, flt, getdate, nowdate

from quantbit_3pl.ils_tms.events import misc
from quantbit_3pl.ils_tms.exceptions import delivery, execution, financial, integration, planning
from quantbit_3pl.ils_tms.settings import hooks_enabled, setting


def hourly():
	"""S23 late events, S25 GPS silence, S33 no-shows, S57 retries."""
	if not hooks_enabled():
		return
	for fn in (execution.s23_late_events, execution.s25_gps_silence, execution.s33_no_show, integration.retry_due):
		_safe(fn)


def daily():
	"""A24: document expiry, maintenance due, POD overdue, tender deadlines, container free time, policy status."""
	if not hooks_enabled():
		return
	for fn in (refresh_document_status, refresh_maintenance_due, delivery.s38_pod_overdue, planning.s19_tender_response,
			   execution.s60_container_free_time, refresh_policies, refresh_contracts):
		_safe(fn)


def month_end():
	"""A16/S46: accrue completed trips without a freight bill (runs on days 28-31, acts on the last day)."""
	if not hooks_enabled() or getdate(add_days(nowdate(), 1)).day != 1:
		return
	_safe(financial.s46_month_end_accrual)


def _safe(fn):
	try:
		fn()
		frappe.db.commit()
	except Exception:
		frappe.db.rollback()
		frappe.log_error(title=f"TMS scheduler: {fn.__name__}")


def refresh_document_status():
	"""Recompute compliance status; an expired document blocks the vehicle or driver."""
	for doctype in ("Vehicle", "Driver"):
		for name in frappe.get_all(doctype, pluck="name"):
			doc = frappe.get_doc(doctype, name)
			if not doc.get("tms_documents"):
				continue
			misc.apply_document_rows(doc)
			expired = any(r.status == "Expired" for r in doc.tms_documents)
			for r in doc.tms_documents:
				frappe.db.set_value("Transport Compliance Document", r.name, "status", r.status, update_modified=False)
			current = doc.get("tms_current_status")
			if expired and current in ("Available", None, ""):
				frappe.db.set_value(doctype, name, "tms_current_status", "Blocked", update_modified=False)
			elif not expired and current == "Blocked":
				frappe.db.set_value(doctype, name, "tms_current_status", "Available", update_modified=False)


def refresh_maintenance_due():
	"""Next service date/odometer from Maintenance Rule + the last completed Asset Repair."""
	for v in frappe.get_all("Vehicle", filters={"tms_active": 1}, fields=["name", "tms_vehicle_type", "tms_ownership", "last_odometer"]):
		rules = frappe.get_all("Maintenance Rule", filters={"active": 1}, fields=["vehicle_type", "applies_to_ownership", "day_interval", "odometer_interval"])
		dates, odos = [], []
		last = frappe.db.get_value("Asset Repair", {"tms_vehicle": v.name, "repair_status": "Completed", "docstatus": 1}, ["completion_date", "tms_odometer"], as_dict=True, order_by="completion_date desc")
		base_date = getdate(last.completion_date) if last and last.completion_date else None
		base_odo = flt(last.tms_odometer) if last else 0
		for r in rules:
			if r.vehicle_type and r.vehicle_type != v.tms_vehicle_type:
				continue
			if r.applies_to_ownership == "Own" and v.tms_ownership != "Own" or r.applies_to_ownership == "Leased" and v.tms_ownership != "Leased" \
					or r.applies_to_ownership == "Own and Leased" and v.tms_ownership not in ("Own", "Leased"):
				continue
			if r.day_interval and base_date:
				dates.append(add_days(base_date, cint(r.day_interval)))
			if flt(r.odometer_interval):
				odos.append(base_odo + flt(r.odometer_interval))
		frappe.db.set_value("Vehicle", v.name, {"tms_next_service_date": min(dates) if dates else None, "tms_next_service_odometer": min(odos) if odos else 0}, update_modified=False)


def refresh_contracts():
	for name in frappe.get_all("Transport Rate Contract", filters={"docstatus": 1, "status": "Active", "valid_to": ["<", nowdate()]}, pluck="name"):
		frappe.db.set_value("Transport Rate Contract", name, "status", "Expired")


def refresh_policies():
	for name in frappe.get_all("Vehicle Insurance Policy", filters={"docstatus": 1}, pluck="name"):
		doc = frappe.get_doc("Vehicle Insurance Policy", name)
		status = misc.policy_status(doc)
		if status != doc.status:
			doc.db_set("status", status)
