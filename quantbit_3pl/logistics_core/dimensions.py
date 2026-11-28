import frappe

from quantbit_3pl.logistics_core.document import validate_posting_segment

POSTING_TABLES = {
	"Sales Invoice": ("items",),
	"Purchase Invoice": ("items",),
	"Journal Entry": ("accounts",),
	"Payment Entry": ("deductions",),
}


def default_dimensions(doc, method=None):
	for fieldname, reference in frappe.get_all(
		"Accounting Dimension",
		filters={"document_type": ("in", ("Logistics Segment", "Logistics Job")), "disabled": 0},
		fields=["fieldname", "document_type"],
		as_list=True,
	):
		header_value = doc.get(fieldname)
		if header_value and reference == "Logistics Segment":
			validate_posting_segment(header_value)

		for table in POSTING_TABLES[doc.doctype]:
			for row in doc.get(table) or []:
				if not row.meta.has_field(fieldname):
					continue

				if header_value and not row.get(fieldname):
					row.set(fieldname, header_value)

				if row.get(fieldname) and reference == "Logistics Segment":
					validate_posting_segment(row.get(fieldname))
