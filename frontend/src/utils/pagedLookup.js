export const LOOKUP_PAGE_SIZE = 25

export function lookupRequest(doctype, txt, filters = [], start = 0) {
  const request = { doctype, txt: String(txt || '').trim(), filters, start, page_length: LOOKUP_PAGE_SIZE, as_dict: 1 }
  const extra = {
    'DoubleT Deal': ['deal_type', 'amount', 'expected_close_date'],
    'DoubleT Quotation Template': ['description'],
  }[doctype]
  if (extra) request.filter_fields = JSON.stringify(extra)
  return request
}

export function lookupOption(doctype, row) {
  const value = row.name
  const label = ({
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
    : [row.email, row.phone, row.sku, doctype === 'DoubleT Quotation Template' ? row.description : '']
  const description = metadata.filter(Boolean).join(' · ')
  return { value, label, description }
}
