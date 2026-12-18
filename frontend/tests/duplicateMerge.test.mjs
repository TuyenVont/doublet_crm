import test from 'node:test'
import assert from 'node:assert/strict'

import {
  buildFieldOverridesPayload,
  canApproveRequest,
  canCancelRequest,
  canRetryRequest,
  formatHygieneDateTime,
  normalizeHygieneTab,
  totalImpactCount,
} from '../src/utils/duplicateMerge.js'

test('normalizeHygieneTab falls back to needs-review for unknown tabs', () => {
  assert.equal(normalizeHygieneTab('needs-review'), 'needs-review')
  assert.equal(normalizeHygieneTab('duplicates'), 'duplicates')
  assert.equal(normalizeHygieneTab('requests'), 'requests')
  assert.equal(normalizeHygieneTab('unknown'), 'needs-review')
  assert.equal(normalizeHygieneTab(''), 'needs-review')
})

test('formatHygieneDateTime formats ISO datetime to dd/mm/yyyy HH:mm', () => {
  assert.equal(formatHygieneDateTime('2026-12-18 16:05:30'), '18/12/2026 16:05')
  assert.equal(formatHygieneDateTime('2026-12-18T09:15:00'), '18/12/2026 09:15')
  assert.equal(formatHygieneDateTime('2026-12-18'), '18/12/2026')
  assert.equal(formatHygieneDateTime(''), '—')
})

test('buildFieldOverridesPayload respects selection and default_choice', () => {
  const fields = [
    { fieldname: 'first_name', default_choice: 'primary' },
    { fieldname: 'phone', default_choice: 'duplicate' },
    { fieldname: 'email', default_choice: 'primary' },
  ]
  const payload = buildFieldOverridesPayload(fields, { email: 'duplicate' })
  assert.deepEqual(payload, {
    first_name: 'primary',
    phone: 'duplicate',
    email: 'duplicate',
  })
})

test('totalImpactCount sums numeric link counts', () => {
  assert.equal(totalImpactCount({ deals: 2, quotations: 1, tasks: 3 }), 6)
  assert.equal(totalImpactCount({}), 0)
  assert.equal(totalImpactCount(null), 0)
})

test('request action guards enforce role and status boundaries', () => {
  const pendingReq = { status: 'Pending', requested_by: 'sales1@example.com' }
  assert.equal(canApproveRequest(pendingReq, true), true)
  assert.equal(canApproveRequest(pendingReq, false), false)
  assert.equal(canCancelRequest(pendingReq, 'sales1@example.com', false), true)
  assert.equal(canCancelRequest(pendingReq, 'sales2@example.com', false), false)
  assert.equal(canCancelRequest(pendingReq, 'sales2@example.com', true), true)

  const failedReq = { status: 'Failed', requested_by: 'sales1@example.com' }
  assert.equal(canRetryRequest(failedReq, true), true)
  assert.equal(canRetryRequest(failedReq, false), false)
  assert.equal(canApproveRequest(failedReq, true), false)
})
