frappe.ui.form.on("Logistics Location Group", {
	setup(frm) {
		frm.set_query("location", "locations", () => ({ filters: { active: 1 } }));
	},
});
