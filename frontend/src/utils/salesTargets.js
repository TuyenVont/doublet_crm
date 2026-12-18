export const TARGET_PERIOD_TYPES = ['Monthly', 'Quarterly', 'Yearly']
export const TARGET_METRICS = ['Won Deal Value', 'Booked Sales']

export function periodNumbersForType(periodType) {
  if (periodType === 'Monthly') {
    return Array.from({ length: 12 }, (_, idx) => idx + 1)
  }
  if (periodType === 'Quarterly') {
    return [1, 2, 3, 4]
  }
  return [1]
}

export function formatPeriodLabel(periodType, year, periodNo) {
  if (periodType === 'Monthly') {
    return `${String(periodNo).padStart(2, '0')}/${year}`
  }
  if (periodType === 'Quarterly') {
    return `Q${periodNo}/${year}`
  }
  return `${year}`
}

export function statusBadgeClass(status) {
  if (status === 'Achieved') {
    return 'border-emerald-200 bg-emerald-50 text-emerald-800'
  }
  if (status === 'On Track') {
    return 'border-blue-200 bg-blue-50 text-blue-800'
  }
  if (status === 'At Risk') {
    return 'border-amber-200 bg-amber-50 text-amber-800'
  }
  return 'border-outline-gray-2 bg-surface-gray-1 text-ink-gray-6'
}

export function progressBarClass(status) {
  if (status === 'Achieved') {
    return 'bg-emerald-600'
  }
  if (status === 'On Track') {
    return 'bg-blue-600'
  }
  if (status === 'At Risk') {
    return 'bg-amber-500'
  }
  return 'bg-surface-gray-4'
}

export function clampedProgressWidth(attainmentPct) {
  if (attainmentPct == null || Number.isNaN(Number(attainmentPct))) {
    return '0%'
  }
  const val = Math.max(0, Math.min(100, Number(attainmentPct)))
  return `${val}%`
}

export function validateSalesTargetPayload(payload) {
  const errors = {}
  if (!String(payload?.salesperson || '').trim()) {
    errors.salesperson = 'Salesperson is required.'
  }
  if (!TARGET_PERIOD_TYPES.includes(payload?.period_type)) {
    errors.period_type = 'Invalid Period Type.'
  }
  const year = Number(payload?.year)
  if (!Number.isInteger(year) || year < 2020 || year > 2100) {
    errors.year = 'Year must be between 2020 and 2100.'
  }
  const periodNo = Number(payload?.period_no)
  const validNos = periodNumbersForType(payload?.period_type)
  if (!validNos.includes(periodNo)) {
    errors.period_no = 'Invalid period number for selected Period Type.'
  }
  if (!TARGET_METRICS.includes(payload?.target_metric)) {
    errors.target_metric = 'Invalid Target Metric.'
  }
  const amount = Number(payload?.target_amount)
  if (!Number.isFinite(amount) || amount <= 0) {
    errors.target_amount = 'Target Amount must be greater than zero.'
  }
  return {
    valid: Object.keys(errors).length === 0,
    errors,
  }
}
