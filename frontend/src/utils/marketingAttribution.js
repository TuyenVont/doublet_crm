export const UTM_SOURCE_SUGGESTIONS = [
  'facebook',
  'google',
  'tiktok',
  'zalo',
  'woocommerce',
  'website',
  'email',
  'ai_chat',
  'referral',
  'direct',
  'offline',
  'event',
  'partner',
]

export const UTM_MEDIUM_SUGGESTIONS = [
  'cpc',
  'social',
  'organic',
  'ecommerce',
  'chat',
  'email',
  'referral',
  'direct',
  'offline',
  'banner',
  'affiliate',
]

export const UTM_MEDIUM_SUGGESTIONS_BY_SOURCE = {
  facebook: ['cpc', 'social', 'organic', 'chat', 'banner'],
  tiktok: ['cpc', 'social', 'organic', 'chat', 'banner'],
  google: ['cpc', 'organic', 'banner'],
  zalo: ['chat', 'social', 'organic'],
  website: ['organic', 'referral', 'banner', 'direct'],
  woocommerce: ['ecommerce', 'organic'],
  email: ['email'],
  ai_chat: ['chat'],
  referral: ['referral'],
  direct: ['direct'],
  offline: ['offline'],
  event: ['offline', 'referral'],
  partner: ['affiliate', 'referral'],
}

export function getMediumOptionsForSource(utmSource) {
  const src = normalizeUtmValue(utmSource)
  const suggested = src && UTM_MEDIUM_SUGGESTIONS_BY_SOURCE[src]
    ? [...UTM_MEDIUM_SUGGESTIONS_BY_SOURCE[src]]
    : []
  const suggestedSet = new Set(suggested)
  const other = UTM_MEDIUM_SUGGESTIONS.filter((m) => !suggestedSet.has(m))
  return { suggested, other }
}

export function pickDefaultMediumForSource(newSource, currentMedium, previousSource = '') {
  const src = normalizeUtmValue(newSource)
  const med = normalizeUtmValue(currentMedium)
  const prevSrc = normalizeUtmValue(previousSource)
  const suggested = src && UTM_MEDIUM_SUGGESTIONS_BY_SOURCE[src]
    ? UTM_MEDIUM_SUGGESTIONS_BY_SOURCE[src]
    : []
  if (!suggested.length) return med
  if (!med) return suggested[0]
  if (suggested.includes(med)) return med
  const prevSuggested = prevSrc && UTM_MEDIUM_SUGGESTIONS_BY_SOURCE[prevSrc]
    ? UTM_MEDIUM_SUGGESTIONS_BY_SOURCE[prevSrc]
    : []
  if (UTM_MEDIUM_SUGGESTIONS.includes(med) || prevSuggested.includes(med)) {
    return suggested[0]
  }
  return med
}

export const SOURCE_UTM_RULES = [
  { keywords: ['facebook ads', 'fb ads'], utm_source: 'facebook', utm_medium: 'cpc' },
  { keywords: ['facebook', 'fb'], utm_source: 'facebook', utm_medium: 'social' },
  { keywords: ['google ads', 'adwords'], utm_source: 'google', utm_medium: 'cpc' },
  { keywords: ['google'], utm_source: 'google', utm_medium: 'organic' },
  { keywords: ['tiktok ads'], utm_source: 'tiktok', utm_medium: 'cpc' },
  { keywords: ['tiktok'], utm_source: 'tiktok', utm_medium: 'social' },
  { keywords: ['zalo oa', 'zalo'], utm_source: 'zalo', utm_medium: 'chat' },
  { keywords: ['woocommerce', 'woo'], utm_source: 'woocommerce', utm_medium: 'ecommerce' },
  { keywords: ['email'], utm_source: 'email', utm_medium: 'email' },
  { keywords: ['ai chat', 'n8n', 'chatbot'], utm_source: 'ai_chat', utm_medium: 'chat' },
  { keywords: ['website', 'web'], utm_source: 'website', utm_medium: 'organic' },
  { keywords: ['referral', 'giới thiệu', 'gioi thieu'], utm_source: 'referral', utm_medium: 'referral' },
]

export function normalizeUtmValue(value) {
  return String(value ?? '').trim().toLowerCase()
}

export function inferUtmFromSource(source) {
  const text = String(source ?? '').trim().toLowerCase()
  if (!text) return { utm_source: '', utm_medium: '' }
  for (const rule of SOURCE_UTM_RULES) {
    if (rule.keywords.some((kw) => text.includes(kw))) {
      return { utm_source: rule.utm_source, utm_medium: rule.utm_medium }
    }
  }
  return { utm_source: 'direct', utm_medium: 'direct' }
}

export function validateRequiredUtm(record) {
  const src = normalizeUtmValue(record?.utm_source)
  const med = normalizeUtmValue(record?.utm_medium)
  if (!src || !med) {
    return 'UTM Source and UTM Medium are required.'
  }
  return ''
}

export function formatRoas(value) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return '—'
  return `${Number(value).toFixed(2)}x`
}

export function formatRoiPercent(value) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return '—'
  const num = Number(value)
  return `${num > 0 ? '+' : ''}${num.toFixed(1)}%`
}

export function journeyStageBadgeClass(stage) {
  if (stage === 'Acquisition') return 'border-blue-200 bg-blue-50 text-blue-700'
  if (stage === 'Retention') return 'border-emerald-200 bg-emerald-50 text-emerald-700'
  if (stage === 'Development') return 'border-violet-200 bg-violet-50 text-violet-700'
  return 'border-outline-gray-2 bg-surface-gray-1 text-ink-gray-6'
}

export function customerSegmentBadgeClass(segment) {
  if (segment === 'Wholesale') return 'border-amber-200 bg-amber-50 text-amber-800'
  return 'border-outline-gray-2 bg-surface-gray-1 text-ink-gray-7'
}

export function priceListSourceLabel(source) {
  switch (source) {
    case 'company':
      return 'Auto-resolved from Company'
    case 'contact':
      return 'Auto-resolved from Contact'
    case 'segment':
      return 'Auto-resolved from Segment'
    case 'default':
      return 'Auto-resolved from Default Settings'
    case 'manual':
      return 'Manual override'
    default:
      return ''
  }
}
