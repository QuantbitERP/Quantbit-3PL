frappe.ui.form.on("Transport Job", {
	setup(frm) {
		tms.load_settings().then(() => {
			tms.apply(frm, {"customer": "customer", "billing_party": "customer", "segment": "segment", "service_profile": "active", "transport_mode": "active", "route": "active", "origin": "active", "destination": "active", "vehicle_type": "active", "transporter": "supplier", "container_type": "active", "dangerous_goods_classification": "active", "temperature_class": "active"}, {});
		});
	},

	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Jobs are created from a submitted Transport Request. Submitting a job creates its revenue Charge Entry."));
		if (frm.doc.docstatus === 0 && !frm.is_new()) {
			frm.add_custom_button(__("Resolve Rate"), () => frappe.call({ method: "quantbit_3pl.ils_tms.api.resolve_rate", args: { transport_job: frm.doc.name } })
				.then((r) => frappe.msgprint(r.message && r.message.length ? r.message.map((l) => `${l.charge_item}: ${l.rate} (${l.contract})`).join("<br>") : __("No rate found."))));
		}
	},
});
