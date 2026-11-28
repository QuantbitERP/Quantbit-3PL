frappe.ui.form.on("Document Gate", {
	setup(frm) {
		frm.set_query("document_type", "required_documents", () => ({ filters: { active: 1 } }));
	},
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("List the documents to check at this stage."));
	},
});
