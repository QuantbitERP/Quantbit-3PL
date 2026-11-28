frappe.ui.form.on("Integration Endpoint Configuration", {
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Use a unique code for this record."));
	},
});
