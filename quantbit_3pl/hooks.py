app_name = "quantbit_3pl"
app_title = "Quantbit-3PL"
app_publisher = "Quantbit Technologies Pvt Ltd"
app_description = "3PL system"
app_email = "support@quantbit.io"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "quantbit_3pl",
# 		"logo": "/assets/quantbit_3pl/logo.png",
# 		"title": "Quantbit-3PL",
# 		"route": "/quantbit_3pl",
# 		"has_permission": "quantbit_3pl.api.permission.has_app_permission",
# 	}
# ]

# The dock, the rail down the left of the desk, is a document rather than a hook. Author it in
# Manage Dock on a developer-mode site and press Export to App, and it is written to
# `quantbit_3pl/dock/quantbit_3pl/quantbit_3pl.json` for git to carry. An app that ships none has no
# rail: its sidebar gets a switcher in the header instead.
#
# A companion app, one that extends a host app rather than standing on its own, says so with
# `mount_on` on that same record, and its entries are appended to the host's rail. Mounting keeps
# the companion off the apps screen, so it takes precedence over any add_to_apps_screen above.

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/quantbit_3pl/css/quantbit_3pl.css"
# app_include_js = "/assets/quantbit_3pl/js/quantbit_3pl.js"

# include js, css files in header of web template
# web_include_css = "/assets/quantbit_3pl/css/quantbit_3pl.css"
# web_include_js = "/assets/quantbit_3pl/js/quantbit_3pl.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "quantbit_3pl/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_kanban_js = {"doctype" : "public/js/doctype_kanban.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "quantbit_3pl/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "quantbit_3pl.utils.jinja_methods",
# 	"filters": "quantbit_3pl.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "quantbit_3pl.install.before_install"
# after_install = "quantbit_3pl.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "quantbit_3pl.uninstall.before_uninstall"
# after_uninstall = "quantbit_3pl.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "quantbit_3pl.utils.before_app_install"
# after_app_install = "quantbit_3pl.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "quantbit_3pl.utils.before_app_uninstall"
# after_app_uninstall = "quantbit_3pl.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "quantbit_3pl.build.after_build"

# To hook into the build process of other apps
# The list of apps being built is passed as an argument

# after_app_build = "quantbit_3pl.build.after_app_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "quantbit_3pl.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["quantbit_3pl.search.awesomebar_results"]

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"quantbit_3pl.tasks.all"
# 	],
# 	"daily": [
# 		"quantbit_3pl.tasks.daily"
# 	],
# 	"hourly": [
# 		"quantbit_3pl.tasks.hourly"
# 	],
# 	"weekly": [
# 		"quantbit_3pl.tasks.weekly"
# 	],
# 	"monthly": [
# 		"quantbit_3pl.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "quantbit_3pl.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "quantbit_3pl.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "quantbit_3pl.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "quantbit_3pl.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["quantbit_3pl.utils.before_request"]
# after_request = ["quantbit_3pl.utils.after_request"]

# Job Events
# ----------
# before_job = ["quantbit_3pl.utils.before_job"]
# after_job = ["quantbit_3pl.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"quantbit_3pl.auth.validate"
# ]

# on_social_login = "quantbit_3pl.auth.on_social_login"

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []



required_apps = ["erpnext"]

from quantbit_3pl.ils_tms.constants import ROLES as TMS_ROLES, WORKFLOW_NAMES as TMS_WORKFLOWS  # noqa: E402

TMS_WORKFLOW_STATES = ["Draft", "Pending Approval", "Credit Hold", "Approved", "Rejected", "Variance Review", "Disputed", "Completed", "Ready", "Settled"]
TMS_WORKFLOW_ACTIONS = ["Submit", "Send for Approval", "Approve", "Reject", "Release Hold", "Reopen", "Send for Review", "Dispute", "Complete", "Mark Ready", "Settle"]

app_include_js = ["/assets/quantbit_3pl/js/tms.js"]

# Fixtures, in dependency order: Item Group, Roles, Workflows, Document Gates; then tms_ custom fields and the other TMS seed data.
fixtures = [
	{"dt": "Item Group", "filters": [["name", "in", ["Logistics Charges", "Transport Expenses"]]]},
	{"dt": "Role", "filters": [["name", "in", ["Logistics Manager", "Logistics User", *TMS_ROLES]]]},
	{"dt": "Workflow State", "filters": [["name", "in", TMS_WORKFLOW_STATES]]},
	{"dt": "Workflow Action Master", "filters": [["name", "in", TMS_WORKFLOW_ACTIONS]]},
	{"dt": "Workflow", "filters": [["name", "in", TMS_WORKFLOWS]]},
	{"dt": "Document Gate", "filters": [["name", "like", "TMS-%"]]},
	{"dt": "Issue Type", "filters": [["name", "=", "Transport Exception"]]},
	{"dt": "Issue Priority", "filters": [["name", "=", "Critical"]]},
	{"dt": "Custom Field", "filters": [["fieldname", "like", "tms\\_%"], ["module", "=", "Transport Management System(TMS)"]]},
]

