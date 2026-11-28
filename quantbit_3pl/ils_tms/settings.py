"""Transport Settings access and migration guards."""
import frappe


def get_settings():
	return frappe.get_cached_doc("Transport Settings")


def setting(fieldname, default=None):
	value = get_settings().get(fieldname)
	return default if value in (None, "") else value


def hooks_enabled():
	"""False while migrating, installing, patching or importing migrated documents."""
	flags = frappe.flags
	return not (
		flags.in_migrate or flags.in_install or flags.in_patch or flags.in_import
		or flags.get("ils_migration") or flags.get("tms_skip_hooks")
	)
