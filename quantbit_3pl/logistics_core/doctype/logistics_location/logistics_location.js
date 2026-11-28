frappe.ui.form.on("Logistics Location", {
	setup(frm) {
		frm.set_query("default_segment", () => ({ filters: { active: 1, is_group: 0 } }));
		frm.set_query("linked_facility", () => ({ filters: { active: 1 } }));
	},
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Use one record per logistics location."));
	},
});
