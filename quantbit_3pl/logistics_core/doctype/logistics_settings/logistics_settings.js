frappe.ui.form.on("Logistics Settings", {
	setup(frm) {
		frm.set_query("default_location", () => ({ filters: { active: 1 } }));
		frm.set_query("default_segment", () => ({ filters: { active: 1, is_group: 0 } }));
		frm.set_query("default_billing_profile", () => ({ filters: { active: 1 } }));
	},
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Set the default location and controls for this company."));
	},
});
