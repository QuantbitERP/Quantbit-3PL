frappe.ui.form.on("Transport Rate Exception", {
	setup(frm) {
		tms.load_settings().then(() => {
			tms.apply(frm, {"customer": "customer", "transporter": "supplier", "route": "active", "vehicle_type": "active", "charge_item": "charge_item"}, {});
		});
	},
});
