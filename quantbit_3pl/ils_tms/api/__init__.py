"""Whitelisted helpers used by form buttons and integrations."""
import frappe
from frappe import _

from quantbit_3pl.ils_tms import rates
from quantbit_3pl.ils_tms.events.transport_request import job_context
from quantbit_3pl.ils_tms.exceptions import order_intake, planning


@frappe.whitelist()
def resolve_rate(transport_job):
	"""Preview sell-rate resolution for a job (also written to the Rate Resolution Log)."""
	job = frappe.get_doc("Transport Job", transport_job)
	job.check_permission("read")
	results = rates.resolve("Sell", job.billing_party or job.customer, job.company, order_intake.s08_rate_date(job), job_context(job),
							logistics_job=job.logistics_job, segment=job.segment)
	return [{"charge_item": item, "rate": best[1].rate, "contract": best[0].name} for item, best in results.items() if best]


@frappe.whitelist()
def check_capacity(trip):
	doc = frappe.get_doc("Transport Trip", trip)
	doc.check_permission("read")
	planning.s11_capacity(doc)
	return _("Capacity OK: weight {0}, volume {1}, utilisation {2}%").format(doc.allocated_weight, doc.allocated_volume, doc.capacity_utilisation_percent)


@frappe.whitelist()
def existing_request(customer, external_reference):
	"""S01: for API callers, the request that already carries this reference."""
	return order_intake.existing_request_for(customer, external_reference)
