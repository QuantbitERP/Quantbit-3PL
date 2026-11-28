frappe.provide("quantbit_3pl.logistics_core");

if (!quantbit_3pl.logistics_core.dimension_queries_registered) {
	quantbit_3pl.logistics_core.dimension_queries_registered = true;
	const logisticsPostingTables = {
		"Sales Invoice": "items",
		"Purchase Invoice": "items",
		"Journal Entry": "accounts",
		"Payment Entry": "deductions",
	};

	for (const [doctype, table] of Object.entries(logisticsPostingTables)) {
		frappe.ui.form.on(doctype, {
			setup(frm) {
				const filters = { active: 1, is_group: 0 };
				if (frm.fields_dict.logistics_segment) {
					frm.set_query("logistics_segment", () => ({ filters }));
				}
				const rowType = frm.fields_dict[table]?.df.options;
				if (rowType && frappe.meta.get_docfield(rowType, "logistics_segment")) {
					frm.set_query("logistics_segment", table, () => ({ filters }));
				}
			},
		});
	}
}
