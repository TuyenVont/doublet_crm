import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import test from 'node:test'

import {
  createLatestRequestGate,
  contactCompanyDealContext,
  contactsForCompany,
  customerContextFromSource,
  emptyDealForm,
  representativeDefault,
} from '../src/utils/dealContext.js'

test('customer source produces an exact Deal context', () => {
  assert.deepEqual(customerContextFromSource({ contact: { name: 'CONTACT-1' } }), {
    deal_type: 'PERSONAL', company: '', contact: 'CONTACT-1',
  })
  assert.deepEqual(customerContextFromSource({ company: { name: 'COMPANY-1' } }), {
    deal_type: 'COMPANY', company: 'COMPANY-1', contact: '',
  })
})

test('Contact with readable Company can switch customer type without stale links', () => {
  const contact = { name: 'CONTACT-1', company: 'COMPANY-1' }
  const company = { name: 'COMPANY-1' }
  assert.deepEqual(contactCompanyDealContext(contact, company), {
    deal_type: 'COMPANY', company: 'COMPANY-1', contact: 'CONTACT-1',
  })
  assert.deepEqual(contactCompanyDealContext(contact, company, 'PERSONAL'), {
    deal_type: 'PERSONAL', company: '', contact: 'CONTACT-1',
  })
  assert.deepEqual(contactCompanyDealContext(contact, { name: 'COMPANY-2' }), {
    deal_type: 'PERSONAL', company: '', contact: 'CONTACT-1',
  })
})

test('Company representative is automatic only when exactly one eligible Contact exists', () => {
  const rows = [
    { name: 'CONTACT-1', company: 'COMPANY-1' },
    { name: 'CONTACT-2', company: 'COMPANY-1' },
    { name: 'CONTACT-3', company: 'COMPANY-2' },
  ]
  const eligible = contactsForCompany(rows, 'COMPANY-1')
  assert.deepEqual(eligible.map(row => row.name), ['CONTACT-1', 'CONTACT-2'])
  assert.equal(representativeDefault(eligible), '')
  assert.equal(representativeDefault([rows[2]]), 'CONTACT-3')
})

test('latest-request gate rejects stale Company responses and route contexts', () => {
  const gate = createLatestRequestGate()
  const first = gate.next()
  const second = gate.next()
  assert.equal(gate.isCurrent(first), false)
  assert.equal(gate.isCurrent(second), true)
  gate.invalidate()
  assert.equal(gate.isCurrent(second), false)
})

test('new route context starts from an empty Deal form', () => {
  const form = emptyDealForm()
  form.company = 'COMPANY-OLD'
  assert.deepEqual(emptyDealForm(), {
    deal_title: '', amount: '', stage: '', deal_type: '', contact: '', company: '', expected_close_date: '',
  })
})

test('Contact and Company details expose permission-gated Create Deal entry points', async () => {
  const root = new URL('../src/', import.meta.url)
  const [contact, entity, create, router] = await Promise.all([
    readFile(new URL('pages/ContactDetailView.vue', root), 'utf8'),
    readFile(new URL('pages/DoubleTEntityDetail.vue', root), 'utf8'),
    readFile(new URL('pages/DealCreateView.vue', root), 'utf8'),
    readFile(new URL('router.js', root), 'utf8'),
  ])

  assert.match(contact, /canCreateDeal[\s\S]*name: 'DealCreate'/)
  assert.match(entity, /!isContact && canCreateDeal[\s\S]*name: "DealCreate"/)
  assert.match(create, /frappe\.client\.insert/)
  assert.match(create, /filters: \{ company \}/)
  assert.match(create, /contactRequests\.isCurrent/)
  assert.match(create, /contactsError[\s\S]*Retry/)
  assert.match(create, /Object\.assign\(form, emptyDealForm\(\)\)/)
  assert.match(create, /contactsLoading \|\| Boolean\(contactsError\)/)
  assert.match(router, /path: '\/deals\/new'[\s\S]*name: 'DealCreate'/)
})
