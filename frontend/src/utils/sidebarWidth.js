export const SIDEBAR_WIDTH_STORAGE_KEY = 'doublet_crm_sidebar_width'
export const DEFAULT_SIDEBAR_WIDTH = 224
export const MIN_SIDEBAR_WIDTH = 180
export const MAX_SIDEBAR_WIDTH = 360
export const AUTO_COLLAPSE_THRESHOLD = 120
export const COLLAPSED_SIDEBAR_WIDTH = 48

export function clampSidebarWidth(width) {
  const num = Number(width)
  if (!Number.isFinite(num)) return DEFAULT_SIDEBAR_WIDTH
  return Math.min(MAX_SIDEBAR_WIDTH, Math.max(MIN_SIDEBAR_WIDTH, Math.round(num)))
}

export function shouldAutoCollapseSidebar(width) {
  const num = Number(width)
  return Number.isFinite(num) && num < AUTO_COLLAPSE_THRESHOLD
}

export function loadSidebarWidth(storage = typeof localStorage !== 'undefined' ? localStorage : null) {
  if (!storage || typeof storage.getItem !== 'function') return DEFAULT_SIDEBAR_WIDTH
  try {
    const raw = storage.getItem(SIDEBAR_WIDTH_STORAGE_KEY)
    if (raw == null || raw === '') return DEFAULT_SIDEBAR_WIDTH
    return clampSidebarWidth(raw)
  } catch {
    return DEFAULT_SIDEBAR_WIDTH
  }
}

export function saveSidebarWidth(width, storage = typeof localStorage !== 'undefined' ? localStorage : null) {
  const clamped = clampSidebarWidth(width)
  if (!storage || typeof storage.setItem !== 'function') return clamped
  try {
    storage.setItem(SIDEBAR_WIDTH_STORAGE_KEY, String(clamped))
  } catch {
    // Ignore storage quota/SSR errors
  }
  return clamped
}
