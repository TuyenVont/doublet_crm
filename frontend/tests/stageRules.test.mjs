import test from 'node:test'
import assert from 'node:assert/strict'

import {
  buildStageFieldPayload,
  canSubmitStageModal,
  normalizeRequiredFieldsForEdit,
  validateRequiredFieldsConfig,
} from '../src/utils/stageRules.js'

const allowed = [
  { fieldname: 'amount', label: 'Amount', fieldtype: 'Currency' },
  { fieldname: 'expected_close_date', label: 'Expected Close Date', fieldtype: 'Date' },
  { fieldname: 'interested_products', label: 'Interested Products', fieldtype: 'Table' },
]

test('validateRequiredFieldsConfig enforces allowlist and uniqueness', () => {
  const dup = validateRequiredFieldsConfig(
    [
      { fieldname: 'amount', enabled: 1 },
      { fieldname: 'amount', enabled: 1 },
    ],
    allowed,
  )
  assert.equal(dup.valid, false)

  const disallowed = validateRequiredFieldsConfig(
    [{ fieldname: 'name', enabled: 1 }],
    allowed,
  )
  assert.equal(disallowed.valid, false)

  const ok = validateRequiredFieldsConfig(
    normalizeRequiredFieldsForEdit([{ fieldname: 'amount', error_message: 'Need amount', enabled: 1 }]),
    allowed,
  )
  assert.equal(ok.valid, true)
  assert.equal(ok.requiredFields[0].fieldname, 'amount')
})

test('canSubmitStageModal and buildStageFieldPayload handle scalar, amount, table, and permission gates', () => {
  const missing = [
    { fieldname: 'amount', fieldtype: 'Currency', can_edit: true },
    { fieldname: 'expected_close_date', fieldtype: 'Date', can_edit: true },
  ]
  assert.equal(canSubmitStageModal(missing, { amount: 0, expected_close_date: '2026-12-31' }), false)
  assert.equal(canSubmitStageModal(missing, { amount: 150, expected_close_date: '2026-12-31' }), true)
  assert.deepEqual(buildStageFieldPayload(missing, { amount: '150', expected_close_date: '2026-12-31' }), {
    amount: 150,
    expected_close_date: '2026-12-31',
  })

  // Table field or non-editable field blocks modal submit
  assert.equal(
    canSubmitStageModal([{ fieldname: 'interested_products', fieldtype: 'Table', can_edit: true }], {}),
    false,
  )
  assert.equal(
    canSubmitStageModal([{ fieldname: 'amount', fieldtype: 'Currency', can_edit: false }], { amount: 100 }),
    false,
  )
})
