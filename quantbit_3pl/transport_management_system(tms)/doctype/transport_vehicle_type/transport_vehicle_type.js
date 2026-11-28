frappe.ui.form.on("Transport Vehicle Type", {
	setup(frm) {
		tms.load_settings().then(() => {
			tms.apply(frm, {}, {});
		});
	},
});
