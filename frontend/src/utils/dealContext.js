export function contactsForCompany(contacts, company) {
  if (!company) return []
  return (contacts || []).filter(contact => contact.company === company)
}

export function representativeDefault(contacts) {
  return contacts?.length === 1 ? contacts[0].name : ''
}

export function customerContextFromSource({ contact = null, company = null } = {}) {
  if (company) {
    return { deal_type: 'COMPANY', company: company.name, contact: '' }
  }
  if (contact) {
    return { deal_type: 'PERSONAL', company: '', contact: contact.name }
  }
  return { deal_type: '', company: '', contact: '' }
}

export function contactCompanyDealContext(contact, readableCompany, dealType = 'COMPANY') {
  if (contact && readableCompany && contact.company === readableCompany.name && dealType === 'COMPANY') {
    return { deal_type: 'COMPANY', company: readableCompany.name, contact: contact.name }
  }
  return customerContextFromSource({ contact })
}

export function emptyDealForm() {
  return {
    deal_title: '',
    amount: '',
    stage: '',
    deal_type: '',
    contact: '',
    company: '',
    expected_close_date: '',
  }
}

export function createLatestRequestGate() {
  let current = 0
  return {
    next() {
      current += 1
      return current
    },
    isCurrent(request) {
      return request === current
    },
    invalidate() {
      current += 1
    },
  }
}
