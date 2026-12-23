from frappe.model.document import Document

from doublet_crm.marketing_attribution import normalize_customer_segment


class DoubleTCompany(Document):
	def validate(self):
		self.customer_segment = normalize_customer_segment(self.get("customer_segment"))


