"""Purchase Invoice (freight bill) A17, Sales/Purchase Invoice cancel A18/A19, Journal Entry dimensions."""
import frappe
from frappe import _
from frappe.utils import flt

from quantbit_3pl.ils_tms.common import set_dimensions
from quantbit_3pl.ils_tms.exceptions import financial, master_data
from quantbit_3pl.ils_tms.settings import hooks_enabled


def pi_validate(doc, method=None):
	"""A17: match to PO and cost lines, tolerance, S43/S44/S45; dimensions on every row."""
	if not hooks_enabled():
		return
	if doc.get("tms_is_freight_bill"):
		master_data.s55_blocked_party("Supplier", doc.supplier)
		financial.s43_variance(doc)
	for row in doc.items:
		if row.get("tms_transport_job"):
			set_dimensions(row, row.tms_transport_job)


def pi_on_submit(doc, method=None):
	"""Cost lines get the invoice reference, accrual reversed, job cost_status Invoiced."""
	if not hooks_enabled() or not doc.get("tms_is_freight_bill"):
		return
	for row in doc.items:
		job = row.get("tms_transport_job")
		if not job:
			continue
		jd = frappe.db.get_value("Transport Job", job, ["logistics_job", "charge_entry"], as_dict=True)
		for line in frappe.get_all("Logistics Charge Line", filters={"source_module": "TMS", "charge_type": "Cost", "billing_status": "Unbilled",
				"parenttype": "Logistics Charge Entry", "parent": ["in", frappe.get_all("Logistics Charge Entry", filters={"logistics_job": jd.logistics_job, "source_module": "TMS"}, pluck="name") or [""]]}, pluck="name"):
			frappe.db.set_value("Logistics Charge Line", line, {"billing_status": "Invoiced", "invoice_doctype": "Purchase Invoice", "invoice_reference": doc.name}, update_modified=False)
		for accrual in frappe.get_all("Logistics Cost Accrual", filters={"logistics_job": jd.logistics_job, "status": ["in", ("Draft", "Posted")]}, pluck="name"):
			frappe.db.set_value("Logistics Cost Accrual", accrual, "status", "Reversed")
		frappe.db.set_value("Transport Job", job, "cost_status", "Invoiced")


def pi_on_cancel(doc, method=None):
	"""A19: revert cost lines and job statuses."""
	if not hooks_enabled() or not doc.get("tms_is_freight_bill"):
		return
	for line in frappe.get_all("Logistics Charge Line", filters={"invoice_reference": doc.name, "invoice_doctype": "Purchase Invoice"}, pluck="name"):
		frappe.db.set_value("Logistics Charge Line", line, {"billing_status": "Unbilled", "invoice_reference": None, "invoice_doctype": None}, update_modified=False)
	for row in doc.items:
		if row.get("tms_transport_job"):
			frappe.db.set_value("Transport Job", row.tms_transport_job, "cost_status", "Not Accrued")


def si_on_submit(doc, method=None):
	"""A18: core flags the lines Invoiced; TMS recomputes job and request billing_status."""
	if not hooks_enabled():
		return
	for entry in {l.parent for l in frappe.get_all("Logistics Charge Line", filters={"invoice_reference": doc.name, "parenttype": "Logistics Charge Entry"}, fields=["parent"])}:
		for job in frappe.get_all("Transport Job", filters={"charge_entry": entry}, pluck="name"):
			financial.recompute_job_billing(job)


def si_on_cancel(doc, method=None):
	"""A19/S52: revert charge lines and job statuses."""
	if hooks_enabled():
		financial.s52_invoice_cancelled(doc)


def je_before_validate(doc, method=None):
	"""Own-fleet JE rows already carry dimensions; rows that name a Transport Job get them too."""
	return
