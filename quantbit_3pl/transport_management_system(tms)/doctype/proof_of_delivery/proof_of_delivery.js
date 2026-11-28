frappe.ui.form.on("Proof of Delivery", {
	setup(frm) {
		tms.load_settings().then(() => {
			tms.apply(frm, {"delivery_location": "active"}, {"items": {"exception_type": "active"}});
		});
	},

	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Save as draft to capture delivery. Submitting verifies the POD and releases billing per Transport Settings."));
		if (frm.doc.docstatus === 0 && !frm.is_new() && !frm.doc.geofence_match && frappe.user.has_role("Transport Operations Manager")) {
			frm.add_custom_button(__("Override Geofence"), () => frappe.prompt({ fieldname: "reason", label: __("Reason"), fieldtype: "Small Text", reqd: 1 },
				(v) => frappe.call({ method: "quantbit_3pl.ils_tms.gates.override_gate", args: { doctype: frm.doc.doctype, name: frm.doc.name, stage: "Verify", reason: v.reason } })));
		}
	},
});
