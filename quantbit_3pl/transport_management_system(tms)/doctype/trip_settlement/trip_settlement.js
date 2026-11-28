frappe.ui.form.on("Trip Settlement", {
	setup(frm) {
		tms.load_settings().then(() => {
			tms.apply(frm, {"transporter": "supplier", "vehicle": "tms_active"}, {});
		});
	},
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Review the checks. The settlement is blocked while a check fails unless a Document Gate override is logged."));
	},
});
