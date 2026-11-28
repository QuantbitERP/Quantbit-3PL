frappe.ui.form.on("Vehicle Insurance Claim", {
	setup(frm) {
		tms.load_settings().then(() => {
			tms.apply(frm, {"vehicle": "tms_active", "incident_location": "active"}, {});
		});
	},
});
