export const CAMPAIGN_STATUSES = ['Draft', 'Active', 'Paused', 'Completed']

export const UTM_FIELDS = [
  'utm_source',
  'utm_medium',
  'utm_campaign',
  'utm_content',
  'utm_term',
]

export function slugifyCampaignCode(value) {
  const raw = String(value || '').trim()
  if (!raw) return ''
  return raw
    .replace(/[đĐ]/g, 'd')
    .normalize('NFKD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9_-]+/g, '-')
    .replace(/-{2,}/g, '-')
    .replace(/^[-_]+|[-_]+$/g, '')
    .slice(0, 100)
}

export function validateCampaignForm(form = {}) {
  const name = String(form.campaign_name || '').trim()
  if (!name) {
    return 'Campaign Name is required.'
  }

  const code = slugifyCampaignCode(form.campaign_code || name)
  if (!code) {
    return 'Campaign Code must contain at least one letter or digit.'
  }

  const status = String(form.status || 'Draft').trim()
  if (!CAMPAIGN_STATUSES.includes(status)) {
    return 'Select a valid Campaign Status.'
  }

  const budget = form.budget === '' || form.budget === null || form.budget === undefined ? 0 : Number(form.budget)
  if (!Number.isFinite(budget) || budget < 0) {
    return 'Budget cannot be negative.'
  }

  if (form.start_date && form.end_date && String(form.end_date) < String(form.start_date)) {
    return 'End Date cannot be earlier than Start Date.'
  }

  return ''
}

export function getCampaignStatusTheme(status) {
  switch (status) {
    case 'Active':
      return 'green'
    case 'Paused':
      return 'orange'
    case 'Completed':
      return 'blue'
    default:
      return 'gray'
  }
}

export function buildCampaignDrilldownRoute(target, campaignName) {
  const name = String(campaignName || '').trim()
  const routeName = target === 'deals' ? 'Deals' : 'Leads'
  if (!name) return { name: routeName }
  return {
    name: routeName,
    query: { campaign: name },
  }
}

export function matchesUtmQuery(record = {}, query = '') {
  const term = String(query || '').trim().toLowerCase()
  if (!term) return true
  return UTM_FIELDS.some((field) =>
    String(record[field] || '')
      .toLowerCase()
      .includes(term)
  )
}
