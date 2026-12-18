"""Keep the native DoubleT Deal Kanban columns aligned with Deal Stages."""

from collections import Counter
import json

import frappe
from frappe import _
from frappe.desk.doctype.kanban_board.kanban_board import get_order_for_column
from frappe.utils import now_datetime


DEAL_BOARD_NAME = "DoubleT Deal Pipeline"
OPEN_TASK_EXCLUDED_STATUSES = ("Done", "Canceled")
MAX_OVERDUE_DEAL_BATCH = 500


def _kanban_stage_names():
	filters = {}
	if frappe.db.table_exists("DoubleT Pipeline"):
		default_pipeline = frappe.db.get_value("DoubleT Pipeline", {"is_default": 1}, "name")
		if default_pipeline:
			filters["pipeline"] = default_pipeline
	return frappe.get_all(
		"DoubleT Deal Stage",
		filters=filters,
		pluck="name",
		order_by="sort_order asc, name asc",
	)


def validate_deal_kanban_board(board, method=None):
	"""Keep only real Stage columns, in master-data order, on this board."""
	if board.name != DEAL_BOARD_NAME and board.kanban_board_name != DEAL_BOARD_NAME:
		return

	if board.reference_doctype != "DoubleT Deal" or board.field_name != "stage":
		frappe.throw(_("The DoubleT Deal Pipeline must use DoubleT Deal.stage."), frappe.ValidationError)

	stage_names = _kanban_stage_names()
	if [column.column_name for column in board.columns] != stage_names:
		frappe.throw(
			_("Deal Kanban columns are managed by DoubleT Deal Stage. Edit Stage records instead."),
			frappe.ValidationError,
		)


def sync_deal_kanban_board(doc=None, method=None, *args):
	"""Create or update the public Deal board using Stage names as Link values."""
	stage_names = _kanban_stage_names()
	board_exists = frappe.db.exists("Kanban Board", DEAL_BOARD_NAME)
	if not stage_names and not board_exists:
		return None

	if board_exists:
		board = frappe.get_doc("Kanban Board", DEAL_BOARD_NAME)
		if board.reference_doctype != "DoubleT Deal" or board.field_name != "stage":
			frappe.throw(_("The DoubleT Deal Pipeline board name is already in use."), frappe.ValidationError)
	else:
		board = frappe.get_doc({
			"doctype": "Kanban Board",
			"kanban_board_name": DEAL_BOARD_NAME,
			"reference_doctype": "DoubleT Deal",
			"field_name": "stage",
			"private": 0,
		})

	if [column.column_name for column in board.columns] == stage_names and all(
		column.order for column in board.columns
	):
		return board

	previous_columns = {column.column_name: column for column in board.columns}
	renamed_from = args[0] if method == "after_rename" and len(args) >= 2 else None
	renamed_to = args[1] if method == "after_rename" and len(args) >= 2 else None
	board.set("columns", [])
	for stage_name in stage_names:
		previous = previous_columns.get(stage_name)
		if not previous and stage_name == renamed_to:
			previous = previous_columns.get(renamed_from)
		board.append("columns", {
			"column_name": stage_name,
			"status": previous.status if previous else "Active",
			"indicator": previous.indicator if previous else "Gray",
			"order": previous.order if previous and previous.order else get_order_for_column(board, stage_name),
		})

	if board.is_new():
		board.insert(ignore_permissions=True)
	else:
		board.save(ignore_permissions=True)
	return board


def _parse_deal_names(deals):
	if deals is None or deals == "":
		return []
	if isinstance(deals, str):
		try:
			deals = json.loads(deals)
		except ValueError:
			frappe.throw(_("Invalid deals filter payload."), frappe.ValidationError)
	if not isinstance(deals, (list, tuple)):
		frappe.throw(_("Deals must be a list of Deal IDs."), frappe.ValidationError)

	seen = set()
	names = []
	for item in deals:
		if not isinstance(item, str):
			frappe.throw(_("Deal ID must be a string."), frappe.ValidationError)
		name = item.strip()
		if name and name not in seen:
			seen.add(name)
			names.append(name)

	if len(names) > MAX_OVERDUE_DEAL_BATCH:
		frappe.throw(
			_("Cannot request overdue task counts for more than {0} deals.").format(MAX_OVERDUE_DEAL_BATCH),
			frappe.ValidationError,
		)
	return names


@frappe.whitelist()
def get_overdue_task_counts(deals=None):
	"""Return permission-scoped overdue DoubleT Task counts keyed by Deal name."""
	if frappe.session.user == "Guest" or not frappe.has_permission("DoubleT Deal", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	names = _parse_deal_names(deals)
	if not names:
		return {"counts": {}, "restricted": False}

	readable_deals = frappe.get_list(
		"DoubleT Deal",
		filters={"name": ["in", names]},
		pluck="name",
		limit_page_length=0,
	)
	if not readable_deals:
		return {"counts": {}, "restricted": False}

	if not frappe.has_permission("DoubleT Task", "read"):
		return {"counts": {}, "restricted": True}

	overdue_deal_names = frappe.get_list(
		"DoubleT Task",
		filters=[
			["reference_doctype", "=", "DoubleT Deal"],
			["reference_docname", "in", readable_deals],
			["status", "not in", OPEN_TASK_EXCLUDED_STATUSES],
			["due_date", "is", "set"],
			["due_date", "<", now_datetime()],
		],
		pluck="reference_docname",
		limit_page_length=0,
	)
	return {
		"counts": dict(Counter(overdue_deal_names)),
		"restricted": False,
	}
