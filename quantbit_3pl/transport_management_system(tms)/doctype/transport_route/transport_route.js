frappe.ui.form.on("Transport Route", {
	setup(frm) {
		tms.load_settings().then(() => {
			tms.apply(frm, {"origin": "active", "destination": "active", "origin_zone": "zone", "destination_zone": "zone", "transport_mode": "active", "default_segment": "segment", "default_service_profile": "active"}, {"stops": {"clearing_agent": "supplier"}});
			tms.stop_location_query(frm, "stops");
		});
	},
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Set origin, destination and rules (dangerous goods, cross-border). Add stops in the Stops tab."));
	},
});
