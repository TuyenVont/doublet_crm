export const COLUMN_WIDTHS_STORAGE_PREFIX = 'dt_col_widths_'
export const DEFAULT_MIN_COLUMN_WIDTH = 80
export const DEFAULT_MAX_COLUMN_WIDTH = 640

export function columnWidthsStorageKey(viewKey) {
  return `${COLUMN_WIDTHS_STORAGE_PREFIX}${String(viewKey || 'default').trim()}`
}

export function clampColumnWidth(width, minWidth = DEFAULT_MIN_COLUMN_WIDTH, maxWidth = DEFAULT_MAX_COLUMN_WIDTH) {
  const num = Number(width)
  const min = Math.max(40, Number(minWidth) || DEFAULT_MIN_COLUMN_WIDTH)
  const max = Math.max(min, Number(maxWidth) || DEFAULT_MAX_COLUMN_WIDTH)
  if (!Number.isFinite(num)) return min
  return Math.min(max, Math.max(min, Math.round(num)))
}

export function loadColumnWidths(
  viewKey,
  defaults = {},
  storage = typeof localStorage !== 'undefined' ? localStorage : null,
) {
  const merged = { ...defaults }
  if (!storage || typeof storage.getItem !== 'function') return merged
  try {
    const raw = storage.getItem(columnWidthsStorageKey(viewKey))
    if (!raw) return merged
    const parsed = JSON.parse(raw)
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) return merged
    for (const [key, value] of Object.entries(parsed)) {
      if (Number.isFinite(Number(value)) && Number(value) >= 40) {
        merged[key] = clampColumnWidth(value)
      }
    }
  } catch {
    // Ignore invalid JSON or storage access errors
  }
  return merged
}

export function saveColumnWidths(
  viewKey,
  widths,
  storage = typeof localStorage !== 'undefined' ? localStorage : null,
) {
  const clean = {}
  for (const [key, value] of Object.entries(widths || {})) {
    if (Number.isFinite(Number(value)) && Number(value) >= 40) {
      clean[key] = clampColumnWidth(value)
    }
  }
  if (storage && typeof storage.setItem === 'function') {
    try {
      storage.setItem(columnWidthsStorageKey(viewKey), JSON.stringify(clean))
    } catch {
      // Ignore quota / SSR errors
    }
  }
  return clean
}

export function clearColumnWidths(
  viewKey,
  storage = typeof localStorage !== 'undefined' ? localStorage : null,
) {
  if (storage && typeof storage.removeItem === 'function') {
    try {
      storage.removeItem(columnWidthsStorageKey(viewKey))
    } catch {
      // Ignore storage access errors
    }
  }
}
