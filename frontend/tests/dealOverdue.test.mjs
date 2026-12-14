import assert from 'node:assert/strict'
import test from 'node:test'

import {
  dealNamesKey,
  getDealOverdueCount,
  normalizeOverdueCounts,
} from '../src/utils/dealOverdue.js'

test('dealNamesKey deduplicates and sorts deal names stably', () => {
  assert.equal(
    dealNamesKey([{ name: 'DEAL-2' }, { name: 'DEAL-1' }, { name: 'DEAL-2' }, {}]),
    JSON.stringify(['DEAL-1', 'DEAL-2']),
  )
  assert.equal(dealNamesKey([]), '[]')
})

test('normalizeOverdueCounts sanitizes response counts', () => {
  assert.deepEqual(
    normalizeOverdueCounts({
      counts: { 'DEAL-1': 3, 'DEAL-2': 0, 'DEAL-3': -1, 'DEAL-4': 'bad' },
    }),
    { 'DEAL-1': 3 },
  )
  assert.deepEqual(normalizeOverdueCounts(null), {})
})

test('getDealOverdueCount returns integer count or 0', () => {
  const counts = { 'DEAL-1': 2 }
  assert.equal(getDealOverdueCount(counts, 'DEAL-1'), 2)
  assert.equal(getDealOverdueCount(counts, 'DEAL-9'), 0)
  assert.equal(getDealOverdueCount(null, 'DEAL-1'), 0)
})
