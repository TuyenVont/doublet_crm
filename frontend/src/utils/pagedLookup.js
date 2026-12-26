export const LOOKUP_PAGE_SIZE = 25

const HASH_TOKEN_RE = /^(?:[a-z0-9]{10}|ID:\s*\S+)$/i

function cleanMetaItem(raw, value) {
  if (!raw) return ''
  const s = String(raw).replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim()
  if (!s || s === value) return ''
  if (HASH_TOKEN_RE.test(s)) return ''
  return s
}

function normalizeFiltersForDoctype(doctype, filters) {
  if (doctype === 'User') {
    // Frappe's user_query calls filters.get(...) and throws AttributeError (HTTP 500)
    // when given a list of filter tuples. Always pass a plain dict for User.
    if (!filters || Array.isArray(filters) || typeof filters === 'string') return {}
    return { ...filters }
  }
  return filters || []
}

export function lookupRequest(doctype, txt, filters = [], start = 0) {
  const safeFilters = normalizeFiltersForDoctype(doctype, filters)
  const request = {
    doctype,
    txt: String(txt || '').trim(),
    filters: safeFilters,
    start,
    page_length: LOOKUP_PAGE_SIZE,
    as_dict: 1,
  }
  const extra = {
    'DoubleT Campaign': ['campaign_name', 'campaign_code', 'status'],
    'DoubleT Deal': ['deal_type', 'amount', 'expected_close_date'],
    'DoubleT Quotation Template': ['description'],
  }[doctype]
  if (extra) request.filter_fields = JSON.stringify(extra)
  return request
}

export function lookupOption(doctype, rawRow) {
  // Handle both dict rows and tuple/array rows returned by search_widget for User etc.
  const row = Array.isArray(rawRow)
    ? { name: rawRow[0], label: rawRow[1], description: rawRow[2] || '' }
    : (rawRow || {})

  const value = row.name ?? row.value ?? ''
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
    User: row.full_name || row.label,
  })[doctype] || row.label || value

  const rawMetadata = doctype === 'DoubleT Deal'
    ? [row.company_name, row.amount != null ? String(row.amount) : '']
    : doctype === 'DoubleT Campaign'
      ? [row.campaign_code, row.status]
      : doctype === 'User'
        ? [row.email && row.email !== label ? row.email : '']
        : doctype === 'DoubleT Quotation Template'
          ? [row.description]
          : [row.phone || row.mobile_no, row.email, row.sku]

  // Strict GLB-01: max 2 non-hash metadata tokens joined with ' · '
  const cleanMeta = rawMetadata
    .map((m) => cleanMetaItem(m, value))
    .filter((m) => m && m !== label)
    .slice(0, 2)

  // If raw description came from tuple fallback (comma-separated), strip hash IDs
  const fallbackDesc = !cleanMeta.length && row.description
    ? String(row.description)
        .replace(/<[^>]*>/g, ' ')
        .split(/[,·]/)
        .map((s) => cleanMetaItem(s, value))
        .filter((s) => s && s !== label)
        .slice(0, 2)
    : []

  const description = (cleanMeta.length ? cleanMeta : fallbackDesc).join(' · ')
  return { value, label: label || value, description }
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
      const rawList = Array.isArray(result) ? result : []
      let page = rawList.map((row) => lookupOption(doctype, row)).filter((opt) => opt.value)
      if (doctype === 'User') {
        page = page.filter((opt) => opt.value !== 'Guest')
      }
      rows = append ? [...rows, ...page] : page
      hasMore = rawList.length === pageSize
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
