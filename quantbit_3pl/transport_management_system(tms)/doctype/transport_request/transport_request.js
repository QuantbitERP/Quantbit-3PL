frappe.ui.form.on("Transport Request", {
	setup(frm) {
		tms.load_settings().then(() => {
			tms.apply(frm, {"customer": "customer", "billing_party": "customer", "segment": "segment", "service_profile": "active", "transport_mode": "active", "route": "active", "transporter_preference": "supplier", "required_vehicle_type": "active", "cargo_class": "active", "commodity_group": "active", "dangerous_goods_classification": "active", "temperature_class": "active", "container_type": "active"}, {"items": {"package_uom": "package_uom", "dangerous_goods_classification": "active"}});
			tms.stop_location_query(frm, "stops");
		});
	},
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Enter customer, service profile and at least one pickup and one delivery stop. The Logistics Job is created on submit."));
	},
});
