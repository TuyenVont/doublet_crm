export const DEAL_CONTACT_ROLES = [
  'Decision Maker',
  'Operator',
  'Quotation Contact',
  'Technical Evaluator',
  'Billing / Finance',
  'Other',
]

export const ROLE_BADGE_CLASSES = {
  'Decision Maker': 'border-purple-200 bg-purple-50 text-purple-700',
  Operator: 'border-blue-200 bg-blue-50 text-blue-700',
  'Quotation Contact': 'border-emerald-200 bg-emerald-50 text-emerald-700',
  'Technical Evaluator': 'border-amber-200 bg-amber-50 text-amber-800',
  'Billing / Finance': 'border-slate-200 bg-slate-100 text-slate-700',
  Other: 'border-gray-200 bg-gray-100 text-gray-700',
}

export function normalizeDealContactRows(rows = []) {
  if (!Array.isArray(rows)) return []
  return rows.map((row) => ({
    name: row?.name || '',
    contact: String(row?.contact || '').trim(),
    contact_name: String(row?.contact_name || '').trim(),
    email: String(row?.email || '').trim(),
    phone: String(row?.phone || '').trim(),
    job_title: String(row?.job_title || '').trim(),
    role: String(row?.role || '').trim(),
    is_primary: row?.is_primary ? 1 : 0,
    notes: String(row?.notes || '').trim(),
    restricted: Boolean(row?.restricted),
  }))
}

export function setSinglePrimary(rows = [], targetIndex) {
  return rows.map((row, idx) => ({
    ...row,
    is_primary: idx === targetIndex ? (row.is_primary ? 0 : 1) : 0,
  }))
}

export function validateDealContactRows(rows = [], options = {}) {
  const translate = options.t || ((msg) => msg)
  const allowedRoles = new Set(options.roles || DEAL_CONTACT_ROLES)
  if (!Array.isArray(rows)) {
    return { valid: false, error: translate('Contacts payload must be a list.') }
  }

  const seenPairs = new Set()
  let primaryCount = 0

  for (const row of rows) {
    const contact = String(row?.contact || '').trim()
    if (!contact) {
      return { valid: false, error: translate('Contact is required for each Deal Contact row.') }
    }
    const role = String(row?.role || '').trim()
    if (!allowedRoles.has(role)) {
      return { valid: false, error: translate('Select a valid Contact Role.') }
    }
    const pairKey = `${contact}::${role}`
    if (seenPairs.has(pairKey)) {
      return {
        valid: false,
        error: translate('Duplicate Contact and Role combination is not allowed.'),
      }
    }
    seenPairs.add(pairKey)
    if (row?.is_primary) {
      primaryCount += 1
    }
  }

  if (primaryCount > 1) {
    return {
      valid: false,
      error: translate('Only one Contact can be marked as Primary in a Deal.'),
    }
  }

  return { valid: true, error: null }
}

export function formatDealContactPayload(rows = []) {
  return normalizeDealContactRows(rows).map((row) => ({
    contact: row.contact,
    role: row.role,
    is_primary: row.is_primary ? 1 : 0,
    notes: row.notes,
  }))
}
