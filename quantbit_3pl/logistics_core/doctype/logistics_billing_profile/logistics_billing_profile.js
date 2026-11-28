frappe.ui.form.on("Logistics Billing Profile", {
	setup(frm) {
		frm.set_query("billing_currency", () => ({ filters: { enabled: 1 } }));
		frm.set_query("customer", () => ({ filters: { disabled: 0 } }));
	},
});
