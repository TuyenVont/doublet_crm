export const SUPPORTED_HISTORY_DOCTYPES = [
  'DoubleT Contact',
  'DoubleT Company',
  'DoubleT Deal',
]

export const EMAIL_INBOX_DOCTYPES = [
  'DoubleT Lead',
  'DoubleT Contact',
  'DoubleT Deal',
  'DoubleT Quotation',
]

const EMAIL_INBOX_DOCTYPE_SET = new Set(EMAIL_INBOX_DOCTYPES)

export const TIMELINE_CHANNELS = [
  { key: 'All', label: 'All' },
  { key: 'sales', label: 'Sales' },
  { key: 'email', label: 'Email' },
  { key: 'zalo', label: 'Zalo OA' },
  { key: 'call', label: 'Calls' },
  { key: 'task', label: 'Tasks' },
  { key: 'note', label: 'Notes' },
  { key: 'appointment', label: 'Appointments' },
]

export const CHANNEL_META = {
  sales: { label: 'Sales', icon: 'trending-up', pillClass: 'bg-indigo-50 text-indigo-700 border-indigo-200' },
  email: { label: 'Email', icon: 'mail', pillClass: 'bg-blue-50 text-blue-700 border-blue-200' },
  zalo: { label: 'Zalo OA', icon: 'message-circle', pillClass: 'bg-emerald-50 text-emerald-700 border-emerald-200' },
  call: { label: 'Call', icon: 'phone', pillClass: 'bg-violet-50 text-violet-700 border-violet-200' },
  task: { label: 'Task', icon: 'check-square', pillClass: 'bg-amber-50 text-amber-800 border-amber-200' },
  note: { label: 'Note', icon: 'file-text', pillClass: 'bg-surface-gray-2 text-ink-gray-7 border-outline-gray-2' },
  appointment: { label: 'Appointment', icon: 'calendar', pillClass: 'bg-cyan-50 text-cyan-700 border-cyan-200' },
}

export function getChannelMeta(channel) {
  return CHANNEL_META[channel] || CHANNEL_META.note
}

export function resolveCrmRecordRoute(doctype, docname, tab = '') {
  if (!doctype || !docname) return null
  const query = tab ? { tab } : undefined
  if (doctype === 'DoubleT Lead') {
    return query ? { name: 'LeadDetail', params: { leadId: docname }, query } : { name: 'LeadDetail', params: { leadId: docname } }
  }
  if (doctype === 'DoubleT Deal') {
    return query ? { name: 'DealDetail', params: { dealId: docname }, query } : { name: 'DealDetail', params: { dealId: docname } }
  }
  if (doctype === 'DoubleT Contact') {
    return query ? { name: 'ContactDetail', params: { contactId: docname }, query } : { name: 'ContactDetail', params: { contactId: docname } }
  }
  if (doctype === 'DoubleT Company') {
    return query ? { name: 'CompanyDetail', params: { companyId: docname }, query } : { name: 'CompanyDetail', params: { companyId: docname } }
  }
  if (doctype === 'DoubleT Quotation') return { name: 'QuotationDetail', params: { quotationId: docname } }
  if (doctype === 'DoubleT Order') return { name: 'OrderDetail', params: { orderId: docname } }
  if (doctype === 'DoubleT Call Log') return { name: 'CallDetail', params: { callId: docname }, query: { from: 'customer' } }
  if (doctype === 'DoubleT Appointment') return { name: 'AppointmentDetail', params: { appointmentId: docname } }
  return null
}

export function resolveTimelineItemRoute(item, viewerDoctype = '') {
  if (!item) return null
  const { channel, source_doctype: dt, source_name: dn, scope_doctype: scopeDt, scope_name: scopeDn, meta = {} } = item

  if (channel === 'email' && meta.thread) {
    return { name: 'Inbox', query: { channel: 'email', thread: meta.thread } }
  }
  if (channel === 'zalo' && (meta.conversation || dn)) {
    return { name: 'Inbox', query: { conversation: meta.conversation || dn } }
  }

  const directRoute = resolveCrmRecordRoute(dt, dn)
  if (directRoute) return directRoute

  // Tasks & Notes have no :id detail route in router.js; when viewing from Contact/Company
  // (or unspecified viewer context), fall back to opening the linked scope record on its Tasks/Notes tab.
  const isTask = dt === 'DoubleT Task' || channel === 'task'
  const isNote = dt === 'DoubleT Note' || channel === 'note'
  if ((isTask || isNote) && scopeDt && scopeDn) {
    const fromCustomerView =
      !viewerDoctype || viewerDoctype === 'DoubleT Contact' || viewerDoctype === 'DoubleT Company'
    if (fromCustomerView) {
      return resolveCrmRecordRoute(scopeDt, scopeDn, isTask ? 'Tasks' : 'Notes')
    }
  }

  return null
}

export function buildEmailScopesFromHistory(doctype, docname, summary) {
  const raw = []
  if (doctype === 'DoubleT Deal') {
    // Strictly isolated to this Deal and its own Quotations (never Lead/Contact/Company/other Deals)
    if (docname) raw.push({ doctype: 'DoubleT Deal', name: docname })
    for (const q of summary?.quotations || []) {
      if (q?.name) raw.push({ doctype: 'DoubleT Quotation', name: q.name })
    }
  } else {
    if (docname && EMAIL_INBOX_DOCTYPE_SET.has(doctype)) {
      raw.push({ doctype, name: docname })
    }
    if (doctype === 'DoubleT Company') {
      for (const c of summary?.contacts || []) {
        if (c?.name) raw.push({ doctype: 'DoubleT Contact', name: c.name })
      }
    }
    for (const lead of summary?.source_leads || []) {
      if (lead?.name) raw.push({ doctype: 'DoubleT Lead', name: lead.name })
    }
    for (const deal of summary?.deals || []) {
      if (deal?.name) raw.push({ doctype: 'DoubleT Deal', name: deal.name })
    }
    for (const q of summary?.quotations || []) {
      if (q?.name) raw.push({ doctype: 'DoubleT Quotation', name: q.name })
    }
  }

  const seen = new Set()
  const scopes = []
  for (const s of raw) {
    if (!EMAIL_INBOX_DOCTYPE_SET.has(s.doctype) || !s.name) continue
    const key = `${s.doctype}:${s.name}`
    if (seen.has(key)) continue
    seen.add(key)
    scopes.push(s)
  }
  return scopes
}

export function formatCountDisplay(count) {
  if (count === null || count === undefined) return '—'
  return String(count)
}

export function formatChannelPillCount(key, counts = {}, restrictedChannels = [], loaded = true) {
  if (!loaded) return null
  const restricted = new Set(restrictedChannels || [])
  if (key !== 'All' && restricted.has(key)) return '—'
  if (key === 'All') {
    const total = Object.values(counts || {}).reduce((sum, v) => sum + (Number(v) || 0), 0)
    return String(total)
  }
  return String(counts?.[key] ?? 0)
}

export function dedupeEmailThreads(threads) {
  const seen = new Set()
  const out = []
  for (const item of threads || []) {
    if (!item?.name || seen.has(item.name)) continue
    seen.add(item.name)
    out.push(item)
  }
  return out
}

export function formatCurrencyValue(value, currency = 'USD') {
  if (value === null || value === undefined || value === '') return '—'
  const num = Number(value)
  if (!Number.isFinite(num)) return '—'
  try {
    return new Intl.NumberFormat(undefined, {
      style: 'currency',
      currency: currency || 'USD',
      maximumFractionDigits: 2,
    }).format(num)
  } catch {
    return num.toLocaleString()
  }
}
