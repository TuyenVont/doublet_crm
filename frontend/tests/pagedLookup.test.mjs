import assert from 'node:assert/strict'
import test from 'node:test'
import { LOOKUP_PAGE_SIZE, lookupOption, lookupRequest } from '../src/utils/pagedLookup.js'

test('paged CRM lookup keeps scoped filters and advances by a complete page', () => {
  const filters = { company: 'COMPANY-1' }
  assert.deepEqual(lookupRequest('DoubleT Contact', '  Lan  ', filters, LOOKUP_PAGE_SIZE), {
    doctype: 'DoubleT Contact', txt: 'Lan', filters, start: 25, page_length: 25, as_dict: 1,
  })
  assert.equal(lookupRequest('DoubleT Deal', 'Renewal').filter_fields, JSON.stringify(['deal_type', 'amount', 'expected_close_date']))
})

test('Contact and Product labels carry useful metadata without technical IDs', () => {
  assert.deepEqual(lookupOption('DoubleT Contact', {
    name: '9x2f8zz0', first_name: 'Lan', last_name: 'Nguyễn', email: 'lan@example.test', phone: '0900000000',
  }), { value: '9x2f8zz0', label: 'Lan Nguyễn', description: 'lan@example.test · 0900000000' })
  assert.deepEqual(lookupOption('DoubleT Product', {
    name: 'PRD-00003', product_name: 'Tư vấn KH', sku: 'PRD-00003',
  }), { value: 'PRD-00003', label: 'Tư vấn KH', description: 'PRD-00003' })
  assert.deepEqual(lookupOption('DoubleT Deal', {
    name: 'DEAL-00003', deal_title: 'Renewal', deal_type: 'COMPANY', amount: 1500, expected_close_date: '2026-12-30',
  }), { value: 'DEAL-00003', label: 'Renewal', description: 'COMPANY · 1500 · 2026-12-30' })
})
