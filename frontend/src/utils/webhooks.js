export const PRIORITY_WEBHOOK_DOCTYPES = [
  'DoubleT Lead',
  'DoubleT Deal',
  'DoubleT Order',
  'DoubleT Contact',
  'DoubleT Quotation',
]

export const WEBHOOK_DOCEVENTS = [
  'after_insert',
  'on_update',
  'on_submit',
  'on_cancel',
  'on_trash',
  'on_update_after_submit',
  'on_change',
]

export const WEBHOOK_METHODS = ['POST', 'PUT', 'DELETE']

export const WEBHOOK_REQUEST_STRUCTURES = ['', 'Form URL-Encoded', 'JSON']

export function buildDeskWebhookUrl(name) {
  const safe = String(name || '').trim()
  if (!safe) return '/app/webhook'
  return `/app/webhook/${encodeURIComponent(safe)}`
}

export function buildDeskWebhookLogUrl(name) {
  const safe = String(name || '').trim()
  if (!safe) return '/app/webhook-request-log'
  return `/app/webhook-request-log/${encodeURIComponent(safe)}`
}

export function formatWebhookFilterLabel(webhook) {
  if (!webhook) return ''
  const name = String(webhook.name || '').trim()
  const dt = String(webhook.webhook_doctype || '').trim()
  const ev = String(webhook.webhook_docevent || '').trim()
  if (dt && ev) {
    const shortName = name.length > 24 ? `${name.slice(0, 21)}…` : name
    return `${dt} · ${ev}${shortName ? ` (${shortName})` : ''}`
  }
  return name
}

export function prettyPrintJsonOrText(value) {
  if (value === null || value === undefined || value === '') return ''
  if (typeof value === 'object') {
    try {
      return JSON.stringify(value, null, 2)
    } catch {
      return String(value)
    }
  }
  const raw = String(value)
  const trimmed = raw.trim()
  if (!trimmed) return ''
  if ((trimmed.startsWith('{') && trimmed.endsWith('}')) || (trimmed.startsWith('[') && trimmed.endsWith(']'))) {
    try {
      return JSON.stringify(JSON.parse(trimmed), null, 2)
    } catch {
      return raw
    }
  }
  return raw
}

export const WEBHOOK_LOG_STATUS_OPTIONS = [
  { value: '', label: 'All' },
  { value: 'ok', label: 'OK' },
  { value: 'error', label: 'Error' },
]

export const WEBHOOK_LOG_DATE_RANGE_OPTIONS = [
  { value: '', label: 'All time' },
  { value: 'today', label: 'Today' },
  { value: '7d', label: 'Last 7 days' },
  { value: '30d', label: 'Last 30 days' },
]

export function formatWebhookTimestamp(value) {
  if (!value) return '—'
  const raw = String(value).trim()
  if (!raw) return '—'
  const date = new Date(raw.replace(' ', 'T'))
  if (Number.isNaN(date.getTime())) return raw
  const pad = (n) => String(n).padStart(2, '0')
  return `${pad(date.getDate())}/${pad(date.getMonth() + 1)}/${date.getFullYear()} ${pad(date.getHours())}:${pad(date.getMinutes())}`
}

export function validateWebhookForm(form) {
  if (!String(form?.webhook_doctype || '').trim()) {
    return 'DocType is required.'
  }
  if (!String(form?.webhook_docevent || '').trim()) {
    return 'Document event is required.'
  }
  const url = String(form?.request_url || '').trim()
  if (!url) {
    return 'Request URL is required.'
  }
  try {
    const parsed = new URL(url)
    if (!['http:', 'https:'].includes(parsed.protocol) || parsed.username || parsed.password) {
      return 'Enter a valid HTTP or HTTPS Request URL without inline credentials.'
    }
  } catch {
    return 'Enter a valid HTTP or HTTPS Request URL without inline credentials.'
  }
  const method = String(form?.request_method || 'POST').trim().toUpperCase()
  if (!WEBHOOK_METHODS.includes(method)) {
    return 'Invalid HTTP method.'
  }
  const structure = String(form?.request_structure || '').trim()
  const jsonTemplate = String(form?.webhook_json || '').trim()
  if (structure === 'JSON' && !jsonTemplate) {
    return 'JSON template is required when Request Structure is JSON.'
  }
  const headers = Array.isArray(form?.webhook_headers) ? form.webhook_headers : []
  for (const row of headers) {
    const key = String(row?.key || '').trim()
    const value = String(row?.value || '').trim()
    if (!key && value) {
      return 'Header key is required when value is provided.'
    }
  }
  return ''
}

export function buildWebhookPayload(form, isEdit = false) {
  const structure = String(form?.request_structure || '').trim()
  const webhookJson = String(form?.webhook_json || '')
  const resolvedStructure = !structure && webhookJson.trim() ? 'JSON' : structure
  const webhookHeaders = (Array.isArray(form?.webhook_headers) ? form.webhook_headers : [])
    .map((row) => ({
      key: String(row?.key || '').trim(),
      value: String(row?.value || ''),
    }))
    .filter((row) => row.key || row.value.trim())

  const payload = {
    webhook_doctype: String(form?.webhook_doctype || '').trim(),
    webhook_docevent: String(form?.webhook_docevent || '').trim(),
    request_url: String(form?.request_url || '').trim(),
    request_method: String(form?.request_method || 'POST').trim().toUpperCase(),
    request_structure: resolvedStructure,
    webhook_json: resolvedStructure === 'JSON' ? webhookJson : '',
    condition: String(form?.condition || '').trim(),
    webhook_headers: webhookHeaders,
    enabled: form?.enabled ? 1 : 0,
    enable_security: form?.enable_security ? 1 : 0,
  }

  if (isEdit && form?.name) {
    payload.name = String(form.name).trim()
  }

  const secret = String(form?.webhook_secret || '').trim()
  if (secret) {
    payload.webhook_secret = secret
  }

  return payload
}
