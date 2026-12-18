import test from 'node:test'
import assert from 'node:assert/strict'

import {
  assignmentLogBadgeClass,
  createEmptyAssignmentRule,
  normalizeRuleForEdit,
  validateAssignmentRule,
} from '../src/utils/leadRouting.js'

test('validateAssignmentRule validates Specific User and Round Robin modes', () => {
  const empty = createEmptyAssignmentRule()
  assert.equal(validateAssignmentRule(empty).valid, false)

  const specificMissingUser = { ...empty, rule_name: 'FB Rule', priority: 10, assignment_mode: 'Specific User' }
  assert.equal(validateAssignmentRule(specificMissingUser).valid, false)

  const specificOk = { ...specificMissingUser, assign_to_user: 'sales1@example.com' }
  assert.equal(validateAssignmentRule(specificOk).valid, true)

  const rrDup = {
    ...empty,
    rule_name: 'RR Rule',
    priority: 10,
    assignment_mode: 'Round Robin',
    members: [
      { user: 'sales1@example.com', enabled: 1 },
      { user: 'sales1@example.com', enabled: 1 },
    ],
  }
  assert.equal(validateAssignmentRule(rrDup).valid, false)

  const rrOk = normalizeRuleForEdit({
    rule_name: 'RR Rule',
    priority: 5,
    assignment_mode: 'Round Robin',
    members: [
      { user: 'sales1@example.com', enabled: 1 },
      { user: 'sales2@example.com', enabled: 1 },
    ],
  })
  assert.equal(validateAssignmentRule(rrOk).valid, true)
})

test('assignmentLogBadgeClass maps status badges consistently', () => {
  assert.match(assignmentLogBadgeClass('Assigned'), /green/)
  assert.match(assignmentLogBadgeClass('Fallback Assigned'), /amber/)
  assert.match(assignmentLogBadgeClass('No Eligible User'), /red/)
})
