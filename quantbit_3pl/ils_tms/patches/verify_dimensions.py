import frappe


def execute():
	"""Core registers the accounting dimensions; TMS only verifies (never registers) them."""
	for name in ("Logistics Job", "Logistics Segment"):
		if not frappe.db.exists("Accounting Dimension", {"document_type": name, "disabled": 0}):
			frappe.log_error(
				f"{name} is not registered as an Accounting Dimension. logistics_core owns it; TMS will not register it.",
				"TMS dimension check",
			)
			print(f"WARNING: accounting dimension {name} missing (owned by logistics_core).")
