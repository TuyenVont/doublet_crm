import assert from 'node:assert/strict'
import test from 'node:test'

import { buildReturningBadge } from '../src/utils/returningCustomer.js'

test('buildReturningBadge shows badge only when is_returning is true', () => {
  assert.deepEqual(buildReturningBadge(null), {
    show: false,
    label: '',
    tooltip: '',
  })
  assert.deepEqual(buildReturningBadge({ is_returning: false, order_count: 1, won_deal_count: 1 }), {
    show: false,
    label: '',
    tooltip: '',
  })
})

test('buildReturningBadge formats known and restricted counts without coercing null to 0', () => {
  const full = buildReturningBadge({ is_returning: true, order_count: 3, won_deal_count: 2 })
  assert.equal(full.show, true)
  assert.equal(full.label, 'Returning Customer')
  assert.equal(full.tooltip, 'Orders: 3 · Won Deals: 2')

  const partial = buildReturningBadge({ is_returning: true, order_count: 2, won_deal_count: null })
  assert.equal(partial.show, true)
  assert.equal(partial.tooltip, 'Orders: 2 · Won Deals: —')
})
