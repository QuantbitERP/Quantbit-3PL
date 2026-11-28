frappe.ui.form.on("Logistics Event Type", {
	setup(frm) {
		frm.set_query("transport_mode", () => ({ filters: { active: 1 } }));
	},
});
