frappe.ui.form.on("Item", {
	setup(frm) {
		frm.set_query("custom_ils_rate_basis", () => ({ filters: { active: 1 } }));
	},
	item_group(frm) {
		if (frm.is_new() && frm.doc.item_group === "Logistics Charges") {
			frm.set_value("is_stock_item", 0);
		}
	},
});
