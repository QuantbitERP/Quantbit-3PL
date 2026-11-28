frappe.ui.form.on("Vehicle Insurance Policy", {
	setup(frm) {
		tms.load_settings().then(() => {
			tms.apply(frm, {"vehicle": "tms_active", "insurance_company": "supplier"}, {});
		});
	},
});
