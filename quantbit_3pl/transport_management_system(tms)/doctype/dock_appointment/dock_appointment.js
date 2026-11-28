frappe.ui.form.on("Dock Appointment", {
	setup(frm) {
		tms.load_settings().then(() => {
			tms.apply(frm, {"facility": "active", "vehicle": "tms_active"}, {});
		});
	},
});
