from uuid import uuid4

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, now_datetime
from frappe.utils.nestedset import NestedSet


class LogisticsDocument(Document):
	number_field = None

	def before_validate(self):
		if self.number_field and self.is_new():
			self.set(self.number_field, self.name)

		previous = self.get_doc_before_save()
		existing_rows = {row.name: row for row in previous.get_all_children()} if previous else {}
		for row in self.get_all_children():
			if row.meta.has_field("line_id"):
				id_field = "line_id"
			elif row.doctype == "Logistics Charge Line":
				id_field = "charge_line_id"
			else:
				continue

			original = existing_rows.get(row.name)
			original_id = original.get(id_field) if original else None
			row_id = row.get(id_field)

			if original_id and original_id != "__auto__" and row_id != original_id:
				frappe.throw(_("Row {0}: The line identifier cannot be changed.").format(row.idx))
			if not row_id or row_id == "__auto__":
				row.set(id_field, str(uuid4()))

	def validate(self):
		if self.doctype == "Logistics Checklist" and self.completed:
			if not self.completed_by:
				self.completed_by = frappe.session.user
			if not self.completed_at:
				self.completed_at = now_datetime()

		if self.doctype == "Job Relationship" and self.parent_job == self.child_job:
			frappe.throw(_("Parent Job and Child Job must be different."))

		if self.number_field or self.doctype == "Job Relationship":
			for row in [self, *self.get_all_children()]:
				if row.get("segment"):
					validate_posting_segment(row.segment)

		for row in self.get_all_children():
			if row.doctype in ("Logistics Charge Line", "Logistics Cost Accrual Line", "Logistics Segment Charge Rule Row"):
				validate_charge_code(row.charge_code)


class LogisticsSegmentTree(LogisticsDocument, NestedSet):
	def validate(self):
		super().validate()
		if self.parent_logistics_segment:
			parent = frappe.get_cached_value(
				"Logistics Segment", self.parent_logistics_segment, ["company", "is_group"], as_dict=True
			)
			if not parent.is_group or parent.company != self.company:
				frappe.throw(_("Choose a group segment from the same company as the parent."))

		if self.get_doc_before_save() and self.has_value_changed("company"):
			if frappe.db.exists("Logistics Segment", {"parent_logistics_segment": self.name}):
				frappe.throw(_("Move the child segments before changing this segment's company."))


class LogisticsLog(LogisticsDocument):
	@classmethod
	def clear_old_logs(cls, days):
		if days > 0:
			frappe.db.delete(cls.log_doctype, {"creation": ("<", add_days(now_datetime(), -days))})


def validate_posting_segment(segment):
	record = frappe.get_cached_value("Logistics Segment", segment, ["active", "is_group"], as_dict=True)
	if record and (not record.active or record.is_group):
		frappe.throw(_("Use an active, non-group Logistics Segment. {0} cannot be used.").format(segment))


def validate_charge_code(code):
	if not code:
		return

	item = frappe.get_cached_value("Item", code, ["item_group", "disabled", "is_stock_item"], as_dict=True)
	if item and (item.item_group != "Logistics Charges" or item.disabled or item.is_stock_item):
		frappe.throw(_("Choose an enabled service item from Logistics Charges. {0} cannot be used.").format(code))
