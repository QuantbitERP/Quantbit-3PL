frappe.ui.form.on("Logistics Rate Basis", {
	setup(frm) {
		frm.set_query("measurement_unit", () => ({ filters: { enabled: 1 } }));
	},
});
