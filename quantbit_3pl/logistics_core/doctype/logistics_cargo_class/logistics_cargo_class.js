frappe.ui.form.on("Logistics Cargo Class", {
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Use a unique code for this record."));
	},
});
