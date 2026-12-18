export const MAX_BULK_RECORDS = 100

export const BULK_ACTION_DOCTYPES = Object.freeze([
  'DoubleT Lead',
  'DoubleT Deal',
  'DoubleT Task',
])

export function normalizeSelectedNames(selections) {
  if (!selections) return []
  const items = selections instanceof Set ? Array.from(selections) : Array.from(selections)
  const seen = new Set()
  const out = []
  for (const item of items) {
    const clean = typeof item === 'string' ? item.trim() : String(item || '').trim()
    if (clean && !seen.has(clean)) {
      seen.add(clean)
      out.push(clean)
    }
  }
  return out
}

export function validateBulkSelectionCount(names, maxRecords = MAX_BULK_RECORDS) {
  const list = normalizeSelectedNames(names)
  if (!list.length) {
    return { valid: false, count: 0, reason: 'Select at least one record.' }
  }
  if (list.length > maxRecords) {
    return {
      valid: false,
      count: list.length,
      reason: `Cannot process more than ${maxRecords} records at a time.`,
    }
  }
  return { valid: true, count: list.length, reason: '' }
}

export function canShowBulkDelete(options) {
  return Boolean(options?.can_delete)
}

export function canShowBulkAssignOwner(options) {
  return Boolean(options?.can_assign_owner ?? options?.can_assign)
}

export function statusActionLabel(doctype) {
  return doctype === 'DoubleT Deal' ? 'Update Stage' : 'Update Status'
}

export function requiresLostReason(doctype, statuses, selectedValue) {
  if (doctype !== 'DoubleT Deal' || !selectedValue) return false
  const match = (statuses || []).find((item) => item.value === selectedValue)
  return String(match?.stage_type || '').toUpperCase() === 'LOST'
}

export function formatBulkResultSummary(result) {
  if (!result || typeof result !== 'object') {
    return {
      total: 0,
      succeeded: 0,
      failed: 0,
      hasErrors: false,
      errors: [],
    }
  }
  const errors = Array.isArray(result.errors) ? result.errors : []
  const succeeded = Number(result.succeeded || 0)
  const failed = Number(result.failed ?? errors.length)
  const total = Number(result.total ?? succeeded + failed)
  return {
    total,
    succeeded,
    failed,
    hasErrors: failed > 0 || errors.length > 0,
    errors,
  }
}

export function toggleSelectionItem(currentNames, name, checked) {
  const set = new Set(normalizeSelectedNames(currentNames))
  if (!name) return Array.from(set)
  if (checked) {
    set.add(name)
  } else {
    set.delete(name)
  }
  return Array.from(set)
}

export function toggleAllSelectionItems(currentNames, visibleNames, selectAll) {
  const set = new Set(normalizeSelectedNames(currentNames))
  const visible = normalizeSelectedNames(visibleNames)
  if (selectAll) {
    for (const name of visible) set.add(name)
  } else {
    for (const name of visible) set.delete(name)
  }
  return Array.from(set)
}
