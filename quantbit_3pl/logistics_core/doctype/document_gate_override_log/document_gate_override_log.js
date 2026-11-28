frappe.ui.form.on("Document Gate Override Log", {
	setup(frm) {
		frm.set_query("document_gate", () => ({ filters: { active: 1 } }));
		frm.set_query("approved_by", () => ({ filters: { enabled: 1 } }));
	},
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Identify the document and record who approved the override."));
	},
});
