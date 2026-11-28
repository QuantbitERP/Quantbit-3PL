frappe.ui.form.on("Logistics Checklist Template", {
	setup(frm) {
		frm.set_query("service_type", () => ({ filters: { active: 1 } }));
		frm.set_query("segment", () => ({ filters: { active: 1 } }));
	},
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Add the checks in the order they should be performed."));
	},
});
