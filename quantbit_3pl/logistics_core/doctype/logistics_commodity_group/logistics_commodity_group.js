frappe.ui.form.on("Logistics Commodity Group", {
	setup(frm) {
		frm.set_query("parent_group", () => ({ filters: { active: 1 } }));
	},
});
