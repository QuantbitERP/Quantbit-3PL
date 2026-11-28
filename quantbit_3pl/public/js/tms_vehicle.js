frappe.ui.form.on("Vehicle", {
	setup(frm) {
		frm.set_query("tms_vehicle_type", () => ({ filters: { active: 1 } }));
		frm.set_query("tms_transporter", () => ({ filters: { disabled: 0, on_hold: 0 } }));
		frm.set_query("tms_telematics_provider", () => ({ filters: { active: 1 } }));
		frm.set_query("tms_current_location", () => ({ filters: { active: 1 } }));
		frm.set_query("tms_default_driver", () => ({ filters: { status: "Active" } }));
		frm.set_query("tms_asset", () => ({ filters: { docstatus: 1 } }));
		frm.set_query("document_type", "tms_documents", () => ({ filters: { active: 1 } }));
		frm.set_query("temperature_class", "tms_compartments", () => ({ filters: { active: 1 } }));
	},
});
