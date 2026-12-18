export const HYGIENE_TABS = [
  { key: 'needs-review', label: 'Needs Review' },
  { key: 'duplicates', label: 'Duplicates' },
  { key: 'requests', label: 'Merge Requests' },
]

export const ENTITY_OPTIONS = [
  { value: 'DoubleT Contact', label: 'Contacts' },
  { value: 'DoubleT Company', label: 'Companies' },
  { value: 'DoubleT Lead', label: 'Leads' },
]

export const CHANNEL_META = {
  zalo: { label: 'Zalo OA', badgeClass: 'bg-blue-50 text-blue-700 border-blue-200' },
  email: { label: 'Email', badgeClass: 'bg-amber-50 text-amber-800 border-amber-200' },
  woocommerce: { label: 'WooCommerce', badgeClass: 'bg-purple-50 text-purple-700 border-purple-200' },
}

export const CONFIDENCE_META = {
  Definite: { label: 'Definite Duplicate', badgeClass: 'bg-red-50 text-red-700 border-red-200' },
  Probable: { label: 'Probable Duplicate', badgeClass: 'bg-amber-50 text-amber-800 border-amber-200' },
  Manual: { label: 'Manual', badgeClass: 'bg-gray-100 text-gray-700 border-gray-200' },
}

export const REQUEST_STATUS_META = {
  Pending: { label: 'Pending', badgeClass: 'bg-amber-50 text-amber-800 border-amber-200' },
  Approved: { label: 'Approved', badgeClass: 'bg-blue-50 text-blue-700 border-blue-200' },
  Merged: { label: 'Merged', badgeClass: 'bg-emerald-50 text-emerald-800 border-emerald-200' },
  Rejected: { label: 'Rejected', badgeClass: 'bg-red-50 text-red-700 border-red-200' },
  Cancelled: { label: 'Cancelled', badgeClass: 'bg-gray-100 text-gray-600 border-gray-200' },
  Failed: { label: 'Failed', badgeClass: 'bg-red-50 text-red-700 border-red-200' },
  Dismissed: { label: 'Kept Separate', badgeClass: 'bg-slate-100 text-slate-700 border-slate-200' },
}

export const IMPACT_LABELS = {
  contacts: 'Contacts',
  deals: 'Deals',
  deal_contacts: 'Deal Contacts',
  quotations: 'Quotations',
  orders: 'Orders',
  leads: 'Converted Leads',
  conversations: 'Zalo Conversations',
  conversation_csat: 'CSAT Records',
  woo_customers: 'WooCommerce Customers',
  woo_orders: 'WooCommerce Orders',
  woo_logs: 'WooCommerce Logs',
  woo_resolutions: 'WooCommerce Resolutions',
  assignment_logs: 'Assignment Logs',
  n8n_logs: 'n8n Logs',
  tasks: 'Tasks',
  notes: 'Notes',
  appointments: 'Appointments',
  calls: 'Call Logs',
  communications: 'Emails',
  comments: 'Comments',
  files: 'Files',
}

export function normalizeHygieneTab(value) {
  const v = String(value || '').trim().toLowerCase()
  return HYGIENE_TABS.some((t) => t.key === v) ? v : 'needs-review'
}

export function formatHygieneDateTime(value) {
  if (!value) return '—'
  const raw = String(value).trim().replace('T', ' ')
  const match = raw.match(/^(\d{4})-(\d{2})-(\d{2})(?:\s+(\d{2}):(\d{2}))?/)
  if (!match) return raw
  const [, yyyy, mm, dd, hh, min] = match
  return hh && min ? `${dd}/${mm}/${yyyy} ${hh}:${min}` : `${dd}/${mm}/${yyyy}`
}

export function buildFieldOverridesPayload(fields = [], selections = {}) {
  const out = {}
  for (const field of fields) {
    const choice = selections[field.fieldname] || field.default_choice || 'primary'
    if (choice === 'primary' || choice === 'duplicate') {
      out[field.fieldname] = choice
    }
  }
  return out
}

export function totalImpactCount(impactCounts = {}) {
  return Object.values(impactCounts || {}).reduce((sum, val) => sum + (Number(val) || 0), 0)
}

export function canApproveRequest(req, canApprove) {
  return Boolean(canApprove && req?.status === 'Pending')
}

export function canRetryRequest(req, canApprove) {
  return Boolean(canApprove && (req?.status === 'Approved' || req?.status === 'Failed'))
}

export function canCancelRequest(req, currentUser, canApprove) {
  if (req?.status !== 'Pending') return false
  return Boolean(canApprove || (currentUser && req?.requested_by === currentUser))
}
