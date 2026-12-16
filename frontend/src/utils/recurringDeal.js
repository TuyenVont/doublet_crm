export const RENEWAL_INTERVAL_OPTIONS = [
  { value: 'Monthly', label: 'Monthly' },
  { value: 'Quarterly', label: 'Quarterly' },
  { value: 'Semi-Annual', label: 'Semi-Annual' },
  { value: 'Annual', label: 'Annual' },
  { value: 'Custom Days', label: 'Custom Days' },
]

export const RENEWAL_STATUS_CLASSES = {
  Active: 'border-emerald-200 bg-emerald-50 text-emerald-700',
  Paused: 'border-amber-200 bg-amber-50 text-amber-700',
  Completed: 'border-blue-200 bg-blue-50 text-blue-700',
  Inactive: 'border-outline-gray-2 bg-surface-gray-2 text-ink-gray-6',
}

export function getRenewalStatusClass(status) {
  return RENEWAL_STATUS_CLASSES[status] || RENEWAL_STATUS_CLASSES.Inactive
}

export function formatIntervalLabel(interval, customDays = 0, tr = (m) => m) {
  if (!interval) return ''
  if (interval === 'Custom Days') {
    const days = Number(customDays) || 0
    return days > 0 ? `${tr('Every')} ${days} ${tr('days')}` : tr('Custom Days')
  }
  return tr(interval)
}

export function validateRenewalForm(form, tr = (m) => m) {
  if (!form?.is_recurring) return ''
  const validIntervals = new Set(RENEWAL_INTERVAL_OPTIONS.map((opt) => opt.value))
  if (!validIntervals.has(form.renewal_interval)) {
    return tr('Renewal Interval is required when recurring is enabled.')
  }
  if (form.renewal_interval === 'Custom Days') {
    const days = Number(form.renewal_interval_days)
    if (!Number.isInteger(days) || days < 1 || days > 3650) {
      return tr('Custom Interval (Days) must be between 1 and 3650.')
    }
  }
  const lead = form.renewal_lead_days === '' || form.renewal_lead_days === null || form.renewal_lead_days === undefined
    ? 14
    : Number(form.renewal_lead_days)
  if (!Number.isInteger(lead) || lead < 0 || lead > 365) {
    return tr('Lead Days Before Due must be between 0 and 365.')
  }
  return ''
}

export function getDealRenewalBadge(deal) {
  if (!deal) return null
  const cycleNo = Number(deal.renewal_cycle_no || 0)
  if (cycleNo > 0) {
    return {
      kind: 'cycle',
      cycleNo,
      text: `Renewal #${cycleNo}`,
    }
  }
  if (Number(deal.is_recurring) === 1 && deal.renewal_status && deal.renewal_status !== 'Inactive') {
    return {
      kind: 'recurring',
      cycleNo: 0,
      text: 'Recurring',
    }
  }
  return null
}
