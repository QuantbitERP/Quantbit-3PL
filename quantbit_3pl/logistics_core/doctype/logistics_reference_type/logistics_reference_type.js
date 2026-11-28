frappe.ui.form.on("Logistics Reference Type", {
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Use a unique code for this record."));
	},
});
