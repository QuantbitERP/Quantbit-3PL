frappe.ui.form.on("Logistics Status Event", {
	setup(frm) {
		frm.set_query("event_type", () => ({ filters: { active: 1 } }));
		frm.set_query("location", () => ({ filters: { active: 1 } }));
		frm.set_query("segment", () => ({ filters: { active: 1, is_group: 0 } }));
		frm.set_query("recorded_by", () => ({ filters: { enabled: 1 } }));
	},
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Record the event and when it occurred."));
	},
});
