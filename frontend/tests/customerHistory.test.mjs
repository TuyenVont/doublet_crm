import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'

import {
  EMAIL_INBOX_DOCTYPES,
  SUPPORTED_HISTORY_DOCTYPES,
  buildEmailScopesFromHistory,
  dedupeEmailThreads,
  formatChannelPillCount,
  formatCountDisplay,
  formatCurrencyValue,
  getChannelMeta,
  resolveTimelineItemRoute,
} from '../src/utils/history.js'

const routerSource = readFileSync(new URL('../src/router.js', import.meta.url), 'utf8')
const declaredRouteNames = new Set(
  [...routerSource.matchAll(/name:\s*['"]([^'"]+)['"]/g)].map((m) => m[1]),
)

test('every route produced by resolveTimelineItemRoute exists in router.js', () => {
  const samples = [
    { channel: 'email', meta: { thread: 'COMM-001' } },
    { channel: 'zalo', source_name: 'CONV-1', meta: { conversation: 'CONV-1' } },
    { channel: 'sales', source_doctype: 'DoubleT Lead', source_name: 'LEAD-1' },
    { channel: 'sales', source_doctype: 'DoubleT Deal', source_name: 'DEAL-1' },
    { channel: 'sales', source_doctype: 'DoubleT Contact', source_name: 'CON-1' },
    { channel: 'sales', source_doctype: 'DoubleT Company', source_name: 'COMP-1' },
    { channel: 'sales', source_doctype: 'DoubleT Quotation', source_name: 'QTN-1' },
    { channel: 'sales', source_doctype: 'DoubleT Order', source_name: 'ORD-1' },
    { channel: 'call', source_doctype: 'DoubleT Call Log', source_name: 'CALL-1' },
    { channel: 'appointment', source_doctype: 'DoubleT Appointment', source_name: 'APT-1' },
    {
      channel: 'task',
      source_doctype: 'DoubleT Task',
      source_name: 'TSK-1',
      scope_doctype: 'DoubleT Deal',
      scope_name: 'DEAL-1',
    },
    {
      channel: 'note',
      source_doctype: 'DoubleT Note',
      source_name: 'NOTE-1',
      scope_doctype: 'DoubleT Lead',
      scope_name: 'LEAD-1',
    },
  ]

  for (const sample of samples) {
    const resolved = resolveTimelineItemRoute(sample, 'DoubleT Contact')
    assert.ok(resolved?.name, `Expected route for ${sample.channel}:${sample.source_doctype}`)
    assert.ok(
      declaredRouteNames.has(resolved.name),
      `Route "${resolved.name}" is not declared in frontend/src/router.js`,
    )
  }
})

test('resolveTimelineItemRoute maps email and zalo to Inbox deep links', () => {
  assert.deepEqual(
    resolveTimelineItemRoute({ channel: 'email', meta: { thread: 'COMM-001' } }),
    { name: 'Inbox', query: { channel: 'email', thread: 'COMM-001' } },
  )
  assert.deepEqual(
    resolveTimelineItemRoute({ channel: 'zalo', source_name: 'CONV-1', meta: { conversation: 'CONV-1' } }),
    { name: 'Inbox', query: { conversation: 'CONV-1' } },
  )
})

test('resolveTimelineItemRoute maps sales and activity records to exact detail routes', () => {
  assert.deepEqual(
    resolveTimelineItemRoute({ channel: 'sales', source_doctype: 'DoubleT Lead', source_name: 'LEAD-1' }),
    { name: 'LeadDetail', params: { leadId: 'LEAD-1' } },
  )
  assert.deepEqual(
    resolveTimelineItemRoute({ channel: 'sales', source_doctype: 'DoubleT Deal', source_name: 'DEAL-1' }),
    { name: 'DealDetail', params: { dealId: 'DEAL-1' } },
  )
  assert.deepEqual(
    resolveTimelineItemRoute({ channel: 'sales', source_doctype: 'DoubleT Quotation', source_name: 'QTN-1' }),
    { name: 'QuotationDetail', params: { quotationId: 'QTN-1' } },
  )
  assert.deepEqual(
    resolveTimelineItemRoute({ channel: 'sales', source_doctype: 'DoubleT Order', source_name: 'ORD-1' }),
    { name: 'OrderDetail', params: { orderId: 'ORD-1' } },
  )
  assert.deepEqual(
    resolveTimelineItemRoute({ channel: 'call', source_doctype: 'DoubleT Call Log', source_name: 'CALL-1' }),
    { name: 'CallDetail', params: { callId: 'CALL-1' }, query: { from: 'customer' } },
  )
  assert.deepEqual(
    resolveTimelineItemRoute({ channel: 'appointment', source_doctype: 'DoubleT Appointment', source_name: 'APT-1' }),
    { name: 'AppointmentDetail', params: { appointmentId: 'APT-1' } },
  )
})

test('resolveTimelineItemRoute falls back to scope_doctype/scope_name for Task and Note on Contact/Company', () => {
  const taskOnDeal = {
    channel: 'task',
    source_doctype: 'DoubleT Task',
    source_name: 'TSK-1',
    scope_doctype: 'DoubleT Deal',
    scope_name: 'DEAL-9',
  }
  const noteOnContact = {
    channel: 'note',
    source_doctype: 'DoubleT Note',
    source_name: 'NOTE-2',
    scope_doctype: 'DoubleT Contact',
    scope_name: 'CON-5',
  }

  assert.deepEqual(resolveTimelineItemRoute(taskOnDeal, 'DoubleT Contact'), {
    name: 'DealDetail',
    params: { dealId: 'DEAL-9' },
    query: { tab: 'Tasks' },
  })
  assert.deepEqual(resolveTimelineItemRoute(noteOnContact, 'DoubleT Company'), {
    name: 'ContactDetail',
    params: { contactId: 'CON-5' },
    query: { tab: 'Notes' },
  })
  // On Deal view itself, no redundant self-navigation link is emitted for Task/Note
  assert.equal(resolveTimelineItemRoute(taskOnDeal, 'DoubleT Deal'), null)
})

test('buildEmailScopesFromHistory includes Deal + Deal Quotations and isolates from Lead/Contact (B03-F01)', () => {
  const scopes = buildEmailScopesFromHistory('DoubleT Deal', 'DEAL-A', {
    source_leads: [{ name: 'LEAD-1' }],
    contacts: [{ name: 'CON-1' }],
    quotations: [{ name: 'QTN-A1' }, { name: 'QTN-A2' }],
  })
  assert.deepEqual(scopes, [
    { doctype: 'DoubleT Deal', name: 'DEAL-A' },
    { doctype: 'DoubleT Quotation', name: 'QTN-A1' },
    { doctype: 'DoubleT Quotation', name: 'QTN-A2' },
  ])
})

test('buildEmailScopesFromHistory includes Company Contacts and only 4 supported email DocTypes (B03-F02)', () => {
  const scopes = buildEmailScopesFromHistory('DoubleT Company', 'COMP-1', {
    contacts: [{ name: 'CON-1' }, { name: 'CON-2' }],
    source_leads: [{ name: 'LEAD-1' }],
    deals: [{ name: 'DEAL-1' }],
    quotations: [{ name: 'QTN-1' }],
    orders: [{ name: 'ORD-1' }],
  })
  assert.deepEqual(scopes, [
    { doctype: 'DoubleT Contact', name: 'CON-1' },
    { doctype: 'DoubleT Contact', name: 'CON-2' },
    { doctype: 'DoubleT Lead', name: 'LEAD-1' },
    { doctype: 'DoubleT Deal', name: 'DEAL-1' },
    { doctype: 'DoubleT Quotation', name: 'QTN-1' },
  ])
  for (const s of scopes) {
    assert.ok(EMAIL_INBOX_DOCTYPES.includes(s.doctype))
  }
})

test('formatChannelPillCount renders em-dash for restricted channels and supported DocTypes are exact (B03-F05)', () => {
  assert.deepEqual(SUPPORTED_HISTORY_DOCTYPES, [
    'DoubleT Contact',
    'DoubleT Company',
    'DoubleT Deal',
  ])
  assert.equal(formatChannelPillCount('email', {}, [], false), null)
  assert.equal(formatChannelPillCount('email', { email: 0, sales: 2 }, ['email', 'note'], true), '—')
  assert.equal(formatChannelPillCount('note', { sales: 2 }, ['email', 'note'], true), '—')
  assert.equal(formatChannelPillCount('sales', { sales: 2 }, ['email', 'note'], true), '2')
  assert.equal(formatChannelPillCount('call', { sales: 2 }, ['email', 'note'], true), '0')
  assert.equal(formatChannelPillCount('All', { sales: 2, call: 1 }, ['email'], true), '3')
})

test('dedupeEmailThreads preserves first occurrence and removes duplicates', () => {
  const result = dedupeEmailThreads([
    { name: 'COMM-1', subject: 'First' },
    { name: 'COMM-2', subject: 'Second' },
    { name: 'COMM-1', subject: 'Duplicate' },
    null,
  ])
  assert.equal(result.length, 2)
  assert.deepEqual(result.map((r) => r.name), ['COMM-1', 'COMM-2'])
})

test('formatCountDisplay distinguishes restricted/unknown from zero', () => {
  assert.equal(formatCountDisplay(null), '—')
  assert.equal(formatCountDisplay(undefined), '—')
  assert.equal(formatCountDisplay(0), '0')
  assert.equal(formatCountDisplay(3), '3')
})

test('getChannelMeta and formatCurrencyValue return valid outputs', () => {
  assert.equal(getChannelMeta('email').label, 'Email')
  assert.equal(getChannelMeta('unknown_channel').label, 'Note')
  assert.equal(formatCurrencyValue(null), '—')
  assert.match(formatCurrencyValue(1500, 'USD'), /1[.,]500/)
})