before_install = "quantbit_3pl.logistics_core.install.refresh_module_map"
before_migrate = "quantbit_3pl.logistics_core.install.refresh_module_map"
after_install = "quantbit_3pl.logistics_core.install.after_install"
before_uninstall = "quantbit_3pl.ils_tms.uninstall.before_uninstall"

# ERPNext includes Journal Entry Account in its dimension list. Add the header
# so values can also be entered once on a journal and defaulted to its rows.
accounting_dimension_doctypes = ["Journal Entry"]

doctype_js = {
	"Vehicle": "public/js/tms_vehicle.js",
	"Driver": "public/js/tms_driver.js",
	"Issue": "public/js/tms_issue.js",
	"Purchase Order": ["public/js/tms_purchase_order.js"],
	"Item": ["public/js/logistics_item.js", "public/js/tms_item.js"],
	"Contract": "public/js/logistics_contract.js",
	"Integration Request": "public/js/logistics_integration_request.js",
	"Sales Invoice": "public/js/logistics_dimensions.js",
	"Purchase Invoice": ["public/js/logistics_dimensions.js", "public/js/tms_purchase_invoice.js"],
	"Journal Entry": "public/js/logistics_dimensions.js",
	"Payment Entry": "public/js/logistics_dimensions.js",
}

_E = "quantbit_3pl.ils_tms.events."

doc_events = {
	"Item": {"validate": "quantbit_3pl.logistics_core.reuse.validate_charge_item"},
	"Contract": {"validate": "quantbit_3pl.logistics_core.reuse.validate_logistics_contract"},
	"Integration Request": {"validate": "quantbit_3pl.logistics_core.reuse.validate_logistics_message"},
	("Sales Invoice", "Purchase Invoice", "Journal Entry", "Payment Entry"): {
		"before_validate": "quantbit_3pl.logistics_core.dimensions.default_dimensions",
	},
	"Transport Request": {"validate": _E + "transport_request.validate", "before_submit": _E + "transport_request.before_submit",
		"on_submit": _E + "transport_request.on_submit", "on_update_after_submit": _E + "transport_request.on_update_after_submit",
		"before_cancel": _E + "transport_request.before_cancel", "on_cancel": _E + "transport_request.on_cancel"},
	"Transport Job": {"validate": _E + "transport_job.validate", "on_submit": _E + "transport_job.on_submit",
		"before_cancel": _E + "transport_job.before_cancel", "on_cancel": _E + "transport_job.on_cancel"},
	"Transport Trip": {"validate": _E + "transport_trip.validate", "on_update": _E + "transport_trip.on_update",
		"before_submit": _E + "transport_trip.before_submit", "on_submit": _E + "transport_trip.on_submit",
		"on_update_after_submit": _E + "transport_trip.on_update_after_submit", "before_cancel": _E + "transport_trip.before_cancel",
		"on_cancel": _E + "transport_trip.on_cancel"},
	"Proof of Delivery": {"validate": _E + "proof_of_delivery.validate", "before_submit": _E + "proof_of_delivery.before_submit",
		"on_submit": _E + "proof_of_delivery.on_submit", "on_update_after_submit": _E + "proof_of_delivery.on_update_after_submit",
		"on_cancel": _E + "proof_of_delivery.on_cancel"},
	"Dock Appointment": {"validate": _E + "dock_appointment.validate", "on_update": _E + "dock_appointment.on_update"},
	"Transport Cost Allocation": {"validate": _E + "transport_cost_allocation.validate", "before_submit": _E + "transport_cost_allocation.before_submit",
		"on_submit": _E + "transport_cost_allocation.on_submit", "on_cancel": _E + "transport_cost_allocation.on_cancel"},
	"Trip Settlement": {"validate": _E + "trip_settlement.validate", "before_submit": _E + "trip_settlement.before_submit",
		"on_submit": _E + "trip_settlement.on_submit"},
	"Vehicle Insurance Policy": {"validate": _E + "misc.policy_validate", "on_submit": _E + "misc.policy_on_submit"},
	"Container Movement": {"validate": _E + "misc.container_validate", "on_update": _E + "misc.container_on_update"},
	"Transport Rate Exception": {"on_update": _E + "misc.rate_exception_on_update"},
	"Transport Rate Contract": {"validate": _E + "rate_contract.validate", "on_submit": _E + "rate_contract.on_submit"},
	"Issue": {"after_insert": _E + "misc.issue_after_save", "on_update": _E + "misc.issue_after_save"},
	"Logistics Checklist": {"on_update": _E + "misc.checklist_on_update"},
	"Logistics Charge Entry": {"validate": _E + "misc.charge_entry_validate", "on_update": _E + "misc.charge_entry_after_update"},
	"Vehicle": {"validate": _E + "misc.vehicle_validate"},
	"Driver": {"validate": _E + "misc.driver_validate"},
	"Purchase Order": {"validate": _E + "misc.po_validate", "on_update": _E + "misc.po_on_update"},
	"Integration Request": {"after_insert": _E + "telematics.after_insert"},
}
doc_events["Item"] = {"validate": "quantbit_3pl.logistics_core.reuse.validate_charge_item"}
doc_events["Contract"] = {"validate": "quantbit_3pl.logistics_core.reuse.validate_logistics_contract"}
doc_events["Integration Request"] = {
	"validate": "quantbit_3pl.logistics_core.reuse.validate_logistics_message",
	"after_insert": _E + "telematics.after_insert",
}
doc_events["Purchase Invoice"] = {"validate": _E + "invoices.pi_validate", "on_submit": _E + "invoices.pi_on_submit", "on_cancel": _E + "invoices.pi_on_cancel"}
doc_events["Sales Invoice"] = {"on_submit": _E + "invoices.si_on_submit", "on_cancel": _E + "invoices.si_on_cancel"}

