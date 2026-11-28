frappe.ui.form.on("Transport Rate Contract", {
	setup(frm) {
		tms.load_settings().then(() => {
			tms.apply(frm, {"billing_party": "customer", "service_profile": "active", "segment": "segment", "transport_mode": "active", "rate_type": "active", "route": "active", "origin_zone": "zone", "destination_zone": "zone"}, {"rate_lines": {"origin": "active", "destination": "active", "origin_zone": "zone", "destination_zone": "zone", "vehicle_type": "active", "container_type": "active", "temperature_class": "active", "charge_item": "charge_item", "rate_basis": "active", "rate_type": "active", "charge_period": "active", "detention_rule": "active", "fuel_surcharge_rule": "active"}});
		});
	},
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Choose the ERPNext Contract first: direction, party, company and dates are fetched. Submitted cards are changed by amendment."));
	},
});
