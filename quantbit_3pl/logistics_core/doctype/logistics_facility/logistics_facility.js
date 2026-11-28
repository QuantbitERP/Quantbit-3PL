frappe.ui.form.on("Logistics Facility", {
	setup(frm) {
		frm.set_query("location", () => ({ filters: { active: 1 } }));
		frm.set_query("warehouse", () => ({ filters: { disabled: 0, is_group: 0 } }));
		frm.set_query("default_segment", () => ({ filters: { active: 1, is_group: 0 } }));
	},
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Link a warehouse when this facility holds stock."));
	},
});
