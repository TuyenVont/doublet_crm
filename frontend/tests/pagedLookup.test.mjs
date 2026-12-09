import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import {
  LOOKUP_PAGE_SIZE,
  createPagedLookupController,
  lookupOption,
  lookupRequest,
} from '../src/utils/pagedLookup.js'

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

test('paged lookup loads pages 2 and 3 without maxOptions slicing in Link.vue', async () => {
  const linkSource = readFileSync(new URL('../src/components/Controls/Link.vue', import.meta.url), 'utf8')
  assert.match(linkSource, /:max-options="paged \? Math\.max\(26, pagedOptions\.length\) : 20"/)
  assert.doesNotMatch(linkSource, /:max-options="paged \? 26 : 20"/)

  const requests = []
  const controller = createPagedLookupController({
    fetchPage: async (req) => {
      requests.push(req)
      if (req.start === 0) {
        return Array.from({ length: LOOKUP_PAGE_SIZE }, (_, i) => ({ name: `C-${i}`, first_name: `First${i}`, last_name: 'A' }))
      }
      if (req.start === 25) {
        return Array.from({ length: LOOKUP_PAGE_SIZE }, (_, i) => ({ name: `C-${25 + i}`, first_name: `Second${i}`, last_name: 'B' }))
      }
      return [{ name: 'C-50', first_name: 'Third0', last_name: 'C' }]
    },
  })

  const page1 = await controller.load({ doctype: 'DoubleT Contact' })
  assert.equal(page1.rows.length, 25)
  assert.equal(page1.hasMore, true)

  const page2 = await controller.load({ doctype: 'DoubleT Contact', append: true })
  assert.equal(page2.rows.length, 50)
  assert.equal(page2.hasMore, true)

  const page3 = await controller.load({ doctype: 'DoubleT Contact', append: true })
  assert.equal(page3.rows.length, 51)
  assert.equal(page3.hasMore, false)
  assert.deepEqual(requests.map(r => r.start), [0, 25, 50])
})

test('paged lookup resets on query/context switch and ignores late responses', async () => {
  let resolveSlow
  let resolveFast
  let callIndex = 0
  const controller = createPagedLookupController({
    fetchPage: () => new Promise((resolve) => {
      callIndex += 1
      if (callIndex === 1) resolveSlow = resolve
      else resolveFast = resolve
    }),
  })

  const slowPromise = controller.load({ doctype: 'DoubleT Contact', txt: 'old', filters: { company: 'COMP-1' } })
  controller.reset()
  assert.deepEqual(controller.snapshot().rows, [])
  assert.equal(controller.snapshot().hasMore, false)

  const fastPromise = controller.load({ doctype: 'DoubleT Contact', txt: 'new', filters: { company: 'COMP-2' } })
  resolveFast([{ name: 'NEW-1', first_name: 'New', last_name: 'Contact' }])
  await fastPromise

  resolveSlow([{ name: 'OLD-1', first_name: 'Old', last_name: 'Contact' }])
  await slowPromise

  const snap = controller.snapshot()
  assert.deepEqual(snap.rows.map(r => r.value), ['NEW-1'])
  assert.equal(snap.loading, false)
})
