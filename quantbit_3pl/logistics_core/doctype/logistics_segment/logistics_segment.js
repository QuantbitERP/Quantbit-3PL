frappe.ui.form.on("Logistics Segment", {
	setup(frm) {
		frm.set_query("parent_logistics_segment", () => ({ filters: { active: 1, is_group: 1 } }));
		frm.set_query("default_location", () => ({ filters: { active: 1 } }));
		frm.set_query("transport_mode", () => ({ filters: { active: 1 } }));
		frm.set_query("cost_center", () => ({ filters: { disabled: 0, is_group: 0 } }));
		frm.set_query("profit_center", () => ({ filters: { disabled: 0, is_group: 0 } }));
		frm.set_query("target_segment", "segment_mappings", () => ({ filters: { active: 1 } }));
		frm.set_query("charge_code", "charge_rules", () => ({ filters: { disabled: 0, item_group: "Logistics Charges", is_stock_item: 0 } }));
		frm.set_query("customer", "charge_rules", () => ({ filters: { disabled: 0 } }));
		frm.set_query("location", "location_rules", () => ({ filters: { active: 1 } }));
		frm.set_query("service_type", "location_rules", () => ({ filters: { active: 1 } }));
	},
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Use group segments to organise the tree. Pick leaf segments on transactions."));
	},
});
