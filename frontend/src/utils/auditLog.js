export const AUDIT_LOG_DOCTYPES = Object.freeze([
  'DoubleT Lead',
  'DoubleT Deal',
  'DoubleT Contact',
  'DoubleT Company',
  'DoubleT Quotation',
  'DoubleT Order',
])

const translate = (t, msg) => (typeof t === 'function' ? t(msg) : msg)

/**
 * Format a Frappe datetime string or Date into "dd/mm/yyyy HH:mm".
 */
export function formatAuditTimestamp(value) {
  if (!value) return '—'
  if (value instanceof Date) {
    if (Number.isNaN(value.getTime())) return '—'
    const pad = (n) => String(n).padStart(2, '0')
    return `${pad(value.getDate())}/${pad(value.getMonth() + 1)}/${value.getFullYear()} ${pad(value.getHours())}:${pad(value.getMinutes())}`
  }
  const text = String(value).trim()
  if (!text) return '—'
  // Already formatted dd/mm/yyyy HH:mm
  if (/^\d{2}\/\d{2}\/\d{4}\s+\d{2}:\d{2}/.test(text)) {
    return text.slice(0, 16)
  }
  const isoMatch = text.match(/^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2}))?/)
  if (isoMatch) {
    const [, yyyy, mm, dd, hh = '00', min = '00'] = isoMatch
    return `${dd}/${mm}/${yyyy} ${hh}:${min}`
  }
  const parsed = new Date(text)
  if (Number.isNaN(parsed.getTime())) return text
  const pad = (n) => String(n).padStart(2, '0')
  return `${pad(parsed.getDate())}/${pad(parsed.getMonth() + 1)}/${parsed.getFullYear()} ${pad(parsed.getHours())}:${pad(parsed.getMinutes())}`
}

export function formatAuditValue(value, t) {
  if (value === null || value === undefined || value === '') {
    return {
      text: translate(t, '(Empty)'),
      isEmpty: true,
    }
  }
  return {
    text: String(value),
    isEmpty: false,
  }
}

export function getChangeTypeMeta(changeType, t) {
  if (changeType === 'row_added') {
    return {
      label: translate(t, 'Added row'),
      badgeClass: 'border-emerald-200 bg-emerald-50 text-emerald-700',
    }
  }
  if (changeType === 'row_removed') {
    return {
      label: translate(t, 'Removed row'),
      badgeClass: 'border-red-200 bg-red-50 text-red-700',
    }
  }
  if (changeType === 'row_changed') {
    return {
      label: translate(t, 'Updated row'),
      badgeClass: 'border-amber-200 bg-amber-50 text-amber-800',
    }
  }
  return {
    label: translate(t, 'Changed'),
    badgeClass: 'border-blue-200 bg-blue-50 text-blue-700',
  }
}

export function buildAuditLogQueryParams({
  doctype,
  docname,
  fieldname = '',
  actor = '',
  fromDate = '',
  toDate = '',
  limit = 50,
  offset = 0,
} = {}) {
  const params = {
    doctype: String(doctype || '').trim(),
    docname: String(docname || '').trim(),
    limit,
    offset,
  }
  if (String(fieldname || '').trim()) params.fieldname = String(fieldname).trim()
  if (String(actor || '').trim()) params.actor = String(actor).trim()
  if (String(fromDate || '').trim()) params.from_date = String(fromDate).trim()
  if (String(toDate || '').trim()) params.to_date = String(toDate).trim()
  return params
}

export function buildAuditLogExportUrl(filters = {}) {
  const query = new URLSearchParams()
  query.set('doctype', String(filters.doctype || '').trim())
  query.set('docname', String(filters.docname || '').trim())
  if (String(filters.fieldname || '').trim()) query.set('fieldname', String(filters.fieldname).trim())
  if (String(filters.actor || '').trim()) query.set('actor', String(filters.actor).trim())
  if (String(filters.fromDate || '').trim()) query.set('from_date', String(filters.fromDate).trim())
  if (String(filters.toDate || '').trim()) query.set('to_date', String(filters.toDate).trim())
  query.set('download', '1')
  return `/api/method/doublet_crm.api.audit_log.export_record_audit_log_xlsx?${query.toString()}`
}

export function buildAuditLogExportFilename(doctype, docname, date = new Date()) {
  const dtSlug = String(doctype || 'record')
    .toLowerCase()
    .replace(/[^a-z0-9._-]+/g, '-')
    .replace(/^-+|-+$/g, '') || 'record'
  const nameSlug = String(docname || 'audit')
    .replace(/[^A-Za-z0-9._-]+/g, '-')
    .replace(/^-+|-+$/g, '') || 'audit'
  const pad = (n) => String(n).padStart(2, '0')
  const datePart = `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
  return `audit-log-${dtSlug}-${nameSlug}-${datePart}.xlsx`
}
