export function buildDealListFilters(options = {}) {
  const filters = {}
  if (options.pipeline) filters.pipeline = options.pipeline
  if (options.stage) filters.stage = options.stage
  if (options.dealOwner) filters.deal_owner = options.dealOwner
  if (options.campaign) filters.campaign = options.campaign
  if (options.utmSource) filters.utm_source = ['like', `%${String(options.utmSource).trim()}%`]
  if (options.utmCampaign) filters.utm_campaign = ['like', `%${String(options.utmCampaign).trim()}%`]
  if (options.renewal === 'recurring') filters.is_recurring = 1
  else if (options.renewal === 'renewed') filters.renewal_cycle_no = ['>', 0]
  if (options.creationStart && options.creationEnd) {
    filters.creation = [
      'between',
      [`${options.creationStart} 00:00:00`, `${options.creationEnd} 23:59:59.999999`],
    ]
  }
  return filters
}
