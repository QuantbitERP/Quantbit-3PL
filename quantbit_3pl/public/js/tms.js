// Shared TMS form helpers: settings cache and declarative set_query filters.
window.tms = window.tms || {};

tms.load_settings = function () {
	if (tms._settings) return Promise.resolve(tms._settings);
	return frappe.db.get_doc("Transport Settings").then((d) => (tms._settings = d)).catch(() => (tms._settings = {}));
};

tms.location_types = {
	"Border": "Border Post", "Customs": "Border Post", "Pickup": null, "Delivery": null, "Container Pickup": null,
	"Container Drop": null, "Empty Return": null, "Via": null, "Fuel": null, "Rest": null,
};

tms.filters = {
	active: () => ({ filters: { active: 1 } }),
	segment: () => ({ filters: { active: 1, is_group: 0 } }),
	customer: () => ({ filters: { disabled: 0, on_hold: 0 } }),
	supplier: () => ({ filters: { disabled: 0, on_hold: 0 } }),
	zone: () => ({ filters: { active: 1, tms_is_route_zone: 1 } }),
	tms_active: () => ({ filters: { tms_active: 1 } }),
	vehicle_trip: () => ({ filters: { tms_active: 1, tms_current_status: "Available" } }),
	driver_trip: () => ({ filters: { status: "Active", tms_current_status: "Available" } }),
	charge_item: () => ({ filters: { disabled: 0, is_stock_item: 0, item_group: (tms._settings || {}).charge_item_group || "Logistics Charges" } }),
	expense_item: () => ({ filters: { disabled: 0, is_stock_item: 0, item_group: (tms._settings || {}).expense_item_group || "Transport Expenses" } }),
	package_uom: () => ({ filters: { custom_ils_is_package: 1 } }),
};

// spec: {fieldname: filterKey}; child: {tablefield: {fieldname: filterKey}}
tms.apply = function (frm, spec, child) {
	Object.entries(spec || {}).forEach(([field, key]) => frm.set_query(field, () => tms.filters[key]()));
	Object.entries(child || {}).forEach(([table, fields]) =>
		Object.entries(fields).forEach(([field, key]) => frm.set_query(field, table, () => tms.filters[key]())));
};

// Only Locations whose type fits the stop type, when the installed core has that type (core v0.3).
tms.stop_location_query = function (frm, table) {
	frappe.model.with_doctype("Logistics Location", () => {
		const options = (frappe.meta.get_docfield("Logistics Location", "location_type").options || "").split("\n");
		frm.set_query("location", table, (doc, cdt, cdn) => {
			const row = locals[cdt][cdn];
			const wanted = tms.location_types[row.stop_type];
			const filters = { active: 1 };
			if (wanted && options.includes(wanted)) filters.location_type = wanted;
			return { filters };
		});
	});
};

// default a field from Transport Settings when the form is new
tms.default_from_settings = function (frm, map) {
	if (!frm.is_new()) return;
	tms.load_settings().then((s) => Object.entries(map).forEach(([field, setting]) => {
		if (!frm.doc[field] && s[setting]) frm.set_value(field, s[setting]);
	}));
};
