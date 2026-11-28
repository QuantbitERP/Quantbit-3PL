"""Rate resolution against submitted Transport Rate Contracts, logged to core Rate Resolution Log."""
import frappe
from frappe.utils import flt, getdate, now_datetime

from quantbit_3pl.ils_tms.common import in_zone


def _line_score(line, ctx):
	"""None when the line does not match; otherwise a specificity tuple (higher is better)."""
	lane = 0
	if line.origin or line.destination:
		if (line.origin and line.origin != ctx.origin) or (line.destination and line.destination != ctx.destination):
			return None
		lane = 3
	elif line.origin_zone or line.destination_zone:
		if (line.origin_zone and not in_zone(ctx.origin, line.origin_zone)) or (
			line.destination_zone and not in_zone(ctx.destination, line.destination_zone)):
			return None
		lane = 2
	extras = 0
	for field in ("vehicle_type", "container_type", "temperature_class"):
		if line.get(field):
			if line.get(field) != ctx.get(field):
				return None
			extras += 1
	for lo, hi, value in (("weight_from", "weight_to", ctx.weight), ("volume_from", "volume_to", ctx.volume),
						  ("distance_from", "distance_to", ctx.distance), ("quantity_from", "quantity_to", ctx.quantity)):
		if (line.get(lo) or line.get(hi)) and not (flt(line.get(lo)) <= flt(value) and (not line.get(hi) or flt(value) <= flt(line.get(hi)))):
			return None
		extras += 1 if (line.get(lo) or line.get(hi)) else 0
	return (lane, extras)


def candidates(direction, party, company, rate_date, ctx):
	"""All matching (contract, line, score) for the party on the rate date (planned pickup)."""
	party_field = "Customer" if direction == "Sell" else "Supplier"
	out = []
	contracts = frappe.get_all("Transport Rate Contract", filters={
		"docstatus": 1, "rate_direction": direction, "party_type": party_field, "party": party, "company": company,
		"valid_from": ["<=", rate_date], "valid_to": [">=", rate_date], "status": ["in", ("Active", "Draft")]},
		fields=["name", "priority", "route", "origin_zone", "destination_zone", "rate_type", "currency", "billing_party"])
	for c in contracts:
		if c.route and ctx.route and c.route != ctx.route:
			continue
		if (c.origin_zone and not in_zone(ctx.origin, c.origin_zone)) or (c.destination_zone and not in_zone(ctx.destination, c.destination_zone)):
			continue
		doc = frappe.get_doc("Transport Rate Contract", c.name)
		for line in doc.rate_lines:
			if not line.active:
				continue
			score = _line_score(line, ctx)
			if score is not None:
				prio = frappe.db.get_value("Logistics Rate Type", line.rate_type or c.rate_type, "priority") if (line.rate_type or c.rate_type) else 0
				out.append((c, line, score, flt(prio)))
	return out


def pick_best(cands):
	"""S07: rate type priority, contract priority, then most specific line. Returns (best, many)."""
	if not cands:
		return None, False
	cands.sort(key=lambda x: (-x[3], x[0].priority or 0, -x[2][0], -x[2][1]))
	return cands[0], len(cands) > 1


def resolve(direction, party, company, rate_date, ctx, charge_item=None, logistics_job=None, segment=None):
	"""Best line per charge item. Writes one Rate Resolution Log per lookup (S07 logged when several match)."""
	cands = candidates(direction, party, company, getdate(rate_date), ctx)
	by_item = {}
	for cand in cands:
		by_item.setdefault(cand[1].charge_item, []).append(cand)
	results = {}
	for item, group in by_item.items():
		if charge_item and item != charge_item:
			continue
		best, many = pick_best(group)
		results[item] = best
		log_resolution(item, best, many, direction, party, logistics_job, segment)
	if not results and charge_item:
		log_resolution(charge_item, None, False, direction, party, logistics_job, segment)
	return results


def log_resolution(item, best, many, direction, party, logistics_job, segment):
	log = frappe.get_doc({
		"doctype": "Rate Resolution Log", "charge_code": item, "logistics_job": logistics_job, "resolved_at": now_datetime(),
		"customer": party if direction == "Sell" else None, "segment": segment, "resolved_by": frappe.session.user,
		"resolved_rate": best[1].rate if best else 0, "resolved_currency": best[0].currency if best else None,
		"rate_basis": best[1].rate_basis if best else None, "resolution_source": "Contract Line" if best else "",
		"resolution_detail": (f"{best[0].name}/{best[1].rate_line_id}" + (" (several lines matched; most specific chosen)" if many else ""))
		if best else f"No {direction} rate found for {party}",
	})
	log.insert(ignore_permissions=True)


def quantity_for(basis, line, job):
	"""Quantity for a rate basis, from the basis code/name: per trip, kg, cbm, km, pallet, package, container."""
	if line.lump_sum:
		return 1.0
	text = f"{basis or ''}".lower()
	if "kg" in text or "weight" in text or "tonne" in text:
		return flt(job.chargeable_weight or job.cargo_weight)
	if "cbm" in text or "volume" in text or "m3" in text:
		return flt(job.cargo_volume)
	if "pallet" in text:
		return flt(job.get("pallets") or 1)
	if "package" in text or "carton" in text or "piece" in text:
		return flt(job.number_of_packages)
	if "container" in text or "teu" in text:
		return flt(job.get("number_of_containers") or 1)
	if "km" in text or "distance" in text:
		return flt(frappe.db.get_value("Transport Route", job.route, "distance")) if job.route else 1.0
	return 1.0


def line_amount(line, qty):
	amount = flt(line.rate) * flt(qty)
	if line.minimum_amount:
		amount = max(amount, flt(line.minimum_amount))
	if line.maximum_amount:
		amount = min(amount, flt(line.maximum_amount))
	return amount


def fuel_surcharge_percent(rule, pickup_date):
	"""S54: the index is the Item Price valid on the pickup date, so history never re-prices old jobs."""
	price = frappe.db.get_value("Item Price", {
		"item_code": rule.fuel_index_item, "price_list": rule.fuel_index_price_list,
		"valid_from": ["<=", getdate(pickup_date)]}, "price_list_rate", order_by="valid_from desc")
	if price is None:
		return 0.0
	if rule.calculation_method == "Fixed Percentage":
		pct = flt(rule.fixed_percentage)
	elif rule.calculation_method == "Percentage per Price Step" and flt(rule.price_step):
		pct = (flt(price) - flt(rule.base_fuel_price)) / flt(rule.price_step) * flt(rule.percentage_per_price_change)
	else:
		pct = 0.0
	if rule.minimum_percentage:
		pct = max(pct, flt(rule.minimum_percentage))
	if rule.maximum_percentage:
		pct = min(pct, flt(rule.maximum_percentage))
	return max(pct, 0.0)
