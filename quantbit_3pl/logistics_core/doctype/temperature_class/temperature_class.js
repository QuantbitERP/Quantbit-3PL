frappe.ui.form.on("Temperature Class", {
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Use a unique code for this record."));
	},
});
