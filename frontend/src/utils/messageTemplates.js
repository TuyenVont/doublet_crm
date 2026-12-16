export const TEMPLATE_PLACEHOLDERS = [
  { key: 'customer_name', label: 'Customer Name' },
  { key: 'contact_name', label: 'Contact Name' },
  { key: 'company_name', label: 'Company Name' },
  { key: 'lead_name', label: 'Lead Name' },
  { key: 'customer_email', label: 'Customer Email' },
  { key: 'deal_name', label: 'Deal Name' },
  { key: 'quotation_name', label: 'Quotation ID' },
  { key: 'quotation_total', label: 'Quotation Total' },
  { key: 'quotation_valid_until', label: 'Quotation Valid Until' },
  { key: 'quotation_currency', label: 'Quotation Currency' },
  { key: 'agent_name', label: 'Agent Name' },
  { key: 'agent_email', label: 'Agent Email' },
]

export const EMAIL_TEMPLATE_CATEGORIES = [
  'Quotation',
  'Follow-up',
  'Introduction',
  'Aftercare',
  'General',
]

export const QUICK_REPLY_CHANNELS = [
  'All',
  'Zalo OA',
  'Email',
]

export const QUICK_REPLY_CATEGORIES = [
  'Greeting',
  'Pricing',
  'Support',
  'Follow-up',
  'Closing',
  'General',
]

const SLASH_QUERY_RE = /(?:^|\s)\/([a-z0-9_-]{0,40})$/i

export function extractSlashQuery(text, cursorPos) {
  if (typeof text !== 'string') return null
  const pos = typeof cursorPos === 'number' ? Math.max(0, Math.min(cursorPos, text.length)) : text.length
  const prefix = text.slice(0, pos)
  const match = prefix.match(SLASH_QUERY_RE)
  if (!match) return null
  const token = match[1] || ''
  const start = pos - token.length - 1
  return {
    query: token.toLowerCase(),
    start,
    end: pos,
  }
}

export function insertTextAtCursor(text, cursorPos, insertion, replaceRange = null) {
  const source = typeof text === 'string' ? text : ''
  const value = typeof insertion === 'string' ? insertion : ''
  if (replaceRange && typeof replaceRange.start === 'number' && typeof replaceRange.end === 'number') {
    const start = Math.max(0, Math.min(replaceRange.start, source.length))
    const end = Math.max(start, Math.min(replaceRange.end, source.length))
    const nextText = source.slice(0, start) + value + source.slice(end)
    return { text: nextText, cursor: start + value.length }
  }
  const pos = typeof cursorPos === 'number' ? Math.max(0, Math.min(cursorPos, source.length)) : source.length
  const before = source.slice(0, pos)
  const after = source.slice(pos)
  const needsSpaceBefore = before.length > 0 && !/\s$/.test(before) && value.length > 0 && !/^\s/.test(value)
  const pad = needsSpaceBefore ? ' ' : ''
  const nextText = before + pad + value + after
  return { text: nextText, cursor: pos + pad.length + value.length }
}

export function needsOverwriteConfirm(currentSubject, currentBody) {
  return Boolean((currentSubject && String(currentSubject).trim()) || (currentBody && String(currentBody).trim()))
}

export function filterQuickReplies(items, query) {
  const list = Array.isArray(items) ? items : []
  const term = String(query || '').trim().replace(/^\/+/, '').toLowerCase()
  if (!term) return list
  return list.filter((item) => {
    const title = String(item.title || '').toLowerCase()
    const shortcut = String(item.shortcut || '').toLowerCase()
    const content = String(item.content || '').toLowerCase()
    return title.includes(term) || shortcut.includes(term) || content.includes(term)
  })
}
