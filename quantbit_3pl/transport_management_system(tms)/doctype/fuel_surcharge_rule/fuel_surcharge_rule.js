frappe.ui.form.on("Fuel Surcharge Rule", {
	setup(frm) {
		tms.load_settings().then(() => {
			tms.apply(frm, {"customer": "customer", "transporter": "supplier", "segment": "segment", "route": "active", "service_profile": "active", "rate_basis": "active", "charge_item": "charge_item"}, {});
		});
	},
});
