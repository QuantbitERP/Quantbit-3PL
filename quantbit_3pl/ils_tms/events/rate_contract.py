"""Transport Rate Contract: derive direction/party/company/dates from the ERPNext Contract; status; S42."""
import frappe
from frappe import _
from frappe.utils import getdate, nowdate

from quantbit_3pl.ils_tms.common import new_id
from quantbit_3pl.ils_tms.exceptions import financial
from quantbit_3pl.ils_tms.settings import hooks_enabled

DIRECTION = {"Customer Revenue": "Sell", "Supplier Cost": "Buy"}


def validate(doc, method=None):
	if not hooks_enabled():
		return
	c = frappe.db.get_value("Contract", doc.contract, ["party_type", "party_name", "custom_ils_company", "custom_ils_contract_type", "start_date", "end_date"], as_dict=True)
	direction = DIRECTION.get(c.custom_ils_contract_type)
	if not direction:
		frappe.throw(_("Contract {0} must have type Customer Revenue or Supplier Cost.").format(doc.contract))
	doc.rate_direction, doc.party_type, doc.party = direction, c.party_type, c.party_name
	doc.company = doc.company or c.custom_ils_company
	doc.valid_from, doc.valid_to = doc.valid_from or c.start_date, doc.valid_to or c.end_date
	if not (doc.valid_from and doc.valid_to):
		frappe.throw(_("Valid From and Valid To are mandatory (set them here or on the Contract)."))
	if getdate(doc.valid_to) < getdate(doc.valid_from):
		frappe.throw(_("Valid To is before Valid From."))
	for line in doc.rate_lines:
		if not line.rate_line_id:
			line.rate_line_id = new_id()
		if direction == "Sell":
			for f in ("carrier_free_minutes", "loading_free_minutes", "unloading_free_minutes", "driver_allowance_included", "tolls_included", "fuel_included", "tax_included"):
				line.set(f, 0)
	doc.status = compute_status(doc)


def compute_status(doc):
	if doc.docstatus == 0:
		return "Draft"
	if doc.docstatus == 2 or doc.get("status") in ("Superseded", "Suspended"):
		return doc.status if doc.status in ("Superseded", "Suspended") else "Superseded"
	return "Expired" if getdate(doc.valid_to) < getdate(nowdate()) else "Active"


def on_submit(doc, method=None):
	doc.db_set("status", compute_status(doc))
	if doc.amended_from:
		frappe.db.set_value("Transport Rate Contract", doc.amended_from, "status", "Superseded")
	if hooks_enabled():
		financial.s42_retroactive_rate(doc)
