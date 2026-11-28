frappe.ui.form.on("Purchase Invoice", {
	refresh(frm) {
		if (frm.doc.tms_is_freight_bill && frm.doc.docstatus === 0) {
			frm.set_intro(__("Freight bill: lines are matched to the trip order on save. Variances beyond tolerance go to Variance Review."));
		}
	},
});
