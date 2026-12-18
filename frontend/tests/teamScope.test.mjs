import test from 'node:test'
import assert from 'node:assert/strict'

import {
  buildTeamRegionFilterParams,
  canAccessTeamRegionFilters,
  filterRecordsByAllowedOwners,
  filterTeamsByRegion,
  normalizeRegionPayload,
  normalizeTeamPayload,
  normalizeTeamScopeSettings,
  validateTeamForm,
} from '../src/utils/teamScope.js'

test('normalizeTeamScopeSettings defaults to disabled team scope and Own Only', () => {
  const s = normalizeTeamScopeSettings({})
  assert.deepEqual(s, {
    team_scope_enabled: false,
    team_manager_can_write: true,
    member_peer_visibility: 'Own Only',
  })
  const custom = normalizeTeamScopeSettings({
    team_scope_enabled: 1,
    team_manager_can_write: 0,
    member_peer_visibility: 'Team Read-only',
  })
  assert.deepEqual(custom, {
    team_scope_enabled: true,
    team_manager_can_write: false,
    member_peer_visibility: 'Team Read-only',
  })
})

test('normalizeTeamPayload & validateTeamForm catch empty name, duplicate user and self-cycle', () => {
  const errsEmpty = validateTeamForm({ team_name: '   ', members: [] })
  assert.equal(errsEmpty.team_name, 'Team Name is required.')

  const errsDup = validateTeamForm({
    team_name: 'North',
    members: [
      { user: 'a@example.com', team_role: 'Member' },
      { user: 'a@example.com', team_role: 'Manager' },
    ],
  })
  assert.equal(errsDup.members, 'User is already a member of this team.')

  const errsCycle = validateTeamForm({
    name: 'North',
    team_name: 'North',
    parent_team: 'North',
    members: [],
  })
  assert.equal(errsCycle.parent_team, 'Team hierarchy cannot contain a cycle.')

  const payload = normalizeTeamPayload({
    team_name: '  North  ',
    region: 'VN-North',
    members: [
      { user: 'mgr@example.com', team_role: 'Manager', is_active: true },
      { user: '', team_role: 'Member' },
    ],
  })
  assert.equal(payload.team_name, 'North')
  assert.equal(payload.members.length, 1)
  assert.equal(payload.members[0].team_role, 'Manager')
  assert.equal(payload.members[0].is_active, 1)

  const reg = normalizeRegionPayload({ region_name: '  South  ', enabled: 0 })
  assert.equal(reg.region_name, 'South')
  assert.equal(reg.enabled, 0)
})

test('canAccessTeamRegionFilters & filterTeamsByRegion & filterRecordsByAllowedOwners', () => {
  assert.equal(canAccessTeamRegionFilters({ can_manage: false, is_team_manager: false }), false)
  assert.equal(canAccessTeamRegionFilters({ can_manage: false, is_team_manager: true }), true)
  assert.equal(canAccessTeamRegionFilters({ can_manage: true, is_team_manager: false }), true)

  const teams = [
    { value: 'T1', region: 'North' },
    { value: 'T2', region: 'South' },
  ]
  assert.deepEqual(filterTeamsByRegion(teams, 'North'), [{ value: 'T1', region: 'North' }])
  assert.deepEqual(filterTeamsByRegion(teams, ''), teams)
  assert.deepEqual(buildTeamRegionFilterParams({ team: 'T1', region: '  ' }), { team: 'T1' })

  const recs = [
    { name: 'D1', deal_owner: 'u1@x.com', owner: 'admin' },
    { name: 'D2', deal_owner: 'u2@x.com', owner: 'u2@x.com' },
  ]
  assert.equal(filterRecordsByAllowedOwners(recs, null, 'deal_owner').length, 2)
  assert.deepEqual(
    filterRecordsByAllowedOwners(recs, ['u1@x.com'], 'deal_owner').map((r) => r.name),
    ['D1'],
  )
  assert.deepEqual(filterRecordsByAllowedOwners(recs, [], 'deal_owner'), [])

  const objectShapeRecs = [
    { name: 'L1', lead_owner: { label: 'u1@x.com', full_name: 'u1@x.com' }, owner: 'admin@x.com' },
    { name: 'L2', lead_owner: { label: 'Unassigned', full_name: 'Unassigned' }, owner: 'u1@x.com' },
    { name: 'L3', lead_owner: { label: 'u2@x.com', full_name: 'u2@x.com' }, owner: 'u2@x.com' },
  ]
  assert.deepEqual(
    filterRecordsByAllowedOwners(objectShapeRecs, ['u1@x.com'], 'lead_owner').map((r) => r.name),
    ['L1', 'L2'],
  )
})
