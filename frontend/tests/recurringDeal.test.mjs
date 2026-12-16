import assert from 'node:assert/strict'
import test from 'node:test'

import { buildDealListFilters } from '../src/utils/dealFilters.js'
import {
  formatIntervalLabel,
  getDealRenewalBadge,
  getRenewalStatusClass,
  validateRenewalForm,
} from '../src/utils/recurringDeal.js'

test('validateRenewalForm validates interval, custom days, and lead days', () => {
  assert.equal(validateRenewalForm({ is_recurring: false }), '')
  assert.match(
    validateRenewalForm({ is_recurring: true, renewal_interval: '' }),
    /Renewal Interval is required/,
  )
  assert.match(
    validateRenewalForm({
      is_recurring: true,
      renewal_interval: 'Custom Days',
      renewal_interval_days: 0,
      renewal_lead_days: 14,
    }),
    /Custom Interval/,
  )
  assert.match(
    validateRenewalForm({
      is_recurring: true,
      renewal_interval: 'Monthly',
      renewal_lead_days: -1,
    }),
    /Lead Days/,
  )
  assert.equal(
    validateRenewalForm({
      is_recurring: true,
      renewal_interval: 'Custom Days',
      renewal_interval_days: 90,
      renewal_lead_days: 7,
    }),
    '',
  )
})

test('formatIntervalLabel and getRenewalStatusClass format labels and classes cleanly', () => {
  assert.equal(formatIntervalLabel('Quarterly'), 'Quarterly')
  assert.equal(formatIntervalLabel('Custom Days', 45), 'Every 45 days')
  assert.match(getRenewalStatusClass('Active'), /emerald/)
  assert.match(getRenewalStatusClass('Paused'), /amber/)
  assert.match(getRenewalStatusClass('Completed'), /blue/)
})

test('getDealRenewalBadge prioritizes cycle number over generic recurring flag', () => {
  assert.equal(getDealRenewalBadge({ is_recurring: 0, renewal_cycle_no: 0 }), null)
  assert.deepEqual(
    getDealRenewalBadge({ is_recurring: 1, renewal_status: 'Active', renewal_cycle_no: 0 }),
    { kind: 'recurring', cycleNo: 0, text: 'Recurring' },
  )
  assert.deepEqual(
    getDealRenewalBadge({ is_recurring: 1, renewal_status: 'Active', renewal_cycle_no: 2 }),
    { kind: 'cycle', cycleNo: 2, text: 'Renewal #2' },
  )
})

test('buildDealListFilters supports recurring and renewed deal filters', () => {
  assert.deepEqual(buildDealListFilters({ renewal: 'recurring' }), { is_recurring: 1 })
  assert.deepEqual(buildDealListFilters({ renewal: 'renewed' }), { renewal_cycle_no: ['>', 0] })
})
