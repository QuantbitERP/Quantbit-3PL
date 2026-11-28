frappe.ui.form.on("Rate Resolution Log", {
	setup(frm) {
		frm.set_query("charge_code", () => ({ filters: { disabled: 0, item_group: "Logistics Charges", is_stock_item: 0 } }));
		frm.set_query("customer", () => ({ filters: { disabled: 0 } }));
		frm.set_query("rate_basis", () => ({ filters: { active: 1 } }));
		frm.set_query("segment", () => ({ filters: { active: 1, is_group: 0 } }));
		frm.set_query("resolved_by", () => ({ filters: { enabled: 1 } }));
		frm.set_query("resolved_currency", () => ({ filters: { enabled: 1 } }));
	},
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Record the chosen rate and how it was resolved."));
	},
});
