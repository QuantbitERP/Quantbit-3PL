from quantbit_3pl.patches import logistics_core_dimensions


def after_install():
	# Frappe marks app patches complete before it runs fresh-install hooks.
	logistics_core_dimensions.execute()


def refresh_module_map():
	import frappe

	if "logistics_core" in (frappe.local.app_modules.get("quantbit_3pl") or []):
		return

	# An existing site may still hold a module map cached before Logistics Core
	# was added to modules.txt. Refresh it before Frappe walks the schema files.
	frappe.cache.delete_value("app_modules")
	frappe.client_cache.delete_value("installed_app_modules")
	frappe.setup_module_map()
