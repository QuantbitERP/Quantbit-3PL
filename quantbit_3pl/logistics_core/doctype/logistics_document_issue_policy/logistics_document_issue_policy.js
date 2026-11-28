frappe.ui.form.on("Logistics Document Issue Policy", {
	setup(frm) {
		frm.set_query("document_type", () => ({ filters: { active: 1 } }));
		frm.set_query("location", () => ({ filters: { active: 1 } }));
		frm.set_query("segment", () => ({ filters: { active: 1 } }));
		frm.set_query("document_gate", () => ({ filters: { active: 1 } }));
		frm.set_query("checklist_template", () => ({ filters: { active: 1 } }));
	},
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Choose the documents and release checks this policy governs."));
	},
});
