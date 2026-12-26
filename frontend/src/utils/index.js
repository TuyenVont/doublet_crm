import { dayjs, dayjsLocal, getConfig } from 'frappe-ui'
import { formatDateByPref, formatDateTimeByPref } from '@/composables/useDatePreferences'

export function isEmoji(str) {
  if (!str) return false
  const regex = /\p{Extended_Pictographic}/u
  return regex.test(str)
}

export function formatDisplayDate(value) {
  return formatDateByPref(value)
}

export function formatDisplayDateTime(value) {
  return formatDateTimeByPref(value)
}

export function formatDate(date, format, onlyDate = false, onlyTime = false) {
  if (!date) return ''
  try {
    if (onlyDate) return formatDateByPref(date)
    if (onlyTime) return dayjs(date).format('HH:mm')
    if (format) return dayjs(date).format(format)
    return formatDateTimeByPref(date)
  } catch (e) {
    return formatDateTimeByPref(date)
  }
}

function tr(message, replace) {
  if (typeof globalThis.__ === 'function') {
    return globalThis.__(message, replace)
  }
  if (!replace) return message
  return String(message).replace(/{(\d+)}/g, (_, idx) =>
    typeof replace[idx] !== 'undefined' ? replace[idx] : `{${idx}}`,
  )
}

export function timeAgo(date) {
  if (!date) return ''
  try {
    const d = dayjs(date)
    const now = dayjs()
    const diffSec = now.diff(d, 'seconds')

    if (diffSec < 60) return tr('Just now')
    if (diffSec < 3600) return tr('{0}m ago', [Math.floor(diffSec / 60)])
    if (diffSec < 86400) return tr('{0}h ago', [Math.floor(diffSec / 3600)])
    if (diffSec < 86400 * 7) return tr('{0}d ago', [Math.floor(diffSec / 86400)])
    return d.format('YYYY-MM-DD')
  } catch (e) {
    return String(date)
  }
}

import { formatMoney, getBaseCurrency } from './currency.js'

export function formatCurrency(value, currency = getBaseCurrency()) {
  if (value === null || value === undefined || value === '') return formatMoney(0, currency)
  return formatMoney(value, currency)
}

export function formatDuration(totalSeconds) {
  if (!totalSeconds) return ''
  const s = parseInt(totalSeconds, 10)
  if (isNaN(s)) return ''
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const sec = s % 60
  const parts = []
  if (h) parts.push(`${h}h`)
  if (m) parts.push(`${m}m`)
  if (sec) parts.push(`${sec}s`)
  return parts.join(' ')
}

export function isTranslatable(val) {
  return false
}

export function website(url) {
  if (!url) return ''
  if (!url.startsWith('http://') && !url.startsWith('https://')) {
    return 'https://' + url
  }
  return url
}

export * from './frappe-index.js'
