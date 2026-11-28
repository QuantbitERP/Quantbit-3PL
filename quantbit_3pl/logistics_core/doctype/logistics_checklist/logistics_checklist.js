frappe.ui.form.on("Logistics Checklist", {
	setup(frm) {
		frm.set_query("checklist_template", () => ({ filters: { active: 1 } }));
		frm.set_query("segment", () => ({ filters: { active: 1, is_group: 0 } }));
		frm.set_query("completed_by", () => ({ filters: { enabled: 1 } }));
		frm.set_query("checked_by", "items", () => ({ filters: { enabled: 1 } }));
	},
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Choose a checklist template and record the results."));
	},
});
