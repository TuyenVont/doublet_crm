import test from 'node:test'
import assert from 'node:assert/strict'

import {
  buildDefaultSnoozeDatetime,
  computeNextTriageIndex,
  fetchTriageQueue,
  formatDateDdMmYyyy,
  getPriorityBadgeClass,
  getTriageBucketClass,
  getTriageBucketLabel,
  performTriageAction,
} from '../src/utils/taskTriage.js'

test('triage bucket and priority helpers return expected labels and classes', () => {
  assert.equal(getTriageBucketLabel('overdue'), 'Overdue')
  assert.equal(getTriageBucketLabel('due_today'), 'Due Today')
  assert.equal(getTriageBucketLabel('unknown'), 'Open')

  assert.ok(getTriageBucketClass('overdue').includes('red'))
  assert.ok(getTriageBucketClass('due_today').includes('amber'))
  assert.ok(getPriorityBadgeClass('Urgent').includes('red'))
  assert.ok(getPriorityBadgeClass('High').includes('orange'))
})

test('formatDateDdMmYyyy formats ISO date and datetime strings', () => {
  assert.equal(formatDateDdMmYyyy(null), '—')
  assert.equal(formatDateDdMmYyyy('2026-12-18'), '18/12/2026')
  assert.equal(formatDateDdMmYyyy('2026-12-18 14:30:00'), '18/12/2026 14:30')
})

test('computeNextTriageIndex advances sequentially and wraps safely', () => {
  const queue = [{ name: 'T-1' }, { name: 'T-2' }, { name: 'T-3' }]
  assert.equal(computeNextTriageIndex([], 'T-1'), -1)
  assert.equal(computeNextTriageIndex(queue, 'T-1'), 1)
  assert.equal(computeNextTriageIndex(queue, 'T-3'), 0)
  assert.equal(computeNextTriageIndex(queue, 'MISSING'), 0)
})

test('fetchTriageQueue and performTriageAction invoke expected RPC methods', async () => {
  const calls = []
  const mockCall = async (method, args) => {
    calls.push({ method, args })
    return { ok: true }
  }

  await fetchTriageQueue(mockCall, { owner: 'sales@example.com', includeDeals: 1, limit: 25 })
  assert.equal(calls[0].method, 'doublet_crm.api.task_triage.get_triage_queue')
  assert.equal(calls[0].args.owner, 'sales@example.com')
  assert.equal(calls[0].args.limit, 25)

  await performTriageAction(mockCall, {
    taskName: 'TASK-001',
    action: 'complete',
    callbackResult: 'Reached',
  })
  assert.equal(calls[1].method, 'doublet_crm.api.task_triage.triage_task_action')
  assert.equal(calls[1].args.task_name, 'TASK-001')
  assert.equal(calls[1].args.action, 'complete')
  assert.equal(calls[1].args.callback_result, 'Reached')

  assert.match(buildDefaultSnoozeDatetime(24), /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/)
})
