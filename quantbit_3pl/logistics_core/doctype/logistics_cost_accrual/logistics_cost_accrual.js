frappe.ui.form.on("Logistics Cost Accrual", {
	setup(frm) {
		frm.set_query("segment", () => ({ filters: { active: 1, is_group: 0 } }));
		frm.set_query("charge_code", "lines", () => ({ filters: { disabled: 0, item_group: "Logistics Charges", is_stock_item: 0 } }));
		frm.set_query("currency", "lines", () => ({ filters: { enabled: 1 } }));
		frm.set_query("supplier", "lines", () => ({ filters: { disabled: 0 } }));
		frm.set_query("segment", "lines", () => ({ filters: { active: 1, is_group: 0 } }));
	},
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Add costs for the job and link the posting or reversal journal entry when available."));
	},
});
