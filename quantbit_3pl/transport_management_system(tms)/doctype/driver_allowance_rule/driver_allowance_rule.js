frappe.ui.form.on("Driver Allowance Rule", {
	setup(frm) {
		tms.load_settings().then(() => {
			tms.apply(frm, {"segment": "segment", "route": "active", "origin_zone": "zone", "destination_zone": "zone", "service_profile": "active", "vehicle_type": "active", "rate_basis": "active", "expense_item": "expense_item"}, {});
		});
	},
});
