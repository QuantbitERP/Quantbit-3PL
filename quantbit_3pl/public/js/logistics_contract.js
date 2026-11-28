frappe.ui.form.on("Contract", {
	setup(frm) {
		frm.set_query("custom_ils_service_type", () => ({ filters: { active: 1 } }));
		frm.set_query("custom_ils_billing_profile", () => ({ filters: { active: 1 } }));
	},
});
