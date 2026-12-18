export const MEMBER_PEER_VISIBILITY_OPTIONS = ['Own Only', 'Team Read-only']
export const TEAM_ROLE_OPTIONS = ['Member', 'Manager']

export function normalizeTeamScopeSettings(raw = {}) {
  return {
    team_scope_enabled: Boolean(Number(raw?.team_scope_enabled ?? 0)),
    team_manager_can_write: raw?.team_manager_can_write === undefined ? true : Boolean(Number(raw.team_manager_can_write)),
    member_peer_visibility: MEMBER_PEER_VISIBILITY_OPTIONS.includes(raw?.member_peer_visibility)
      ? raw.member_peer_visibility
      : 'Own Only',
  }
}

export function normalizeTeamPayload(form = {}) {
  const members = Array.isArray(form.members)
    ? form.members
        .filter((row) => row && String(row.user || '').trim())
        .map((row) => ({
          user: String(row.user).trim(),
          team_role: TEAM_ROLE_OPTIONS.includes(row.team_role) ? row.team_role : 'Member',
          is_active: row.is_active === undefined ? 1 : Number(Boolean(row.is_active)),
        }))
    : []

  return {
    name: String(form.name || '').trim() || undefined,
    team_name: String(form.team_name || '').trim(),
    region: String(form.region || '').trim() || '',
    parent_team: String(form.parent_team || '').trim() || '',
    enabled: form.enabled === undefined ? 1 : Number(Boolean(form.enabled)),
    include_child_teams: form.include_child_teams === undefined ? 1 : Number(Boolean(form.include_child_teams)),
    description: String(form.description || '').trim(),
    members,
  }
}

export function normalizeRegionPayload(form = {}) {
  return {
    name: String(form.name || '').trim() || undefined,
    region_name: String(form.region_name || '').trim(),
    parent_region: String(form.parent_region || '').trim() || '',
    enabled: form.enabled === undefined ? 1 : Number(Boolean(form.enabled)),
    description: String(form.description || '').trim(),
  }
}

export function canAccessTeamRegionFilters(myScope = {}) {
  return Boolean(myScope?.can_manage || myScope?.region_filters_available || myScope?.is_team_manager)
}

export function buildTeamRegionFilterParams({ team = '', region = '' } = {}) {
  const params = {}
  const t = String(team || '').trim()
  const r = String(region || '').trim()
  if (t) params.team = t
  if (r) params.region = r
  return params
}

export function filterTeamsByRegion(teams = [], region = '') {
  const r = String(region || '').trim()
  if (!r) return teams
  return teams.filter((t) => String(t.region || '') === r)
}

export function validateTeamForm(form = {}) {
  const errors = {}
  if (!String(form.team_name || '').trim()) {
    errors.team_name = 'Team Name is required.'
  }
  const seen = new Set()
  for (const row of form.members || []) {
    const u = String(row?.user || '').trim()
    if (!u) {
      errors.members = 'Team member User is required.'
      break
    }
    if (seen.has(u)) {
      errors.members = 'User is already a member of this team.'
      break
    }
    seen.add(u)
  }
  if (form.name && form.parent_team && form.name === form.parent_team) {
    errors.parent_team = 'Team hierarchy cannot contain a cycle.'
  }
  return errors
}

function extractOwnerId(val) {
  if (typeof val === 'string') return val.trim()
  if (val && typeof val === 'object') {
    return String(val.value || val.name || val.label || val.full_name || '').trim()
  }
  return ''
}

export function filterRecordsByAllowedOwners(records = [], allowedOwners = null, ownerField = 'owner') {
  if (allowedOwners === null || allowedOwners === undefined) return records
  const allowedSet = new Set(allowedOwners)
  return records.filter((rec) => {
    const primaryOwner = extractOwnerId(rec?.[ownerField])
    const creator = extractOwnerId(rec?.owner)
    return (primaryOwner && allowedSet.has(primaryOwner)) || (creator && allowedSet.has(creator))
  })
}
