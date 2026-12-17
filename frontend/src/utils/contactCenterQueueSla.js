export const WEEKDAY_CODES = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']

export const SLA_FILTER_Values = ['', 'at_risk', 'breached', 'warning', 'on_track']

export function formatSlaDuration(seconds) {
  if (seconds == null || Number.isNaN(Number(seconds))) return '—'
  const total = Math.max(0, Math.floor(Number(seconds)))
  const hours = Math.floor(total / 3600)
  const minutes = Math.floor((total % 3600) / 60)
  if (hours > 0) return `${hours}h ${minutes}m`
  if (minutes > 0) return `${minutes}m`
  return '< 1m'
}

export function slaBadgeMeta(item) {
  const status = item?.sla_status
  if (!status) return null
  if (status === 'breached') {
    return {
      status: 'breached',
      theme: 'red',
      labelKey: 'SLA Breached',
      pillClass: 'border border-red-200 bg-red-50 text-red-700',
      duration: formatSlaDuration(item.sla_overdue_seconds),
      isOverdue: true,
    }
  }
  if (status === 'warning') {
    return {
      status: 'warning',
      theme: 'orange',
      labelKey: 'SLA Warning',
      pillClass: 'border border-amber-200 bg-amber-50 text-amber-800',
      duration: formatSlaDuration(item.sla_remaining_seconds),
      isOverdue: false,
    }
  }
  if (status === 'on_track') {
    return {
      status: 'on_track',
      theme: 'green',
      labelKey: 'On track',
      pillClass: 'border border-emerald-200 bg-emerald-50 text-emerald-700',
      duration: formatSlaDuration(item.sla_remaining_seconds),
      isOverdue: false,
    }
  }
  return null
}

export function isValidCsatRating(rating) {
  if (typeof rating === 'boolean') return false
  const parsed = Number(rating)
  return Number.isInteger(parsed) && parsed >= 1 && parsed <= 5
}

export function formatCsatStars(rating) {
  if (!isValidCsatRating(rating)) return ''
  const score = Number(rating)
  return '★'.repeat(score) + '☆'.repeat(5 - score)
}

export function toggleWeekday(daysList, dayCode) {
  if (!WEEKDAY_CODES.includes(dayCode)) return [...(daysList || [])]
  const current = new Set(Array.isArray(daysList) ? daysList : [])
  if (current.has(dayCode)) current.delete(dayCode)
  else current.add(dayCode)
  return WEEKDAY_CODES.filter(code => current.has(code))
}

function parseHhMmMinutes(value) {
  const match = /^(\d{2}):(\d{2})$/.exec(String(value || '').trim())
  if (!match) return null
  const hours = Number(match[1])
  const minutes = Number(match[2])
  if (hours === 24 && minutes === 0) return 24 * 60
  if (hours > 23 || minutes > 59) return null
  return hours * 60 + minutes
}

export function validateContactCenterSettingsDraft(draft) {
  if (!draft || typeof draft !== 'object') return 'Invalid settings.'
  const warning = Number(draft.frt_warning_minutes)
  const breach = Number(draft.frt_breach_minutes)
  if (!Number.isInteger(warning) || warning < 1 || warning > 10080) {
    return 'FRT Warning Threshold must be between 1 and 10080 minutes.'
  }
  if (!Number.isInteger(breach) || breach <= warning || breach > 10080) {
    return 'FRT Breach Threshold must be greater than Warning Threshold.'
  }
  if (!String(draft.business_hours_timezone || '').trim()) {
    return 'Timezone is required.'
  }
  const startMin = parseHhMmMinutes(draft.work_start_time)
  const endMin = parseHhMmMinutes(draft.work_end_time)
  if (startMin == null || endMin == null || startMin >= endMin) {
    return 'Work End Time must be later than Work Start Time (HH:MM).'
  }
  if (draft.enable_auto_reply && !String(draft.auto_reply_message || '').trim()) {
    return 'Enter an Out-of-Hours Auto-Reply Message before enabling auto-reply.'
  }
  return ''
}
