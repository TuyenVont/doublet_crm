import assert from 'node:assert/strict'
import test from 'node:test'

import {
  buildTaskFilterQuery,
  buildTaskFilters,
  defaultTaskFilterState,
  isDefaultTaskFilter,
  parseTaskFilterQuery,
} from '../src/utils/taskFilters.js'

test('parseTaskFilterQuery validates status, priority, due and my_tasks', () => {
  assert.deepEqual(parseTaskFilterQuery({}), defaultTaskFilterState())

  assert.deepEqual(
    parseTaskFilterQuery({
      my_tasks: '0',
      status: 'In Progress',
      priority: 'Urgent',
      due_date_filter: 'Overdue',
    }),
    {
      myTasks: false,
      status: 'In Progress',
      priority: 'Urgent',
      due: 'Overdue',
    },
  )

  assert.deepEqual(
    parseTaskFilterQuery({
      my_tasks: '1',
      status: 'InvalidStatus',
      priority: 'InvalidPriority',
      due_date_filter: 'InvalidDue',
    }),
    defaultTaskFilterState(),
  )
})

test('buildTaskFilters combines My Tasks, Status, Priority and Due Date', () => {
  const now = new Date(2026, 11, 14, 15, 30, 0)

  assert.deepEqual(
    buildTaskFilters({
      myTasks: true,
      user: 'sales@example.com',
      status: 'Todo',
      priority: 'High',
      due: 'Overdue',
      now,
    }),
    [
      ['assigned_to', '=', 'sales@example.com'],
      ['status', '=', 'Todo'],
      ['priority', '=', 'High'],
      ['due_date', '<', '2026-12-14 15:30:00'],
      ['status', 'not in', ['Done', 'Canceled']],
    ],
  )

  assert.deepEqual(
    buildTaskFilters({
      myTasks: false,
      user: 'sales@example.com',
      status: '',
      priority: 'Urgent',
      due: 'Due Today',
      now,
    }),
    [
      ['priority', '=', 'Urgent'],
      ['due_date', 'between', ['2026-12-14 00:00:00', '2026-12-14 23:59:59']],
    ],
  )

  assert.deepEqual(
    buildTaskFilters({
      focusedTask: 'TASK-001',
      myTasks: true,
      user: 'sales@example.com',
      status: 'Todo',
      priority: 'High',
      due: 'Overdue',
      now,
    }),
    [['name', '=', 'TASK-001']],
  )
})

test('isDefaultTaskFilter and buildTaskFilterQuery support Reset', () => {
  const defaults = defaultTaskFilterState()
  assert.equal(isDefaultTaskFilter(defaults), true)
  assert.equal(isDefaultTaskFilter({ ...defaults, priority: 'High' }), false)
  assert.equal(isDefaultTaskFilter({ ...defaults, status: 'Done' }), false)
  assert.equal(isDefaultTaskFilter({ ...defaults, due: 'Upcoming' }), false)
  assert.equal(isDefaultTaskFilter({ ...defaults, myTasks: false }), false)

  const query = buildTaskFilterQuery(
    { status: 'Todo', priority: 'High', foo: 'bar' },
    defaults,
  )
  assert.deepEqual(query, {
    foo: 'bar',
    my_tasks: '1',
    due_date_filter: 'All',
  })
})
