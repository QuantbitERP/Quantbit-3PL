from frappe.modules.utils import sync_customizations


def execute():
	# Preserve this patch for existing sites that have yet to apply it.
	sync_customizations("quantbit_3pl")
