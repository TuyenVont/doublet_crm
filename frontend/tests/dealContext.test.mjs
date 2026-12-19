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

test('Contact and Company details expose permission-gated Create Deal modals and preserve /new routes', async () => {
  const root = new URL('../src/', import.meta.url)
  const [
    contact,
    entity,
    create,
    dealModal,
    contactModal,
    companyModal,
    dealsView,
    contactsView,
    companiesView,
    timelinePanel,
    router,
  ] = await Promise.all([
    readFile(new URL('pages/ContactDetailView.vue', root), 'utf8'),
    readFile(new URL('pages/DoubleTEntityDetail.vue', root), 'utf8'),
    readFile(new URL('pages/DealCreateView.vue', root), 'utf8'),
    readFile(new URL('components/Modals/DealCreateModal.vue', root), 'utf8'),
    readFile(new URL('components/Modals/ContactCreateModal.vue', root), 'utf8'),
    readFile(new URL('components/Modals/CompanyCreateModal.vue', root), 'utf8'),
    readFile(new URL('pages/DealsView.vue', root), 'utf8'),
    readFile(new URL('pages/ContactsView.vue', root), 'utf8'),
    readFile(new URL('pages/CompaniesView.vue', root), 'utf8'),
    readFile(new URL('components/History/CustomerTimelinePanel.vue', root), 'utf8'),
    readFile(new URL('router.js', root), 'utf8'),
  ])

  assert.match(contact, /canCreateDeal[\s\S]*<DealCreateModal[\s\S]*:contact-id="contactId"/)
  assert.match(entity, /!isContact && canCreateDeal[\s\S]*<DealCreateModal[\s\S]*:company-id="recordName"/)
  assert.match(dealsView, /<DealCreateModal/)
  assert.match(contactsView, /<ContactCreateModal/)
  assert.match(companiesView, /<CompanyCreateModal/)
  assert.match(dealModal, /size="2xl"[\s\S]*frappe\.client\.insert/)
  assert.match(contactModal, /size="2xl"[\s\S]*frappe\.client\.insert/)
  assert.match(companyModal, /size="2xl"[\s\S]*frappe\.client\.insert/)
  assert.match(timelinePanel, /flex-wrap/)
  assert.match(create, /frappe\.client\.insert/)
  assert.match(create, /call\('doublet_crm\.api\.contact_companies\.get_company_contacts',\s*\{\s*company,/)
  assert.match(create, /contactRequests\.isCurrent/)
  assert.match(create, /contactsError[\s\S]*Retry/)
  assert.match(create, /Object\.assign\(form, emptyDealForm\(\)\)/)
  assert.match(create, /contactsLoading \|\| Boolean\(contactsError\)/)
  assert.match(router, /path: '\/deals\/new'[\s\S]*name: 'DealCreate'/)
  assert.match(router, /path: '\/contacts\/new'[\s\S]*name: 'ContactCreate'/)
  assert.match(router, /path: '\/companies\/new'[\s\S]*name: 'CompanyCreate'/)
})
