import test from 'node:test'
import assert from 'node:assert/strict'

import {
  clampedProgressWidth,
  formatPeriodLabel,
  periodNumbersForType,
  progressBarClass,
  statusBadgeClass,
  validateSalesTargetPayload,
} from '../src/utils/salesTargets.js'

test('periodNumbersForType and formatPeriodLabel handle Monthly, Quarterly, and Yearly', () => {
  assert.equal(periodNumbersForType('Monthly').length, 12)
  assert.deepEqual(periodNumbersForType('Quarterly'), [1, 2, 3, 4])
  assert.deepEqual(periodNumbersForType('Yearly'), [1])

  assert.equal(formatPeriodLabel('Monthly', 2026, 3), '03/2026')
  assert.equal(formatPeriodLabel('Quarterly', 2026, 4), 'Q4/2026')
  assert.equal(formatPeriodLabel('Yearly', 2026, 1), '2026')
})

test('validateSalesTargetPayload enforces required fields and positive amount', () => {
  const invalid = validateSalesTargetPayload({
    salesperson: '',
    period_type: 'Quarterly',
    year: 2026,
    period_no: 5,
    target_metric: 'Won Deal Value',
    target_amount: 0,
  })
  assert.equal(invalid.valid, false)
  assert.ok(invalid.errors.salesperson)
  assert.ok(invalid.errors.period_no)
  assert.ok(invalid.errors.target_amount)

  const valid = validateSalesTargetPayload({
    salesperson: 'sales@example.com',
    period_type: 'Monthly',
    year: 2026,
    period_no: 12,
    target_metric: 'Booked Sales',
    target_amount: 150000,
  })
  assert.equal(valid.valid, true)
})

test('progress helpers clamp width and map semantic classes', () => {
  assert.equal(clampedProgressWidth(null), '0%')
  assert.equal(clampedProgressWidth(145), '100%')
  assert.equal(clampedProgressWidth(42.5), '42.5%')
  assert.ok(statusBadgeClass('Achieved').includes('emerald'))
  assert.ok(progressBarClass('At Risk').includes('amber'))
})
