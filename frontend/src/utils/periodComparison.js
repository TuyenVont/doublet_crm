import { formatDisplayDate, formatDisplayDateTime } from './reportFilters.js'

export const COMPARISON_MODES = Object.freeze([
  { value: 'mom', label: 'MoM (Month vs Previous Month)', preset: 'this-month' },
  { value: 'qoq', label: 'QoQ (Quarter vs Previous Quarter)', preset: 'this-quarter' },
  { value: 'previous_period', label: 'Previous Period (Equal Length)', preset: '30-days' },
])

export function formatPctBadge(row) {
  if (!row || row.trend_label === 'unavailable') {
    return { text: 'Unavailable', tone: 'neutral' }
  }
  if (row.pct_change == null) {
    if (row.trend_label === 'new') {
      return { text: 'New', tone: 'new' }
    }
    return { text: 'N/A', tone: 'neutral' }
  }
  const num = Number(row.pct_change)
  if (!Number.isFinite(num)) {
    return { text: 'N/A', tone: 'neutral' }
  }
  if (num > 0) {
    return { text: `+${num}%`, tone: 'up' }
  }
  if (num < 0) {
    return { text: `${num}%`, tone: 'down' }
  }
  return { text: '0%', tone: 'neutral' }
}

export function pctBadgeClass(tone) {
  if (tone === 'up') return 'border-green-200 bg-green-50 text-green-700'
  if (tone === 'down') return 'border-red-200 bg-red-50 text-red-700'
  if (tone === 'new') return 'border-emerald-200 bg-emerald-50 text-emerald-700'
  return 'border-outline-gray-2 bg-surface-gray-1 text-ink-gray-6'
}

export function formatPeriodRange(period) {
  if (!period?.start_date || !period?.end_date) return '—'
  const start = formatDisplayDate(period.start_date) || period.start_date
  const end = formatDisplayDate(period.end_date) || period.end_date
  return `${start} – ${end}`
}

export function formatLastSentAt(value) {
  return formatDisplayDateTime(value) || '—'
}

const SIMPLE_EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/

export function parseRecipientEmails(raw) {
  const tokens = String(raw || '')
    .split(/[,;\r\n]+/)
    .map((part) => part.trim())
    .filter(Boolean)
  const invalid = []
  const valid = []
  const seen = new Set()
  for (const token of tokens) {
    if (!SIMPLE_EMAIL_RE.test(token)) {
      invalid.push(token)
      continue
    }
    const lower = token.toLowerCase()
    if (!seen.has(lower)) {
      seen.add(lower)
      valid.push(token)
    }
  }
  return { valid, invalid }
}

export function downloadBase64File(base64Content, mimeType, filename) {
  const binary = atob(String(base64Content || ''))
  const bytes = new Uint8Array(binary.length)
  for (let i = 0; i < binary.length; i++) {
    bytes[i] = binary.charCodeAt(i)
  }
  const url = URL.createObjectURL(new Blob([bytes], { type: mimeType }))
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  URL.revokeObjectURL(url)
}
