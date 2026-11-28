frappe.ui.form.on("Transport Cost Allocation", {
	setup(frm) {
		tms.load_settings().then(() => {
			tms.apply(frm, {}, {"details": {"customer": "customer", "segment": "segment"}});
		});
	},
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Unallocated cost must be zero to submit."));
	},
});
