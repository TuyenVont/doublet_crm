from frappe.model.document import Document

from doublet_crm.api.lead_routing import validate_assignment_rule_doc


class DoubleTLeadAssignmentRule(Document):
	def validate(self):
		validate_assignment_rule_doc(self)
