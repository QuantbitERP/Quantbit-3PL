frappe.ui.form.on("Telematics Provider", {
	setup(frm) {
		tms.load_settings().then(() => {
			tms.apply(frm, {"integration_endpoint": "active"}, {});
		});
	},
});
