frappe.ui.form.on("Driver", {
	setup(frm) {
		frm.set_query("tms_default_vehicle", () => ({ filters: { tms_active: 1 } }));
		frm.set_query("document_type", "tms_documents", () => ({ filters: { active: 1 } }));
	},
});
