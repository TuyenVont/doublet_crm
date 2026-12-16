import test from 'node:test'
import assert from 'node:assert/strict'

import {
  DEAL_CONTACT_ROLES,
  formatDealContactPayload,
  normalizeDealContactRows,
  setSinglePrimary,
  validateDealContactRows,
} from '../src/utils/dealContacts.js'

test('DEAL_CONTACT_ROLES contains all 6 approved roles', () => {
  assert.deepEqual(DEAL_CONTACT_ROLES, [
    'Decision Maker',
    'Operator',
    'Quotation Contact',
    'Technical Evaluator',
    'Billing / Finance',
    'Other',
  ])
})

test('validateDealContactRows accepts valid multi-role contacts with single primary', () => {
  const rows = [
    { contact: 'CON-1', role: 'Decision Maker', is_primary: 1, notes: 'VP' },
    { contact: 'CON-2', role: 'Operator', is_primary: 0, notes: '' },
    { contact: 'CON-3', role: 'Quotation Contact', is_primary: 0, notes: '' },
  ]
  const result = validateDealContactRows(rows)
  assert.equal(result.valid, true)
  assert.equal(result.error, null)
})

test('validateDealContactRows rejects missing contact, invalid role, duplicate pair, and multiple primaries', () => {
  assert.equal(validateDealContactRows([{ contact: '', role: 'Operator' }]).valid, false)
  assert.equal(validateDealContactRows([{ contact: 'CON-1', role: 'Unknown' }]).valid, false)
  assert.equal(
    validateDealContactRows([
      { contact: 'CON-1', role: 'Decision Maker', is_primary: 0 },
      { contact: 'CON-1', role: 'Decision Maker', is_primary: 0 },
    ]).valid,
    false
  )
  assert.equal(
    validateDealContactRows([
      { contact: 'CON-1', role: 'Decision Maker', is_primary: 1 },
      { contact: 'CON-2', role: 'Operator', is_primary: 1 },
    ]).valid,
    false
  )
})

test('setSinglePrimary toggles and enforces at most one primary row', () => {
  const rows = [
    { contact: 'CON-1', role: 'Decision Maker', is_primary: 1 },
    { contact: 'CON-2', role: 'Operator', is_primary: 0 },
  ]
  const switched = setSinglePrimary(rows, 1)
  assert.deepEqual(
    switched.map((r) => r.is_primary),
    [0, 1]
  )
  const cleared = setSinglePrimary(switched, 1)
  assert.deepEqual(
    cleared.map((r) => r.is_primary),
    [0, 0]
  )
})

test('formatDealContactPayload trims and normalizes rows for API save', () => {
  const normalized = normalizeDealContactRows([
    { contact: ' CON-1 ', contact_name: 'Alice', role: ' Quotation Contact ', is_primary: true, notes: ' Main ' },
  ])
  assert.deepEqual(formatDealContactPayload(normalized), [
    { contact: 'CON-1', role: 'Quotation Contact', is_primary: 1, notes: 'Main' },
  ])
})
