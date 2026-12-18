app_name = "doublet_crm"
app_title = "DoubleT CRM"
app_publisher = "tuyen"
app_description = "crm"
app_email = "23521756@gm.uit.edu.vn"
app_license = "mit"

# Apps
# ------------------

fixtures = [
        {
                "doctype": "Role",
                "filters": [
                        ["name", "in", ["Call Log Viewer", "Call Log API", "WooCommerce Integration"]],
                ],
        },
]


# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "doublet_crm",
# 		"logo": "/assets/doublet_crm/logo.png",
# 		"title": "DoubleT CRM",
# 		"route": "/doublet_crm",
# 		"has_permission": "doublet_crm.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/doublet_crm/css/doublet_crm.css"
# app_include_js = "/assets/doublet_crm/js/doublet_crm.js"

# include js, css files in header of web template
# web_include_css = "/assets/doublet_crm/css/doublet_crm.css"
# web_include_js = "/assets/doublet_crm/js/doublet_crm.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "doublet_crm/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "doublet_crm/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

website_route_rules = [
	{"from_route": "/doublet-crm/<path:app_path>", "to_route": "doublet_crm"},
	{"from_route": "/doublet-crm", "to_route": "doublet_crm"},
]

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "doublet_crm.utils.jinja_methods",
# 	"filters": "doublet_crm.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "doublet_crm.install.before_install"
after_install = "doublet_crm.email_inbox_schema.sync"

after_migrate = [
	"doublet_crm.email_inbox_schema.sync",
	"doublet_crm.kanban.sync_deal_kanban_board",
	"doublet_crm.dashboard.sync_dashboard",
]

# Uninstallation
# ------------

# before_uninstall = "doublet_crm.uninstall.before_uninstall"
# after_uninstall = "doublet_crm.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "doublet_crm.utils.before_app_install"
# after_app_install = "doublet_crm.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "doublet_crm.utils.before_app_uninstall"
# after_app_uninstall = "doublet_crm.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "doublet_crm.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways


permission_query_conditions = {
	"DoubleT Lead": "doublet_crm.permissions.get_crm_permission_query_conditions",
	"DoubleT Contact": "doublet_crm.permissions.get_crm_permission_query_conditions",
	"DoubleT Company": "doublet_crm.permissions.get_crm_permission_query_conditions",
	"DoubleT Deal": "doublet_crm.permissions.get_crm_permission_query_conditions",
        "DoubleT Conversation": "doublet_crm.zalo_workflow.conversation_query",
        "DoubleT Message": "doublet_crm.zalo_workflow.message_query",
        "DoubleT Conversation CSAT": "doublet_crm.api.contact_center.csat_permission_query",
        "DoubleT Call Log": "doublet_crm.permissions.get_doublet_call_log_permission_query_conditions",
        "DoubleT Task": "doublet_crm.permissions.get_doublet_task_permission_query_conditions",
        "DoubleT Call Event": "doublet_crm.permissions.get_doublet_call_event_permission_query_conditions",
	"DoubleT Appointment": "doublet_crm.permissions.get_doublet_appointment_permission_query_conditions",
	"DoubleT Duplicate Merge Request": "doublet_crm.api.duplicate_merge.merge_request_permission_query",
	"DoubleT Sales Target": "doublet_crm.api.sales_targets.sales_target_permission_query",
	"DoubleT Saved View": "doublet_crm.api.saved_views.saved_view_permission_query",
}

