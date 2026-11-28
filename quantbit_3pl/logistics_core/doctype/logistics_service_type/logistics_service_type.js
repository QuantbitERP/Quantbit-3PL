frappe.ui.form.on("Logistics Service Type", {
	setup(frm) {
		frm.set_query("transport_mode", () => ({ filters: { active: 1 } }));
	},
});
