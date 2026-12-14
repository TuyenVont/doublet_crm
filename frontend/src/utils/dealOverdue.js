export function dealNamesKey(deals) {
  const names = (Array.isArray(deals) ? deals : [])
    .map((deal) => (typeof deal === 'string' ? deal : deal?.name))
    .filter(Boolean)
  return JSON.stringify([...new Set(names)].sort())
}

export function normalizeOverdueCounts(response) {
  const raw = response && typeof response === 'object' ? response.counts : null
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return {}
  const result = {}
  for (const [name, value] of Object.entries(raw)) {
    const count = Number(value)
    if (name && Number.isFinite(count) && count > 0) {
      result[name] = Math.trunc(count)
    }
  }
  return result
}

export function getDealOverdueCount(overdueCounts, dealName) {
  if (!dealName || !overdueCounts || typeof overdueCounts !== 'object') return 0
  const value = Number(overdueCounts[dealName] || 0)
  return Number.isFinite(value) && value > 0 ? Math.trunc(value) : 0
}
