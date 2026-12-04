export const WOO_TABS = ['overview', 'catalog', 'logs', 'settings']
export function wooTab(value) { return WOO_TABS.includes(value) ? value : 'overview' }
export function catalogPriceError(row) {
  if (!row.selected || row.action !== 'create' || row.source_type === 'variable') return ''
  const value = String(row.initial_price ?? '').trim()
  return /^(?:0|[1-9]\d*)(?:\.\d{1,2})?$/.test(value) && Number.isFinite(Number(value))
    ? '' : 'Enter an explicit non-negative USD price with at most two decimals.'
}
export function catalogSummary(results) {
  const counts = { create: 0, match: 0, update: 0, warnings: 0 }
  for (const row of results || []) {
    if (Object.hasOwn(counts, row.action)) counts[row.action]++
    if (row.warning) counts.warnings++
  }
  return counts
}
export function wizardCanContinue(step, { storeUrl, restConsumerKey, restConsumerSecret, credentialsConfigured, name, deliveryBaseUrl, executionUser, defaultOwner }) {
  if (step === 1) return Boolean(storeUrl.trim() && ((restConsumerKey && restConsumerSecret) || (!restConsumerKey && !restConsumerSecret) || credentialsConfigured))
  if (step === 2) return Boolean(name && deliveryBaseUrl)
  return Boolean(name && executionUser && defaultOwner)
}
