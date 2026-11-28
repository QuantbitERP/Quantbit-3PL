"""Generate <doctype>.js (set_query filters, intro, small helpers) for every TMS DocType."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from gen import ACTIVE_DT, DT, MODDIR, snake  # noqa: E402
from plan import C  # noqa: E402

INTRO = {
	"Transport Settings": "Configure units, item groups and tolerances. Dispatch, close and completion gates are Document Gate records.",
	"Transport Route": "Set origin, destination and rules (dangerous goods, cross-border). Add stops in the Stops tab.",
	"Transport Rate Contract": "Choose the ERPNext Contract first: direction, party, company and dates are fetched. Submitted cards are changed by amendment.",
	"Transport Request": "Enter customer, service profile and at least one pickup and one delivery stop. The Logistics Job is created on submit.",
	"Transport Job": "Jobs are created from a submitted Transport Request. Submitting a job creates its revenue Charge Entry.",
	"Transport Trip": "Assign vehicle, driver and jobs. Submitting the trip dispatches it after the Document Gate and safety checks.",
	"Proof of Delivery": "Save as draft to capture delivery. Submitting verifies the POD and releases billing per Transport Settings.",
	"Transport Cost Allocation": "Unallocated cost must be zero to submit.",
	"Trip Settlement": "Review the checks. The settlement is blocked while a check fails unless a Document Gate override is logged.",
}
AUTO_FILTERS = {"Customer": "customer", "Supplier": "supplier", "Logistics Segment": "segment"}
EXTRA_BUTTONS = {
	"Transport Trip": """
	refresh(frm) {
		if (frm.doc.docstatus === 0 && !frm.is_new()) {
			frm.add_custom_button(__("Check Capacity"), () => tms_trip.check_capacity(frm), __("Planning"));
		}
		if (frm.doc.docstatus === 0 && !frm.is_new() && frappe.user.has_role("Transport Operations Manager")) {
			frm.add_custom_button(__("Override Dispatch Gate"), () => tms_trip.override_gate(frm), __("Planning"));
		}
		if (frm.doc.docstatus === 1 && frm.doc.trip_status === "Completed") {
			frm.add_custom_button(__("Close Trip"), () => frappe.call({ method: "quantbit_3pl.ils_tms.events.transport_trip.close_trip", args: { name: frm.doc.name } }).then(() => frm.reload_doc()));
		}
	},""",
	"Transport Job": """
	refresh(frm) {
		if (frm.doc.docstatus === 0 && !frm.is_new()) {
			frm.add_custom_button(__("Resolve Rate"), () => frappe.call({ method: "quantbit_3pl.ils_tms.api.resolve_rate", args: { transport_job: frm.doc.name } })
				.then((r) => frappe.msgprint(r.message && r.message.length ? r.message.map((l) => `${l.charge_item}: ${l.rate} (${l.contract})`).join("<br>") : __("No rate found."))));
		}
	},""",
	"Proof of Delivery": """
	refresh(frm) {
		if (frm.doc.docstatus === 0 && !frm.is_new() && !frm.doc.geofence_match && frappe.user.has_role("Transport Operations Manager")) {
			frm.add_custom_button(__("Override Geofence"), () => frappe.prompt({ fieldname: "reason", label: __("Reason"), fieldtype: "Small Text", reqd: 1 },
				(v) => frappe.call({ method: "quantbit_3pl.ils_tms.gates.override_gate", args: { doctype: frm.doc.doctype, name: frm.doc.name, stage: "Verify", reason: v.reason } })));
		}
	},""",
}
HELPERS = {
	"Transport Trip": """
