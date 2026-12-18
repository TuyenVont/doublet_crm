import test from 'node:test'
import assert from 'node:assert/strict'

import {
  normalizeTagInput,
  parseSelectOptions,
  slugifyCustomFieldname,
  validateCustomFieldPayload,
} from '../src/utils/customFields.js'

test('slugifyCustomFieldname prefixes custom_ and sanitizes characters', () => {
  assert.equal(slugifyCustomFieldname('Customer Tier!'), 'custom_customer_tier')
  assert.equal(slugifyCustomFieldname('custom_region'), 'custom_region')
  assert.equal(slugifyCustomFieldname('   '), '')
})

test('validateCustomFieldPayload enforces allowlist, Select options, and permlevel', () => {
  const badSelect = validateCustomFieldPayload({
    dt: 'DoubleT Lead',
    label: 'Tier',
    fieldtype: 'Select',
    options: '  \n ',
    permlevel: 0,
  })
  assert.equal(badSelect.valid, false)
  assert.ok(badSelect.errors.options)

  const badPerm = validateCustomFieldPayload({
    dt: 'DoubleT Lead',
    label: 'Margin',
    fieldtype: 'Currency',
    permlevel: 5,
  })
  assert.equal(badPerm.valid, false)
  assert.ok(badPerm.errors.permlevel)

  const valid = validateCustomFieldPayload({
    dt: 'DoubleT Deal',
    label: 'Contract Code',
    fieldtype: 'Data',
    permlevel: 1,
  })
  assert.equal(valid.valid, true)
  assert.deepEqual(parseSelectOptions('A\n\nB\n'), ['A', 'B'])
})

test('normalizeTagInput trims and rejects empty, overlong, or comma-containing tags', () => {
  assert.equal(normalizeTagInput('  ').valid, false)
  assert.equal(normalizeTagInput('vip,lead').valid, false)
  assert.equal(normalizeTagInput('x'.repeat(61)).valid, false)
  assert.deepEqual(normalizeTagInput('  VIP Client  '), {
    valid: true,
    value: 'VIP Client',
    error: '',
  })
})
