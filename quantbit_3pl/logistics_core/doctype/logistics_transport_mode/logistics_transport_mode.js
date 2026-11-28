frappe.ui.form.on("Logistics Transport Mode", {
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Use a unique code for this record."));
	},
});