const tms_trip = {
	check_capacity(frm) {
		frappe.call({ method: "quantbit_3pl.ils_tms.api.check_capacity", args: { trip: frm.doc.name } }).then((r) => frappe.msgprint(r.message));
	},
	override_gate(frm) {
		frappe.prompt({ fieldname: "reason", label: __("Reason"), fieldtype: "Small Text", reqd: 1 },
			(v) => frappe.call({ method: "quantbit_3pl.ils_tms.gates.override_gate", args: { doctype: frm.doc.doctype, name: frm.doc.name, stage: "Dispatch", reason: v.reason } })
				.then(() => frappe.show_alert({ message: __("Override logged"), indicator: "orange" })));
	},
};
""",
}


def build(name):
	cfg = C[name]
	fields = {f["fieldname"]: f for f in DT[name]["fields"]}
	spec, child = {}, {}
	settings_defaults = {}
	for fn, f in fields.items():
		t = f["type"]
		if not t.startswith(("Link/", "Table/")):
			continue
		opts = t.split("/", 1)[1].split(" ·")[0].split(",")[0]
		if t.startswith("Table/"):
			ctab = opts
			if ctab in DT:
				sub = {}
				for cf in DT[ctab]["fields"]:
					ct = cf["type"]
					if ct.startswith("Link/"):
						target = ct.split("/", 1)[1].split(" ·")[0].split(",")[0]
						key = _key(cf["fieldname"], target)
						if key and not (cf["fieldname"] == "location" and "stop_type" in {x["fieldname"] for x in DT[ctab]["fields"]}):
							sub[cf["fieldname"]] = key
				if sub:
					child[fn] = sub
			continue
		key = _key(fn, opts, name)
		if key:
			spec[fn] = key
	lines = [f'frappe.ui.form.on("{name}", {{', "\tsetup(frm) {", "\t\ttms.load_settings().then(() => {"]
	lines.append(f"\t\t\ttms.apply(frm, {json.dumps(spec)}, {json.dumps(child)});")
	for tbl, f in fields.items():
		if f["type"].startswith("Table/") and "stop_type" in {x["fieldname"] for x in DT.get(f["type"].split("/", 1)[1], {"fields": []})["fields"]}:
			lines.append(f'\t\t\ttms.stop_location_query(frm, "{tbl}");')
	lines.append("\t\t});")
	lines.append("\t},")
	if name == "Transport Settings":
		lines.append('\tonload(frm) {\n\t\tif (!frm.doc.charge_item_group) frm.set_value("charge_item_group", "Logistics Charges");\n\t\tif (!frm.doc.expense_item_group) frm.set_value("expense_item_group", "Transport Expenses");\n\t},')
	intro = INTRO.get(name)
	if name in EXTRA_BUTTONS:
		lines.append(EXTRA_BUTTONS[name].replace("\trefresh(frm) {", "\trefresh(frm) {" + (f'\n\t\tif (frm.is_new()) frm.set_intro(__("{intro}"));' if intro else ""), 1))
	elif intro:
		lines.append(f'\trefresh(frm) {{\n\t\tif (frm.is_new()) frm.set_intro(__("{intro}"));\n\t}},')
	lines.append("});")
	if name in HELPERS:
		lines.append(HELPERS[name])
	return "\n".join(lines) + "\n"


def _key(field, target, doctype=None):
	if field in ("origin_zone", "destination_zone"):
		return "zone"
	if target in AUTO_FILTERS:
		return AUTO_FILTERS[target]
	if target == "Item":
		if "expense" in field:
			return "expense_item"
		if field in ("charge_item", "fuel_index_item") or field.endswith("charge_item"):
			return "charge_item" if field != "fuel_index_item" else None
		return None
	if target == "Vehicle":
		return "vehicle_trip" if doctype == "Transport Trip" and field in ("vehicle", "trailer") else "tms_active"
	if target == "Driver":
		return "driver_trip" if doctype == "Transport Trip" else None
	if target == "UOM" and field == "package_uom":
		return "package_uom"
	if target in ACTIVE_DT:
		return "active"
	return None


if __name__ == "__main__":
	for name in C:
		if C[name].get("kind") == "child":
			continue
		path = os.path.join(MODDIR, "doctype", snake(name), snake(name) + ".js")
		open(path, "w").write(build(name))
	print("js written")
