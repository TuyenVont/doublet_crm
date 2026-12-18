export const SAVED_VIEW_DOCTYPES = Object.freeze([
  'DoubleT Lead',
  'DoubleT Deal',
  'DoubleT Contact',
  'DoubleT Company',
  'DoubleT Task',
])

export function pickDefaultSavedView(views = []) {
  if (!Array.isArray(views) || !views.length) return null
  const personalDefault = views.find((v) => Number(v.is_default) === 1 && v.scope === 'Personal')
  if (personalDefault) return personalDefault
  return views.find((v) => Number(v.is_default) === 1 && v.scope === 'Shared') || null
}

export function canEditSavedView(view, currentUser, canManageShared = false) {
  if (!view) return false
  if (view.scope === 'Shared') return Boolean(canManageShared)
  return Boolean(canManageShared || view.owner_user === currentUser)
}

export function normalizeSavedViewFilters(filters) {
  if (!filters || typeof filters !== 'object') return {}
  const cleaned = {}
  for (const [k, v] of Object.entries(filters)) {
    if (typeof v === 'boolean') {
      cleaned[k] = v
    } else if (v !== null && v !== undefined && String(v).trim() !== '') {
      cleaned[k] = String(v).trim()
    }
  }
  return cleaned
}

export async function fetchSavedViews(callFn, doctypeName) {
  return callFn('doublet_crm.api.saved_views.list_saved_views', {
    doctype_name: doctypeName,
  })
}

export async function saveSavedView(callFn, payload) {
  return callFn('doublet_crm.api.saved_views.save_saved_view', {
    doctype_name: payload.doctype_name,
    view_name: payload.view_name,
    filters: JSON.stringify(normalizeSavedViewFilters(payload.filters)),
    scope: payload.scope || 'Personal',
    view_mode: payload.view_mode || 'list',
    sort_by: payload.sort_by || '',
    is_default: payload.is_default ? 1 : 0,
    name: payload.name || undefined,
  })
}

export async function deleteSavedView(callFn, name) {
  return callFn('doublet_crm.api.saved_views.delete_saved_view', { name })
}

export async function setDefaultSavedView(callFn, name) {
  return callFn('doublet_crm.api.saved_views.set_default_saved_view', { name })
}
