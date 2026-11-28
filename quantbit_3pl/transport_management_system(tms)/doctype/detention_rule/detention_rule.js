frappe.ui.form.on("Detention Rule", {
	setup(frm) {
		tms.load_settings().then(() => {
			tms.apply(frm, {"customer": "customer", "transporter": "supplier", "segment": "segment", "route": "active", "location": "active", "vehicle_type": "active", "rate_basis": "active", "charge_period": "active", "charge_item": "charge_item"}, {});
		});
	},
});
