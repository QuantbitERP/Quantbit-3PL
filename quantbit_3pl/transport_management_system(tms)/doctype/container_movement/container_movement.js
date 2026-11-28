frappe.ui.form.on("Container Movement", {
	setup(frm) {
		tms.load_settings().then(() => {
			tms.apply(frm, {"container_type": "active", "container_owner": "supplier", "from_location": "active", "to_location": "active", "vehicle": "tms_active", "carrier": "supplier", "dangerous_goods_classification": "active"}, {});
		});
	},
});
