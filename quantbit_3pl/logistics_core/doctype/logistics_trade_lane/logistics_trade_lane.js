frappe.ui.form.on("Logistics Trade Lane", {
	setup(frm) {
		frm.set_query("transport_mode", () => ({ filters: { active: 1 } }));
	},
});
