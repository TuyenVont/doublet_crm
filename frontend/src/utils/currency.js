const ZERO_DECIMAL_CURRENCIES = new Set([
  'VND', 'JPY', 'KRW', 'IDR', 'CLP', 'ISK', 'PYG', 'UGX', 'VUV', 'XAF', 'XOF', 'XPF',
])

function bootCurrency() {
  if (typeof globalThis !== 'undefined' && globalThis.window?.currency) {
    return globalThis.window.currency
  }
  return {}
}

export function getBaseCurrency() {
  return String(bootCurrency().base_currency || 'VND').toUpperCase()
}

export function getSupportedCurrencies() {
  const list = bootCurrency().supported_currencies
  if (Array.isArray(list) && list.length) {
    return list.map((c) => String(c).toUpperCase())
  }
  return ['VND', 'USD']
}

export function getCurrencyPrecision(currency = getBaseCurrency()) {
  const code = String(currency || getBaseCurrency()).toUpperCase()
  const precisions = bootCurrency().precisions
  if (precisions && typeof precisions[code] === 'number') {
    return precisions[code]
  }
  return ZERO_DECIMAL_CURRENCIES.has(code) ? 0 : 2
}

export function getCurrencyStep(currency = getBaseCurrency()) {
  return getCurrencyPrecision(currency) === 0 ? '1' : '0.01'
}

export function roundMoney(value, currency = getBaseCurrency()) {
  const num = Number(value) || 0
  const precision = getCurrencyPrecision(currency)
  const factor = 10 ** precision
  return Math.round((num + Number.EPSILON) * factor) / factor
}

export function formatMoney(value, currency = getBaseCurrency()) {
  const code = String(currency || getBaseCurrency()).toUpperCase()
  const precision = getCurrencyPrecision(code)
  const num = value === null || value === undefined || value === '' ? 0 : Number(value)
  if (Number.isNaN(num)) return String(value)
  const locale = code === 'VND' ? 'vi-VN' : 'en-US'
  try {
    return new Intl.NumberFormat(locale, {
      style: 'currency',
      currency: code,
      minimumFractionDigits: precision,
      maximumFractionDigits: precision,
    }).format(precision === 0 ? Math.round(num) : num)
  } catch {
    return `${code} ${precision === 0 ? Math.round(num).toLocaleString() : num.toFixed(precision)}`
  }
}

export function getBootExchangeRate(fromCurrency, toCurrency = getBaseCurrency()) {
  const from = String(fromCurrency || getBaseCurrency()).toUpperCase()
  const to = String(toCurrency || getBaseCurrency()).toUpperCase()
  if (from === to) return 1
  const rates = bootCurrency().exchange_rates || []
  const direct = rates.find((r) => String(r.from_currency).toUpperCase() === from && String(r.to_currency).toUpperCase() === to)
  if (direct && Number(direct.exchange_rate) > 0) return Number(direct.exchange_rate)
  const inverse = rates.find((r) => String(r.from_currency).toUpperCase() === to && String(r.to_currency).toUpperCase() === from)
  if (inverse && Number(inverse.exchange_rate) > 0) return 1 / Number(inverse.exchange_rate)
  return null
}

export function convertPreview(amount, fromCurrency, toCurrency = getBaseCurrency(), rate = null) {
  const num = Number(amount) || 0
  const from = String(fromCurrency || getBaseCurrency()).toUpperCase()
  const to = String(toCurrency || getBaseCurrency()).toUpperCase()
  if (from === to) return roundMoney(num, to)
  const effRate = rate && Number(rate) > 0 ? Number(rate) : getBootExchangeRate(from, to)
  if (!effRate) return null
  return roundMoney(num * effRate, to)
}
