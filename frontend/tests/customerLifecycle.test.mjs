import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import test from 'node:test'
import { isRecordPermissionError, recordErrorText } from '../src/utils/recordErrors.js'
import { selectZaloRecordConversation } from '../src/utils/zaloInbox.js'

const root = new URL('../src/', import.meta.url)

async function source(path) {
  return readFile(new URL(path, root), 'utf8')
}

test('standalone Lead detail does not depend on an unprovided session injection', async () => {
  const emailEditor = await source('components/EmailEditor.vue')

  assert.match(emailEditor, /import \{ sessionStore \} from '@\/stores\/session'/)
  assert.match(emailEditor, /const \{ user: sessionUser \} = sessionStore\(\)/)
  assert.doesNotMatch(emailEditor, /inject\(['"]session['"]\)/)
})

test('Lead conversion lets the user defer Deal creation', async () => {
  const modal = await source('components/Modals/DoubleTConvertToDealModal.vue')

  assert.match(modal, /<Switch v-model="createDeal"/)
  assert.match(modal, /<div v-if="createDeal">/)
  assert.match(modal, /create_deal:\s*createDeal\.value\s*\? 1\s*: 0/)
  assert.match(modal, /createDeal\.value && !dealTitle\.value\?\.trim\(\)/)
  assert.match(modal, /createDeal\.value && !stage\.value/)
})

test('Lead conversion does not infer Company uniqueness from the 200-row option list', async () => {
  const modal = await source('components/Modals/DoubleTConvertToDealModal.vue')

  assert.match(modal, /limit_page_length: 200/)
  assert.match(modal, /doublet_lead\.resolve_company_default/)
  assert.match(modal, /companyDefault\.value\.status === 'unique'/)
  assert.match(modal, /companyDefault\.value\.status !== 'missing'[\s\S]*existingCompany\.value = ''/)
  assert.doesNotMatch(modal, /companies\.value\.(find|filter)\(/)
})

test('converted Lead exposes Contact, Company, and Deal navigation independently', async () => {
  const leadPage = await source('pages/FrappeLead.vue')

  assert.match(leadPage, /name: 'ContactDetail'/)
  assert.match(leadPage, /name: 'CompanyDetail'/)
  assert.match(leadPage, /name: 'DealDetail'/)
  assert.match(leadPage, /v-if="doc\.converted_contact"/)
  assert.match(leadPage, /v-if="doc\.converted_company"/)
  assert.match(leadPage, /v-if="doc\.converted_deal"/)
})

test('converted status remains visible and immutable in the Lead data panel', async () => {
  const panel = await source('components/Lead/DoubleTLeadDataPanel.vue')
  const editableBlock = panel.match(/const editableStatuses = \[([\s\S]*?)\n\]/)?.[1] || ''

  assert.match(panel, /isConverted\.value[\s\S]*\[\.\.\.editableStatuses, 'CONVERTED'\][\s\S]*:\s*editableStatuses/)
  assert.match(panel, /:disabled="isConverted"/)
  assert.doesNotMatch(editableBlock, /'CONVERTED'/)
})

test('Contact related panel lists every permission-scoped converted source Lead', async () => {
  const panel = await source('components/Contact/DoubleTContactInfoPanel.vue')

  assert.match(panel, /v-for="lead in sourceLeads"/)
  assert.match(panel, /doublet_lead\.get_converted_source_leads/)
  assert.match(panel, /frappeRequest\(\{[\s\S]*method: 'GET'/)
  assert.match(panel, /v-if="!sourceLeadsError"/)
  assert.match(panel, /Unable to load Source Leads/)
  assert.doesNotMatch(panel, /limit_page_length:\s*1/)
})

test('Lead access denial suppresses only the duplicate permission toast', async () => {
  const leadPage = await source('pages/FrappeLead.vue')
  const documentData = await source('data/document.js')

  assert.match(leadPage, /suppressPermissionErrorToast: true/)
  assert.match(documentData, /err\.exc_type === 'PermissionError'[\s\S]*!suppressPermissionErrorToast/)
  assert.match(documentData, /err\.exc_type === 'DoesNotExistError'[\s\S]*toast\.error/)
})

test('conversion Deal suggestion distinguishes Company contacts and remains editable', async () => {
  const modal = await source('components/Modals/DoubleTConvertToDealModal.vue')

  assert.match(modal, /customerParts\.join\(' - '\)/)
  assert.match(modal, /v-model="dealTitle"/)
})

test('Contact defaults to Activity unless a Zalo context or deep link is present', async () => {
  const page = await source('pages/ContactDetailView.vue')

  assert.match(page, /fromZalo/)
  assert.match(page, /\? 'Zalo OA'\s*:\s*'Activity'/)
  assert.match(page, /decodeURIComponent\(route\.hash/)
})

test('record Zalo tab reuses Inbox actions and Accept bypasses the dialog', async () => {
  const recordChat = await source('components/Zalo/ZaloRecordChat.vue')
  const actions = await source('components/Zalo/ZaloConversationActions.vue')

  assert.match(recordChat, /<ZaloConversationActions/)
  assert.match(recordChat, /@changed="retry"/)
  assert.match(recordChat, /useZaloRealtime\(refreshConversation\)/)
  assert.match(actions, /if \(value === 'Accept'\)[\s\S]*await save\(\)/)
  assert.match(actions, /!\['Create Lead', 'Accept'\]\.includes\(action\)/)
})

test('CRM record load errors share plain-text permission and retry states', async () => {
  const component = await source('components/RecordLoadError.vue')
  const utility = await source('utils/recordErrors.js')
  const pages = await Promise.all([
    source('pages/FrappeLead.vue'),
    source('pages/ContactDetailView.vue'),
    source('pages/DoubleTEntityDetail.vue'),
    source('pages/DealDetailView.vue'),
  ])

  assert.match(component, /Back to list/)
  assert.match(component, /v-if="!state\.permission"/)
  assert.doesNotMatch(component, /v-html/)
  assert.match(utility, /Access denied/)
  for (const page of pages) assert.match(page, /RecordLoadError/)
})

test('record errors classify permission failures without rendering server HTML', () => {
  assert.equal(isRecordPermissionError({ exc_type: 'PermissionError' }), true)
  assert.equal(isRecordPermissionError({ message: 'Network unavailable' }), false)
  assert.equal(
    recordErrorText({ message: '<strong>Not permitted</strong>&nbsp;to open' }),
    'Not permitted to open',
  )
})

test('record errors safely normalize array, JSON string, object, and missing payloads', () => {
  assert.equal(recordErrorText({ messages: ['First', { message: 'Second' }] }), 'First; Second')
  assert.equal(recordErrorText({ messages: '["First", {"message":"Second"}]' }), 'First; Second')
  assert.equal(recordErrorText({ _server_messages: { message: 'Server object' } }), 'Server object')
  assert.equal(recordErrorText(undefined), '')
  assert.equal(
    isRecordPermissionError({ _server_messages: '{"exc_type":"PermissionError"}' }),
    true,
  )
  assert.equal(isRecordPermissionError({ messages: '{"message":"Network unavailable"}' }), false)
})

test('record Zalo selector honors an allowed deep link and never falls back when denied', () => {
  const rows = [{ name: 'CONV-A' }, { name: 'CONV-B' }]

  assert.deepEqual(
    selectZaloRecordConversation(rows, 'CONV-B', 'CONV-A'),
    { selectedName: 'CONV-B', requestedUnavailable: false },
  )
  assert.deepEqual(
    selectZaloRecordConversation(rows, 'CONV-X', 'CONV-A'),
    { selectedName: '', requestedUnavailable: true },
  )
  assert.deepEqual(
    selectZaloRecordConversation(rows, '', 'CONV-B'),
    { selectedName: 'CONV-B', requestedUnavailable: false },
  )
})

test('Contact passes the Inbox conversation ID into its record chat', async () => {
  const contact = await source('pages/ContactDetailView.vue')
  const chat = await source('components/Zalo/ZaloRecordChat.vue')

  assert.match(contact, /:conversation-name="String\(route\.query\.conversation \|\| ''\)"/)
  assert.match(chat, /selection\.requestedUnavailable[\s\S]*conversations\.value = \[\]/)
})
