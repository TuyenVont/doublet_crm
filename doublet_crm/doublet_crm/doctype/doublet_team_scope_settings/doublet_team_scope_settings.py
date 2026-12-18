from frappe.model.document import Document


class DoubleTTeamScopeSettings(Document):
	def on_update(self):
		from doublet_crm.permissions import clear_team_scope_cache

		clear_team_scope_cache()
