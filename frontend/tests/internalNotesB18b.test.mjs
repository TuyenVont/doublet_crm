import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import test from 'node:test'

import {
  applyMentionSelection,
  filterMentionUsers,
  filterThreadMessages,
  findMentionQuery,
} from '../src/utils/internalNotes.js'
import { loadZaloHistory } from '../src/utils/zaloInbox.js'
import { REPORT_SECTIONS } from '../src/utils/reports.js'

const ROOT = path.resolve(import.meta.dirname, '..')

test('filterThreadMessages filters all, customer, and internal notes', () => {
  const rows = [
    { name: 'm1', is_internal_note: 0 },
    { name: 'm2', is_internal_note: 1 },
    { name: 'm3', is_internal_note: false },
  ]
  assert.equal(filterThreadMessages(rows, 'all').length, 3)
  assert.deepEqual(filterThreadMessages(rows, 'customer').map((r) => r.name), ['m1', 'm3'])
  assert.deepEqual(filterThreadMessages(rows, 'notes').map((r) => r.name), ['m2'])
})

test('findMentionQuery, filterMentionUsers, and applyMentionSelection handle @mentions cleanly', () => {
  const draft = 'Check this @sal'
  const range = findMentionQuery(draft, draft.length)
  assert.deepEqual(range, { query: 'sal', start: 11, end: 15 })

  const users = [
    { name: 'calls-demo-sales1@example.com', full_name: 'Sales One' },
    { name: 'calls-demo-manager@example.com', full_name: 'Demo Manager' },
  ]
  const matched = filterMentionUsers(users, range.query)
  assert.equal(matched.length, 1)
  assert.equal(matched[0].name, 'calls-demo-sales1@example.com')

  const applied = applyMentionSelection(draft, range, matched[0])
  assert.equal(applied.text, 'Check this @calls-demo-sales1@example.com ')
  assert.equal(applied.cursor, applied.text.length)

  // Email-like token without leading whitespace should not trigger mention
  assert.equal(findMentionQuery('user@example', 12), null)
})

test('REPORT_SECTIONS includes contact-center-frt-csat', () => {
  const found = REPORT_SECTIONS.find((s) => s.key === 'contact-center-frt-csat')
  assert.ok(found)
  assert.equal(found.name, 'ContactCenterFrtCsatReport')
})

test('B18b Vue components declare refs before immediate watchers (no TDZ)', () => {
  const zaloThread = fs.readFileSync(path.join(ROOT, 'src/components/Zalo/ZaloConversationThread.vue'), 'utf8')
  const emailInbox = fs.readFileSync(path.join(ROOT, 'src/components/Email/EmailInbox.vue'), 'utf8')
  const report = fs.readFileSync(path.join(ROOT, 'src/components/Reports/ContactCenterFrtCsatReport.vue'), 'utf8')

  assert.ok(zaloThread.indexOf('const composerMode = ref') < zaloThread.indexOf('watch([conversationName, contextKey]'))
  assert.ok(emailInbox.indexOf('const composerMode = ref') < emailInbox.indexOf('watch(activeThread,'))
  assert.ok(report.indexOf('const filters = reactive') < report.indexOf('onMounted(loadReport)'))
})

test('loadZaloHistory preserves can_note and Zalo/Email templates include both Reply and Internal note toggles', async () => {
  const history = await loadZaloHistory(async () => ({
    messages: [{ name: 'm1' }],
    has_more: false,
    can_reply: true,
    can_note: true,
  }))
  assert.equal(history.can_reply, true)
  assert.equal(history.can_note, true)

  const zaloInbox = fs.readFileSync(path.join(ROOT, 'src/pages/ZaloInbox.vue'), 'utf8')
  const zaloThread = fs.readFileSync(path.join(ROOT, 'src/components/Zalo/ZaloConversationThread.vue'), 'utf8')
  const emailInbox = fs.readFileSync(path.join(ROOT, 'src/components/Email/EmailInbox.vue'), 'utf8')

  assert.ok(zaloInbox.includes('<ZaloConversationThread'))
  assert.ok(zaloThread.includes("__('Reply to customer')"))
  assert.ok(zaloThread.includes("__('Internal note')"))
  assert.ok(zaloThread.includes('border-amber-400 bg-amber-100 text-amber-900'))
  assert.ok(emailInbox.includes("__('Reply to customer')"))
  assert.ok(emailInbox.includes("__('Internal note')"))
  assert.ok(emailInbox.includes('border-amber-400 bg-amber-100 text-amber-900'))
})

test('MentionAutocomplete uses solid white background, z-50, and sits above composer toggles', () => {
  const mention = fs.readFileSync(path.join(ROOT, 'src/components/ContactCenter/MentionAutocomplete.vue'), 'utf8')
  const zaloThread = fs.readFileSync(path.join(ROOT, 'src/components/Zalo/ZaloConversationThread.vue'), 'utf8')
  const emailInbox = fs.readFileSync(path.join(ROOT, 'src/components/Email/EmailInbox.vue'), 'utf8')

  assert.ok(mention.includes('bg-white'))
  assert.ok(mention.includes('background-color: #ffffff;'))
  assert.ok(mention.includes('z-50'))
  assert.ok(mention.includes('bottom-full'))
  assert.ok(zaloThread.indexOf('<MentionAutocomplete') < zaloThread.indexOf("__('Reply to customer')"))
  assert.ok(emailInbox.indexOf('<MentionAutocomplete') < emailInbox.indexOf("__('Reply to customer')"))
})
