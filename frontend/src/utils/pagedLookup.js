export const LOOKUP_PAGE_SIZE = 25

export function lookupRequest(doctype, txt, filters = [], start = 0) {
  const request = { doctype, txt: String(txt || '').trim(), filters, start, page_length: LOOKUP_PAGE_SIZE, as_dict: 1 }
  const extra = {
    'DoubleT Campaign': ['campaign_name', 'campaign_code', 'status'],
    'DoubleT Deal': ['deal_type', 'amount', 'expected_close_date'],
    'DoubleT Quotation Template': ['description'],
  }[doctype]
  if (extra) request.filter_fields = JSON.stringify(extra)
  return request
}

export function lookupOption(doctype, row) {
  const value = row.name
  const label = ({
    'DoubleT Campaign': row.campaign_name,
    'DoubleT Contact': [row.first_name, row.last_name].filter(Boolean).join(' '),
    'DoubleT Company': row.company_name,
    'DoubleT Deal': row.deal_title,
    'DoubleT Product': row.product_name,
    'DoubleT Product Category': row.category_name,
    'DoubleT Lead': row.lead_name || [row.first_name, row.last_name].filter(Boolean).join(' '),
    'DoubleT Price List': row.price_list_name,
    'DoubleT Quotation Template': row.template_name,
    User: row.full_name,
  })[doctype] || row.label || value
  const metadata = doctype === 'DoubleT Deal'
    ? [row.deal_type, row.amount != null ? String(row.amount) : '', row.expected_close_date]
    : doctype === 'DoubleT Campaign'
      ? [row.campaign_code, row.status]
      : [row.email, row.phone, row.sku, doctype === 'DoubleT Quotation Template' ? row.description : '']
  const description = metadata.filter(Boolean).join(' · ')
  return { value, label, description }
}

export function createPagedLookupController({ fetchPage, pageSize = LOOKUP_PAGE_SIZE, onChange } = {}) {
  let version = 0
  let rows = []
  let hasMore = false
  let loading = false
  let error = ''

  function snapshot() {
    return { rows: [...rows], hasMore, loading, error, version }
  }

  function notify() {
    if (onChange) onChange(snapshot())
  }

  function reset() {
    version += 1
    rows = []
    hasMore = false
    loading = false
    error = ''
    notify()
  }

  async function load({ doctype, txt = '', filters = [], append = false } = {}) {
    if (!doctype || (append && loading)) return snapshot()
    const requestVersion = ++version
    const start = append ? rows.length : 0
    if (!append) rows = []
    loading = true
    error = ''
    notify()
    try {
      const result = await fetchPage(lookupRequest(doctype, txt, filters, start))
      if (requestVersion !== version) return snapshot()
      const page = (result || []).map(row => lookupOption(doctype, row))
      rows = append ? [...rows, ...page] : page
      hasMore = page.length === pageSize
    } catch (err) {
      if (requestVersion === version) {
        error = err?.messages?.[0] || err?.message || 'Unable to load options.'
      }
    } finally {
      if (requestVersion === version) {
        loading = false
        notify()
      }
    }
    return snapshot()
  }

  return { reset, load, snapshot }
}
