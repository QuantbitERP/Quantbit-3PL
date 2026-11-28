frappe.ui.form.on("Milestone Template", {
	setup(frm) {
		frm.set_query("service_type", () => ({ filters: { active: 1 } }));
		frm.set_query("transport_mode", () => ({ filters: { active: 1 } }));
		frm.set_query("event_type", "milestones", () => ({ filters: { active: 1 } }));
	},
});
