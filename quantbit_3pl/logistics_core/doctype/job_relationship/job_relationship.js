frappe.ui.form.on("Job Relationship", {
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Choose the parent job and the related child job."));
	},
});