scheduler_events = {
	"hourly": ["quantbit_3pl.ils_tms.tasks.hourly"],
	"daily": ["quantbit_3pl.ils_tms.tasks.daily"],
	"cron": {"0 23 28-31 * *": ["quantbit_3pl.ils_tms.tasks.month_end"]},
}

permission_query_conditions = {
	"Transport Trip": "quantbit_3pl.ils_tms.permissions.trip_query",
	"Proof of Delivery": "quantbit_3pl.ils_tms.permissions.pod_query",
	"Purchase Order": "quantbit_3pl.ils_tms.permissions.po_query",
	"Purchase Invoice": "quantbit_3pl.ils_tms.permissions.pi_query",
}
has_permission = {
	"Transport Trip": "quantbit_3pl.ils_tms.permissions.trip_has_permission",
	"Proof of Delivery": "quantbit_3pl.ils_tms.permissions.pod_has_permission",
	"Purchase Order": "quantbit_3pl.ils_tms.permissions.po_has_permission",
	"Purchase Invoice": "quantbit_3pl.ils_tms.permissions.pi_has_permission",
}


# --- FFMS & CFS WORKFLOWS & DOC_EVENTS ---
_FFMS_E = "quantbit_3pl.ils_ffms.events."
_CFS_E = "quantbit_3pl.ils_cfs.events."

doc_events.update({
	"Freight Quotation": {
		"validate": _FFMS_E + "commercial.quotation_validate",
		"on_update": _FFMS_E + "commercial.quotation_on_update",
	},
	"Freight Booking": {
		"validate": _FFMS_E + "commercial.booking_validate",
		"on_submit": _FFMS_E + "commercial.booking_on_submit",
		"on_cancel": _FFMS_E + "commercial.booking_on_cancel",
	},
	"Freight Schedule": {
		"on_update": _FFMS_E + "shipment.schedule_on_update",
	},
	"Freight Shipment": {
		"validate": _FFMS_E + "shipment.shipment_validate",
		"on_update": _FFMS_E + "shipment.shipment_on_update",
	},
	"House Bill of Lading AWB": {
		"on_update": _FFMS_E + "documents.hbl_on_update",
	},
	"Master Bill of Lading AWB": {
		"on_update": _FFMS_E + "documents.mbl_on_update",
	},
	"Freight Customs Declaration": {
		"on_update": _FFMS_E + "documents.customs_on_update",
	},
	"Freight Demurrage Detention Calculation": {
		"on_update": _FFMS_E + "billing.dd_on_update",
	},
	"CFS Container Advice": {
		"on_update": _CFS_E + "gate.advice_on_update",
	},
	"CFS Gate In": {
		"validate": _CFS_E + "gate.gate_in_validate",
		"on_update": _CFS_E + "gate.gate_in_on_update",
	},
	"CFS Destuffing Order": {
		"on_update": _CFS_E + "operations.destuffing_on_update",
	},
	"CFS Stuffing Order": {
		"on_update": _CFS_E + "operations.stuffing_on_update",
	},
	"CFS Customs Entry": {
		"on_update": _CFS_E + "release.customs_on_update",
	},
	"CFS Container Release Order": {
		"validate": _CFS_E + "release.release_order_validate",
		"on_update": _CFS_E + "release.release_order_on_update",
	},
	"CFS DO Amendment": {
		"on_update": _CFS_E + "release.do_amendment_on_update",
	},
	"CFS Gate Out": {
		"validate": _CFS_E + "release.gate_out_validate",
		"on_update": _CFS_E + "release.gate_out_on_update",
	},
	"CFS Storage Accrual": {
		"on_update": _CFS_E + "billing.storage_accrual_on_update",
	},
	"Logistics Billing Batch": {
		"on_update": [
			_FFMS_E + "billing.billing_batch_on_update",
			_CFS_E + "billing.billing_batch_on_update",
		],
	},
})

scheduler_events["daily"].extend([
	"quantbit_3pl.ils_ffms.tasks.daily",
	"quantbit_3pl.ils_cfs.tasks.daily",
])




add_to_apps_screen = [
	{
		"name": "quantbit_3pl",
		"logo": "/assets/quantbit_3pl/images/quantbit-3pl-logo.svg",
		"title": "Quantbit 3PL",
		"route": "/desk/ils-logistics",
	}
]
