import assert from 'node:assert/strict'
import test from 'node:test'

import {
  computePlaybookProgress,
  createEmptyPlaybookStep,
  logStatusBadgeClass,
  normalizePlaybookStepsForEdit,
  normalizeStepKey,
  priorityBadgeClass,
  validatePlaybookSteps,
} from '../src/utils/stagePlaybook.js'

test('normalizeStepKey produces deterministic safe slugs', () => {
  assert.equal(normalizeStepKey('', 'Send Proposal PDF!'), 'send_proposal_pdf')
  assert.equal(normalizeStepKey('  Custom_Key-01 ', 'Ignored'), 'custom_key_01')
  assert.equal(normalizeStepKey('', '---', 3), 'step_3')
})

test('validatePlaybookSteps enforces title, unique key, due_in_days, and specific_user', () => {
  const emptyTitle = validatePlaybookSteps([{ step_title: '  ' }])
  assert.equal(emptyTitle.valid, false)

  const dupKeys = validatePlaybookSteps([
    { step_title: 'Call Lead', step_key: 'call' },
    { step_title: 'Call Again', step_key: 'call' },
  ])
  assert.equal(dupKeys.valid, false)

  const badDue = validatePlaybookSteps([{ step_title: 'Follow up', due_in_days: 400 }])
  assert.equal(badDue.valid, false)

  const missingUser = validatePlaybookSteps([
    { step_title: 'Assign', assignee_rule: 'Specific User', specific_user: '' },
  ])
  assert.equal(missingUser.valid, false)

  const valid = validatePlaybookSteps([
    {
      step_title: 'Send Quote',
      auto_create_task: 1,
      default_priority: 'High',
      due_in_days: 2,
      assignee_rule: 'Deal Owner',
      is_required: 1,
      enabled: 1,
    },
  ])
  assert.equal(valid.valid, true)
  assert.equal(valid.steps[0].step_key, 'send_quote')
  assert.equal(valid.steps[0].auto_create_task, 1)
  assert.equal(valid.steps[0].due_in_days, 2)
})

test('computePlaybookProgress calculates completed, total, and percentage', () => {
  assert.deepEqual(computePlaybookProgress([]), { completed: 0, total: 0, percent: 0 })
  assert.deepEqual(
    computePlaybookProgress([
      { is_done: true },
      { is_done: false, task: { status: 'Done' } },
      { is_done: false, task: { status: 'Todo' } },
    ]),
    { completed: 2, total: 3, percent: 67 }
  )
})

test('helpers normalize steps and return semantic badge classes', () => {
  const empty = createEmptyPlaybookStep(1)
  assert.equal(empty.default_priority, 'Medium')
  const normalized = normalizePlaybookStepsForEdit([{ step_title: 'Step A', due_in_days: null }])
  assert.equal(normalized[0].due_in_days, '')
  assert.match(priorityBadgeClass('Urgent'), /red/)
  assert.match(logStatusBadgeClass('Created'), /green/)
  assert.match(logStatusBadgeClass('Skipped Permission'), /amber/)
})
