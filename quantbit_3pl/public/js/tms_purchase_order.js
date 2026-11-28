frappe.ui.form.on("Purchase Order", {
	setup(frm) {
		frm.set_query("tms_vehicle", () => ({ filters: { tms_active: 1 } }));
		frm.set_query("tms_trip", () => ({ filters: { docstatus: ["<", 2] } }));
	},
});
