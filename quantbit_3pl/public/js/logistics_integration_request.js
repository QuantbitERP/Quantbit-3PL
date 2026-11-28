frappe.ui.form.on("Integration Request", {
	setup(frm) {
		frm.set_query("custom_ils_endpoint", () => ({ filters: { active: 1 } }));
	},
});
