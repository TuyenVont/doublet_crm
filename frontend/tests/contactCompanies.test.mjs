import test from 'node:test'
import assert from 'node:assert/strict'

import {
  normalizeContactCompaniesPayload,
  resolveCompanyChoiceForContact,
  validateContactCompanies,
} from '../src/utils/contactCompanies.js'

test('validateContactCompanies rejects duplicates, multiple primaries, and inactive primary', () => {
  assert.equal(
    validateContactCompanies([
      { company: 'COMP-1', is_primary: 1, is_active: 1 },
      { company: 'COMP-1', is_primary: 0, is_active: 1 },
    ]),
    'Duplicate Company in list.'
  )

  assert.equal(
    validateContactCompanies([
      { company: 'COMP-1', is_primary: 1, is_active: 1 },
      { company: 'COMP-2', is_primary: 1, is_active: 1 },
    ]),
    'Only one Company can be marked as Primary.'
  )

  assert.equal(
    validateContactCompanies([{ company: 'COMP-1', is_primary: 1, is_active: 0 }]),
    'An inactive Company link cannot be marked as Primary.'
  )

  assert.equal(
    validateContactCompanies([
      { company: 'COMP-1', is_primary: 1, is_active: 1 },
      { company: 'COMP-2', is_primary: 0, is_active: 1 },
    ]),
    ''
  )
})

test('resolveCompanyChoiceForContact requires explicit selection when multiple active companies exist', () => {
  const one = resolveCompanyChoiceForContact([{ company: 'COMP-1', is_active: 1 }])
  assert.equal(one.company, 'COMP-1')
  assert.equal(one.needsSelection, false)

  const multi = resolveCompanyChoiceForContact([
    { company: 'COMP-1', is_active: 1 },
    { company: 'COMP-2', is_active: 1 },
  ])
  assert.equal(multi.company, '')
  assert.equal(multi.needsSelection, true)

  const preferred = resolveCompanyChoiceForContact(
    [
      { company: 'COMP-1', is_active: 1 },
      { company: 'COMP-2', is_active: 1 },
    ],
    'COMP-2'
  )
  assert.equal(preferred.company, 'COMP-2')
  assert.equal(preferred.needsSelection, true)
})

test('normalizeContactCompaniesPayload filters empty rows and coerces flags', () => {
  const rows = normalizeContactCompaniesPayload([
    { company: ' COMP-1 ', role_title: ' CEO ', is_primary: true, is_active: 1 },
    { company: '', role_title: 'Ignored' },
  ])
  assert.deepEqual(rows, [
    { company: 'COMP-1', role_title: 'CEO', is_primary: 1, is_active: 1, notes: '' },
  ])
})
