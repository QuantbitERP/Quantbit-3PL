frappe.ui.form.on("Transport Service Profile", {
	setup(frm) {
		tms.load_settings().then(() => {
			tms.apply(frm, {"logistics_service_type": "active", "transport_mode": "active", "default_segment": "segment", "default_rate_basis": "active", "dimension_calculation_profile": "active", "default_vehicle_type": "active", "default_route": "active", "temperature_class": "active", "default_document_gate": "active", "default_milestone_template": "active", "pre_trip_checklist_template": "active"}, {});
		});
	},
});
