export const WOO_TABS = ['overview', 'catalog', 'logs', 'settings']
export function wooTab(value) { return WOO_TABS.includes(value) ? value : 'overview' }
export function catalogPriceError(row, currency = row?.woo_currency || 'USD') {
  if (!row.selected || row.action !== 'create' || row.source_type === 'variable') return ''
  const value = String(row.initial_price ?? '').trim()
  const isZeroDec = ['VND', 'JPY', 'KRW'].includes(String(currency || '').toUpperCase())
  const re = isZeroDec ? /^(?:0|[1-9]\d*)$/ : /^(?:0|[1-9]\d*)(?:\.\d{1,2})?$/
  return re.test(value) && Number.isFinite(Number(value))
    ? '' : (isZeroDec
      ? 'Enter an explicit non-negative whole-number price.'
      : 'Enter an explicit non-negative price with at most two decimals.')
}
export function catalogSummary(results) {
  const counts = { create: 0, match: 0, update: 0, warnings: 0 }
  for (const row of results || []) {
    if (Object.hasOwn(counts, row.action)) counts[row.action]++
    if (row.warning) counts.warnings++
  }
  return counts
}
export function priceStatusMeta(status) {
  if (status === 'in_sync') return { label: 'In sync', theme: 'green', differs: false }
  if (status === 'crm_differs') return { label: 'Price mismatch', theme: 'orange', differs: true }
  if (status === 'woo_missing') return { label: 'Missing Woo price', theme: 'gray', differs: false }
  return { label: '—', theme: 'gray', differs: false }
}
export function catalogPriceSummary(pullResults = [], pushResults = []) {
  return {
    pricesPulled: (pullResults || []).filter((row) => Boolean(row.price_updated)).length,
    pricesPushed: (pushResults || []).filter((row) => Boolean(row.ok)).length,
    pushFailed: (pushResults || []).filter((row) => !row.ok).length,
  }
}
export function wizardCanContinue(step, { storeUrl, restConsumerKey, restConsumerSecret, credentialsConfigured, name, deliveryBaseUrl, executionUser, defaultOwner }) {
  if (step === 1) return Boolean(storeUrl.trim() && ((restConsumerKey && restConsumerSecret) || (!restConsumerKey && !restConsumerSecret) || credentialsConfigured))
  if (step === 2) return Boolean(name && deliveryBaseUrl)
  return Boolean(name && executionUser && defaultOwner)
}
