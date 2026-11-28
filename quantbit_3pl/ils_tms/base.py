"""Common controller base for TMS DocTypes."""
from uuid import uuid4

import frappe
from frappe import _
from frappe.model.document import Document

ID_FIELDS = (
	"stop_id", "line_id", "rate_line_id", "compartment_id", "request_line_id", "allocation_id",
	"trip_stop_id", "trip_expense_id", "pod_line_id", "allocation_line_id",
)


class TMSDocument(Document):
	"""Fills the hidden UUID of child rows and refuses to change it once saved."""

	def before_validate(self):
		self.ensure_line_ids()
		if self.meta.has_field("company") and not self.get("company") and not self.meta.get_field("company").fetch_from:
			self.company = frappe.defaults.get_user_default("Company") or frappe.defaults.get_global_default("company")

	def ensure_line_ids(self):
		previous = self.get_doc_before_save()
		existing = {row.name: row for row in previous.get_all_children()} if previous else {}
		for row in [self, *self.get_all_children()]:
			for fieldname in ID_FIELDS:
				if not row.meta.has_field(fieldname) or row is self:
					continue
				original = existing.get(row.name)
				original_id = original.get(fieldname) if original else None
				if original_id and row.get(fieldname) != original_id:
					frappe.throw(_("Row {0}: {1} cannot be changed.").format(row.idx, row.meta.get_label(fieldname)))
				if not row.get(fieldname):
					row.set(fieldname, str(uuid4()))
