frappe.ui.form.on("Transport Trip", {
	setup(frm) {
		tms.load_settings().then(() => {
			tms.apply(frm, {"facility": "active", "segment": "segment", "route": "active", "transporter": "supplier", "vehicle": "vehicle_trip", "vehicle_type": "active", "trailer": "vehicle_trip", "driver": "driver_trip", "assistant_driver": "driver_trip", "origin": "active", "destination": "active"}, {"allocations": {"customer": "customer"}, "stops": {"exception_type": "active"}, "expenses": {"expense_item": "expense_item"}});
			tms.stop_location_query(frm, "stops");
		});
	},

	refresh(frm) {
		if (frm.is_new()) frm.set_intro(__("Assign vehicle, driver and jobs. Submitting the trip dispatches it after the Document Gate and safety checks."));
		if (frm.doc.docstatus === 0 && !frm.is_new()) {
			frm.add_custom_button(__("Check Capacity"), () => tms_trip.check_capacity(frm), __("Planning"));
		}
		if (frm.doc.docstatus === 0 && !frm.is_new() && frappe.user.has_role("Transport Operations Manager")) {
			frm.add_custom_button(__("Override Dispatch Gate"), () => tms_trip.override_gate(frm), __("Planning"));
		}
		if (frm.doc.docstatus === 1 && frm.doc.trip_status === "Completed") {
			frm.add_custom_button(__("Close Trip"), () => frappe.call({ method: "quantbit_3pl.ils_tms.events.transport_trip.close_trip", args: { name: frm.doc.name } }).then(() => frm.reload_doc()));
		}
	},
});

const tms_trip = {
	check_capacity(frm) {
		frappe.call({ method: "quantbit_3pl.ils_tms.api.check_capacity", args: { trip: frm.doc.name } }).then((r) => frappe.msgprint(r.message));
	},
	override_gate(frm) {
		frappe.prompt({ fieldname: "reason", label: __("Reason"), fieldtype: "Small Text", reqd: 1 },
			(v) => frappe.call({ method: "quantbit_3pl.ils_tms.gates.override_gate", args: { doctype: frm.doc.doctype, name: frm.doc.name, stage: "Dispatch", reason: v.reason } })
				.then(() => frappe.show_alert({ message: __("Override logged"), indicator: "orange" })));
	},
};

