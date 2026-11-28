"""Trip Profitability: per-job revenue, allocated cost and margin for each trip (replaces the per-job lines of Trip Settlement)."""
import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	filters = frappe._dict(filters or {})
	return get_columns(), get_data(filters)


def get_columns():
	return [
		{"fieldname": "trip", "label": _("Trip"), "fieldtype": "Link", "options": "Transport Trip", "width": 150},
		{"fieldname": "trip_date", "label": _("Trip Date"), "fieldtype": "Date", "width": 100},
		{"fieldname": "transport_job", "label": _("Transport Job"), "fieldtype": "Link", "options": "Transport Job", "width": 150},
		{"fieldname": "customer", "label": _("Customer"), "fieldtype": "Link", "options": "Customer", "width": 160},
		{"fieldname": "revenue", "label": _("Revenue"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "trip_cost", "label": _("Allocated Cost"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "margin", "label": _("Margin"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "margin_percent", "label": _("Margin %"), "fieldtype": "Percent", "width": 90},
	]


def get_data(f):
	conditions, values = ["t.docstatus = 1"], {}
	for field, column in (("company", "t.company"), ("trip", "t.name"), ("customer", "j.customer")):
		if f.get(field):
			conditions.append(f"{column} = %({field})s")
			values[field] = f[field]
	if f.get("from_date"):
		conditions.append("t.trip_date >= %(from_date)s")
		values["from_date"] = f.from_date
	if f.get("to_date"):
		conditions.append("t.trip_date <= %(to_date)s")
		values["to_date"] = f.to_date
	rows = frappe.db.sql(f"""
		select t.name trip, t.trip_date, a.transport_job, j.customer, j.charge_entry,
			(select coalesce(sum(d.allocated_amount), 0) from `tabTransport Cost Allocation Detail` d
				join `tabTransport Cost Allocation` c on c.name = d.parent
				where c.trip = t.name and c.docstatus = 1 and d.transport_job = a.transport_job) trip_cost
		from `tabTransport Trip` t
		join `tabTransport Trip Allocation` a on a.parent = t.name
		join `tabTransport Job` j on j.name = a.transport_job
		where {' and '.join(conditions)} order by t.trip_date desc, t.name""", values, as_dict=True)
	for r in rows:
		r.revenue = flt(frappe.db.sql("""select coalesce(sum(total_amount), 0) from `tabLogistics Charge Line`
			where parent = %s and parenttype = 'Logistics Charge Entry' and charge_type = 'Revenue' and billing_status != 'Cancelled'""", r.charge_entry or "")[0][0])
		r.margin = flt(r.revenue) - flt(r.trip_cost)
		r.margin_percent = r.margin / r.revenue * 100 if r.revenue else 0
	return rows
