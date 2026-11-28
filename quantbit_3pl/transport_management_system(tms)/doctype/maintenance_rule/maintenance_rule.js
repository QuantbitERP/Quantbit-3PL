frappe.ui.form.on("Maintenance Rule", {
	setup(frm) {
		tms.load_settings().then(() => {
			tms.apply(frm, {"vehicle_type": "active", "preferred_supplier": "supplier"}, {});
		});
	},
});
