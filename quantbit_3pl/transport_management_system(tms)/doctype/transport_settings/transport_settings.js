frappe.ui.form.on("Transport Settings", {
	setup(frm) {
		tms.load_settings().then(() => {
			tms.apply(frm, {"default_transport_facility": "active", "default_service_type": "active", "default_transport_mode": "active", "default_telematics_provider": "active"}, {});
		});
	},
	onload(frm) {
		if (!frm.doc.charge_item_group) frm.set_value("charge_item_group", "Logistics Charges");
		if (!frm.doc.expense_item_group) frm.set_value("expense_item_group", "Transport Expenses");
	},
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Configure units, item groups and tolerances. Dispatch, close and completion gates are Document Gate records."));
	},
});
