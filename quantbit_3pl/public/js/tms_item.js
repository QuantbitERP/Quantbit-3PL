frappe.ui.form.on("Item", {
	setup(frm) {
		frm.set_query("tms_rebill_item", () => ({ filters: { disabled: 0, is_stock_item: 0, item_group: "Logistics Charges" } }));
	},
});
