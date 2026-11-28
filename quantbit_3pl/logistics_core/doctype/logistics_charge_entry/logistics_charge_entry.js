frappe.ui.form.on("Logistics Charge Entry", {
	setup(frm) {
		frm.set_query("segment", () => ({ filters: { active: 1, is_group: 0 } }));
		frm.set_query("charge_code", "charges", () => ({ filters: { disabled: 0, item_group: "Logistics Charges", is_stock_item: 0 } }));
		frm.set_query("currency", "charges", () => ({ filters: { enabled: 1 } }));
		frm.set_query("rate_basis", "charges", () => ({ filters: { active: 1 } }));
		frm.set_query("uom", "charges", () => ({ filters: { enabled: 1 } }));
		frm.set_query("segment", "charges", () => ({ filters: { active: 1, is_group: 0 } }));
	},
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Choose a job and add its charge lines."));
	},
});
