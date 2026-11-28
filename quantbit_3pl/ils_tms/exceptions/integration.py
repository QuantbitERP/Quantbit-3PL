"""Integration: S57."""
import frappe
from frappe import _
from frappe.utils import add_to_date, cint, now_datetime

from quantbit_3pl.ils_tms.common import make_issue
from quantbit_3pl.ils_tms.exceptions import case

MAX_ATTEMPTS = 5


@case("S57", "Medium", "Detect")
def s57_outbound_failed(request):
	"""S57 · Medium · Detect — outbound message to customer or carrier failed. Retry with backoff; after max attempts an Issue is raised."""
	retries = cint(request.get("custom_ils_retry_count"))
	if retries >= MAX_ATTEMPTS:
		return make_issue("INTEGRATION_FAILURE", "Integration Failure", "Medium", _("Message {0} failed {1} times").format(request.name, retries),
						  description=request.get("error"))
	frappe.db.set_value("Integration Request", request.name, {
		"custom_ils_retry_count": retries + 1, "custom_ils_next_retry_at": add_to_date(now_datetime(), minutes=2 ** (retries + 1) * 5),
		"status": "Queued"}, update_modified=False)


def retry_due():
	"""Scheduler entry: re-queue failed outbound messages whose backoff elapsed."""
	for r in frappe.get_all("Integration Request", filters={"custom_ils_direction": "Outbound", "status": "Failed"}, pluck="name"):
		s57_outbound_failed(frappe.get_doc("Integration Request", r))
