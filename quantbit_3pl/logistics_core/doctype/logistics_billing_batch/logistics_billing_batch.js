frappe.ui.form.on("Logistics Billing Batch", {
	setup(frm) {
		frm.set_query("customer", () => ({ filters: { disabled: 0 } }));
		frm.set_query("segment", () => ({ filters: { active: 1, is_group: 0 } }));
		frm.set_query("customer", "lines", () => ({ filters: { disabled: 0 } }));
		frm.set_query("currency", "lines", () => ({ filters: { enabled: 1 } }));
	},
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Add the charge lines to include in this batch."));
	},
});
