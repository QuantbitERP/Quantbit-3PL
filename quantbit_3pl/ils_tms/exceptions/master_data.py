"""Master data: S55, S56, S58, S59."""
import frappe
from frappe import _
from frappe.utils import flt

from quantbit_3pl.ils_tms.exceptions import case, stop
from quantbit_3pl.ils_tms.settings import setting


@case("S55", "High", "Prevent")
def s55_blocked_party(party_type, party):
	"""S55 · High · Prevent — disabled or on-hold customer or supplier used on a transport document. Blocks."""
	if not party:
		return
	fields = ["disabled", "on_hold"]
	if frappe.db.get_value(party_type, party, fields[0]) or frappe.db.get_value(party_type, party, fields[1]):
		stop("S55", _("{0} {1} is disabled or on hold.").format(party_type, party))


@case("S56", "Medium", "Prevent")
def s56_vehicle_disposed(vehicle):
	"""S56 · Medium · Prevent — vehicle disposed with open trips. Blocked until the trips are reassigned."""
	if vehicle.get("tms_current_status") != "Disposed":
		return
	open_trips = frappe.get_all("Transport Trip", filters={"vehicle": vehicle.name, "docstatus": ["<", 2], "trip_status": ["not in", ("Completed", "Closed", "Cancelled")]}, pluck="name")
	if open_trips:
		stop("S56", _("Vehicle {0} has open trips: {1}. Reassign them first.").format(vehicle.name, ", ".join(open_trips)))


@case("S58", "Medium", "Prevent")
def s58_normalise_units(request):
	"""S58 · Medium · Prevent — weights in mixed units (lb vs kg). Item weights are converted and totals normalised to the Settings UOM."""
	from erpnext.stock.doctype.item.item import get_uom_conv_factor
	target = setting("default_weight_uom")
	for item in request.items:
		if item.uom and target and item.uom != target:
			factor = flt(get_uom_conv_factor(item.uom, target))
			if factor:
				item.gross_weight, item.net_weight = flt(item.gross_weight) * factor, flt(item.net_weight) * factor
				item.uom = target
	request.total_packages = sum(flt(i.number_of_packages) for i in request.items)
	request.total_gross_weight = sum(flt(i.gross_weight) for i in request.items)
	request.total_volume = sum(flt(i.volume) for i in request.items)
	request.total_pallets = int(sum(flt(i.pallet_quantity) for i in request.items))


def iso6346_valid(number):
	"""ISO 6346 check digit."""
	number = (number or "").replace(" ", "").upper()
	if len(number) != 11 or not number[:4].isalpha() or not number[4:].isdigit():
		return False
	values, v = {}, 10
	for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
		if v % 11 == 0:
			v += 1
		values[ch] = v
		v += 1
	total = sum((values[c] if c.isalpha() else int(c)) * (2 ** i) for i, c in enumerate(number[:10]))
	return total % 11 % 10 == int(number[10])


@case("S59", "Medium", "Prevent")
def s59_container_number(number):
	"""S59 · Medium · Prevent — invalid container number (ISO 6346 check digit). Blocks."""
	if number and not iso6346_valid(number):
		stop("S59", _("Container number {0} fails the ISO 6346 check digit.").format(number))
