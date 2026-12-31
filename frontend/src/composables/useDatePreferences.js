import { ref } from 'vue'

const STORAGE_KEY = 'dt_date_prefs'
const VALID_DATE_FORMATS = ['DD/MM/YYYY', 'YYYY-MM-DD', 'MM/DD/YYYY']
const VALID_TIME_FORMATS = ['24h', '12h']

function readStored() {
  try {
    const raw = typeof localStorage !== 'undefined' ? localStorage.getItem(STORAGE_KEY) : null
    if (!raw) return { dateFormat: 'DD/MM/YYYY', timeFormat: '24h' }
    const parsed = JSON.parse(raw)
    return {
      dateFormat: VALID_DATE_FORMATS.includes(parsed?.dateFormat) ? parsed.dateFormat : 'DD/MM/YYYY',
      timeFormat: VALID_TIME_FORMATS.includes(parsed?.timeFormat) ? parsed.timeFormat : '24h',
    }
  } catch {
    return { dateFormat: 'DD/MM/YYYY', timeFormat: '24h' }
  }
}

const initial = readStored()
const dateFormat = ref(initial.dateFormat)
const timeFormat = ref(initial.timeFormat)

function persist() {
  try {
    if (typeof localStorage !== 'undefined') {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({ dateFormat: dateFormat.value, timeFormat: timeFormat.value })
      )
    }
  } catch {}
}

export function setDateFormat(fmt) {
  if (!VALID_DATE_FORMATS.includes(fmt)) return
  dateFormat.value = fmt
  persist()
}

export function setTimeFormat(fmt) {
  if (!VALID_TIME_FORMATS.includes(fmt)) return
  timeFormat.value = fmt
  persist()
}

function parseParts(value) {
  if (!value) return null
  const raw = String(value).trim()
  const m = raw.match(/^(\d{4})-(\d{2})-(\d{2})(?:[T\s](\d{2}):(\d{2})(?::(\d{2}))?)?/)
  if (!m) return null
  return {
    yyyy: m[1],
    mm: m[2],
    dd: m[3],
    hh: m[4] || '',
    min: m[5] || '',
    sec: m[6] || '',
  }
}

export function formatDateByPref(value, fmt = dateFormat.value) {
  const p = parseParts(value)
  if (!p) return value ? String(value).replace(/\.\d{3,6}$/, '').replace(/\s+00:00:00$/, '') : ''
  if (fmt === 'YYYY-MM-DD') return `${p.yyyy}-${p.mm}-${p.dd}`
  if (fmt === 'MM/DD/YYYY') return `${p.mm}/${p.dd}/${p.yyyy}`
  return `${p.dd}/${p.mm}/${p.yyyy}`
}

export function formatDateTimeByPref(value, dFmt = dateFormat.value, tFmt = timeFormat.value) {
  const p = parseParts(value)
  if (!p) return value ? String(value).replace(/\.\d{3,6}$/, '').replace(/\s+00:00:00$/, '') : ''
  const datePart = formatDateByPref(value, dFmt)
  if (!p.hh || (p.hh === '00' && p.min === '00' && (!p.sec || p.sec === '00'))) {
    return datePart
  }
  if (tFmt === '12h') {
    const h24 = Number(p.hh)
    const period = h24 >= 12 ? 'PM' : 'AM'
    const h12 = h24 % 12 || 12
    return `${datePart} ${String(h12).padStart(2, '0')}:${p.min} ${period}`
  }
  return `${datePart} ${p.hh}:${p.min}`
}

export function useDatePreferences() {
  return {
    dateFormat,
    timeFormat,
    VALID_DATE_FORMATS,
    VALID_TIME_FORMATS,
    setDateFormat,
    setTimeFormat,
    formatDateByPref,
    formatDateTimeByPref,
  }
}
