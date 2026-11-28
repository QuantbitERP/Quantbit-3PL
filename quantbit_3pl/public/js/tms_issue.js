frappe.ui.form.on("Issue", {
	setup(frm) {
		frm.set_query("tms_exception_type", () => ({ filters: { active: 1 } }));
		frm.set_query("tms_location", () => ({ filters: { active: 1 } }));
	},
	refresh(frm) {
		if (frm.is_new() && frm.doc.issue_type === "Transport Exception") {
			frm.set_intro(__("Choose the exception type and billing impact. Hold Billing blocks billing of the job until this issue is closed."));
		}
	},
});