has_permission = {
	"DoubleT Lead": "doublet_crm.permissions.has_crm_permission",
	"DoubleT Contact": "doublet_crm.permissions.has_crm_permission",
	"DoubleT Company": "doublet_crm.permissions.has_crm_permission",
	"DoubleT Deal": "doublet_crm.permissions.has_crm_permission",
        "DoubleT Conversation": "doublet_crm.zalo_workflow.conversation_permission",
        "DoubleT Message": "doublet_crm.zalo_workflow.message_permission",
        "DoubleT Conversation CSAT": "doublet_crm.api.contact_center.csat_has_permission",
        "DoubleT Call Log": "doublet_crm.permissions.has_doublet_call_log_permission",
        "DoubleT Task": "doublet_crm.permissions.has_doublet_task_permission",
        "DoubleT Call Event": "doublet_crm.permissions.has_doublet_call_event_permission",
	"DoubleT Appointment": "doublet_crm.permissions.has_doublet_appointment_permission",
	"DoubleT Duplicate Merge Request": "doublet_crm.api.duplicate_merge.merge_request_has_permission",
	"DoubleT Sales Target": "doublet_crm.api.sales_targets.sales_target_has_permission",
	"DoubleT Saved View": "doublet_crm.api.saved_views.saved_view_has_permission",
}


# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# DocType Class
# ---------------
# Override standard doctype classes

# override_doctype_class = {
# 	"ToDo": "custom_app.overrides.CustomToDo"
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

override_doctype_class = {
	"Email Account": "doublet_crm.email_inbound.InboxEmailAccount",
}

doc_events = {
	"Communication": {
		"before_insert": "doublet_crm.email_inbound.capture_headers",
		"validate": "doublet_crm.email_inbound.protect_projection",
		"after_insert": "doublet_crm.email_inbound.enqueue_inbound",
	},
	"DoubleT Lead": {
		"validate": "doublet_crm.permissions.validate_crm_protected_fields",
		"after_insert": "doublet_crm.api.n8n.on_lead_after_insert",
		"on_update": "doublet_crm.api.n8n.on_lead_on_update",
	},
	"DoubleT Task": {
		"after_insert": "doublet_crm.api.n8n.on_task_after_insert",
	},
	"DoubleT Contact": {
		"validate": "doublet_crm.permissions.validate_crm_protected_fields",
	},
	"DoubleT Company": {
		"validate": "doublet_crm.permissions.validate_crm_protected_fields",
	},
	"DoubleT Deal": {
		"validate": "doublet_crm.permissions.validate_crm_protected_fields",
	},
	"DoubleT Call Log": {
		"on_trash": "doublet_crm.call_log.ai_summary.remove_call_summary",
	},
	"DoubleT Deal Stage": {
		"on_update": "doublet_crm.kanban.sync_deal_kanban_board",
		"after_delete": "doublet_crm.kanban.sync_deal_kanban_board",
		"after_rename": "doublet_crm.kanban.sync_deal_kanban_board",
	},
	"Kanban Board": {
		"validate": "doublet_crm.kanban.validate_deal_kanban_board",
	},
}

# Scheduled Tasks
# ---------------

scheduler_events = {
	"hourly": [
		"doublet_crm.email_inbound.retry_pending",
		"doublet_crm.api.scheduled_reports.process_due_scheduled_reports",
	],
	"cron": {
		"* * * * *": [
			"doublet_crm.reminders.send_due_reminders",
			"doublet_crm.api.contact_center.dispatch_due_sla_alerts",
		],
	},
	"daily": [
		"doublet_crm.woocommerce.purge_expired_retry_payloads",
		"doublet_crm.api.recurring_deals.process_due_renewals",
	],
# 	"all": [
# 		"doublet_crm.tasks.all"
# 	],
# 	"daily": [
# 		"doublet_crm.tasks.daily"
# 	],
# 	"hourly": [
# 		"doublet_crm.tasks.hourly"
# 	],
# 	"weekly": [
# 		"doublet_crm.tasks.weekly"
# 	],
# 	"monthly": [
# 		"doublet_crm.tasks.monthly"
# 	],
}

# Testing
# -------

# before_tests = "doublet_crm.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "doublet_crm.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "doublet_crm.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["doublet_crm.utils.before_request"]
# after_request = ["doublet_crm.utils.after_request"]

# Job Events
# ----------
# before_job = ["doublet_crm.utils.before_job"]
# after_job = ["doublet_crm.utils.after_job"]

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
# 	"doublet_crm.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []
