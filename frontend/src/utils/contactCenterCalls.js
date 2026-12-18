const customerRoutes = {
  'DoubleT Lead': ['LeadDetail', 'leadId'],
  'DoubleT Contact': ['ContactDetail', 'contactId'],
}

export function callCustomerRoute(customer) {
  const target = customerRoutes[customer?.doctype]
  if (!target) return null
  const [name, param] = target
  return { name, params: { [param]: customer.name }, hash: '#calls' }
}

export function formatCallTime(value) {
  if (!value) return '—'
  const raw = String(value).trim()
  const match = /^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2}))?/.exec(raw)
  if (match) {
    const datePart = `${match[3]}/${match[2]}/${match[1]}`
    return match[4] && match[5] ? `${datePart} ${match[4]}:${match[5]}` : datePart
  }
  const date = new Date(raw.replace(' ', 'T'))
  if (Number.isNaN(date.getTime())) return value
  const dd = String(date.getDate()).padStart(2, '0')
  const mm = String(date.getMonth() + 1).padStart(2, '0')
  const yyyy = date.getFullYear()
  const hh = String(date.getHours()).padStart(2, '0')
  const min = String(date.getMinutes()).padStart(2, '0')
  return `${dd}/${mm}/${yyyy} ${hh}:${min}`
}

export const caseStatusTheme = {
  Waiting: 'orange',
  'In Progress': 'blue',
  Resolved: 'green',
}

export function callOutcomeTheme(status) {
  if (status === 'Completed') return 'green'
  if (['Missed', 'No Answer', 'Failed'].includes(status)) return 'red'
  if (status === 'Busy') return 'orange'
  return 'gray'
}
