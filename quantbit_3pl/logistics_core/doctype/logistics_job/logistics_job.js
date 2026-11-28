frappe.ui.form.on("Logistics Job", {
	setup(frm) {
		frm.set_query("service_type", () => ({ filters: { active: 1 } }));
		frm.set_query("customer", () => ({ filters: { disabled: 0 } }));
		frm.set_query("segment", () => ({ filters: { active: 1, is_group: 0 } }));
		frm.set_query("billing_profile", () => ({ filters: { active: 1 } }));
		frm.set_query("origin", () => ({ filters: { active: 1 } }));
		frm.set_query("location", () => ({ filters: { active: 1 } }));
		frm.set_query("transport_mode", () => ({ filters: { active: 1 } }));
		frm.set_query("destination", () => ({ filters: { active: 1 } }));
		frm.set_query("trade_lane", () => ({ filters: { active: 1 } }));
		frm.set_query("cargo_class", () => ({ filters: { active: 1 } }));
		frm.set_query("commodity_group", () => ({ filters: { active: 1 } }));
		frm.set_query("milestone_template", () => ({ filters: { active: 1 } }));
		frm.set_query("service_type", "services", () => ({ filters: { active: 1 } }));
		frm.set_query("segment", "services", () => ({ filters: { active: 1, is_group: 0 } }));
		frm.set_query("party_role", "parties", () => ({ filters: { active: 1 } }));
		frm.set_query("reference_type", "references", () => ({ filters: { active: 1 } }));
		frm.set_query("document_type", "documents", () => ({ filters: { active: 1 } }));
	},
	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Set the company, customer and service before adding job details."));
	},
});
