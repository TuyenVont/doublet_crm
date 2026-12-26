<template>
  <section class="flex flex-col bg-surface-white">
    <LayoutHeader stack-on-mobile>
      <template #left-header>
        <h1 class="text-lg-medium text-ink-gray-9">{{ __('Email Inbox') }}</h1>
      </template>
      <template #right-header>
        <div class="flex flex-wrap gap-2">
          <Button :label="__('Settings')" :disabled="!settings" @click="action = 'settings'" />
          <Button v-if="settings?.accounts.some(a => a.enable_outgoing)" variant="solid" :label="__('New email')" @click="action = 'compose'" />
          <Button :label="__('Refresh')" :loading="listPending || threadPending" @click="refresh" />
        </div>
      </template>
    </LayoutHeader>

    <EmailActionDialog v-if="action && settings" :key="action + (activeThread || '')" :mode="action" :settings="settings" :thread="activeThread" @close="action = ''" @saved="actionSaved" />
    <p v-if="notice" role="status" class="px-4 py-2 text-sm text-ink-gray-7">{{ notice }}</p>
    <p v-if="settingsError" role="alert" class="px-4 py-2 text-sm text-red-700">{{ settingsError }}</p>
    <p v-if="listError" class="border-b border-red-100 bg-red-50 px-4 py-3 text-sm text-red-700" role="alert">
      {{ listError }}
    </p>
    <div class="flex min-h-0 flex-1 flex-col md:flex-row">
      <aside
        class="min-h-0 w-full shrink-0 flex-col border-outline-gray-2 md:w-80 md:max-w-[40%] md:border-r"
        :class="activeThread ? 'hidden md:flex' : 'flex'"
        :aria-label="__('Email threads')"
      >
        <form class="flex flex-col gap-2 border-b border-outline-gray-2 p-3" @submit.prevent="applyFilters">
          <input
            v-model="draftSearch" type="search" :placeholder="__('Search sender or subject')"
            :aria-label="__('Search email threads')"
            class="rounded-md border border-outline-gray-3 bg-surface-white px-3 py-2 text-sm"
            @search="!draftSearch && applyFilters()"
          />
          <div class="grid grid-cols-2 gap-2">
            <select
              v-model="status" :aria-label="__('Identity status')"
              class="dt-filter-select min-w-0 w-full truncate rounded-md border border-outline-gray-3 bg-surface-white py-2 pl-2.5 pr-7 text-sm"
              @change="applyFilters"
            >
              <option value="">{{ __('All') }}</option>
              <option value="Linked">{{ __('Linked') }}</option>
              <option value="Needs Review">{{ __('Needs Review') }}</option>
            </select>
            <select v-model="readStatus" :aria-label="__('Read status')" class="dt-filter-select min-w-0 w-full truncate rounded-md border border-outline-gray-3 bg-surface-white py-2 pl-2.5 pr-7 text-sm" @change="applyFilters">
              <option value="">{{ __('Any read status') }}</option>
              <option value="Unread">{{ __('Unread') }}</option>
              <option value="Read">{{ __('Read') }}</option>
            </select>
          </div>
          <div class="flex gap-2">
            <select v-model="slaStatus" :aria-label="__('SLA status')" class="dt-filter-select min-w-0 flex-1 truncate rounded-md border border-outline-gray-3 bg-surface-white py-2 pl-2.5 pr-7 text-sm" @change="applyFilters">
              <option value="">{{ __('All SLA') }}</option>
              <option value="at_risk">{{ __('At risk (Warning & Breached)') }}</option>
              <option value="breached">{{ __('SLA Breached') }}</option>
              <option value="warning">{{ __('SLA Warning') }}</option>
              <option value="on_track">{{ __('On track') }}</option>
            </select>
            <Button type="submit" :label="__('Search')" />
          </div>
          <div v-if="slaSummary.breached > 0 || slaSummary.warning > 0" class="flex flex-wrap gap-1.5">
            <button
              v-if="slaSummary.breached > 0"
              type="button"
              class="rounded-full border px-2.5 py-0.5 text-xs font-medium tabular-nums"
              :class="slaStatus === 'breached' ? 'border-red-600 bg-red-600 text-white' : 'border-red-200 bg-red-50 text-red-700'"
              :aria-pressed="slaStatus === 'breached'"
              @click="slaStatus = slaStatus === 'breached' ? '' : 'breached'; applyFilters()"
            >
              {{ __('Breached: {0}', [slaSummary.breached]) }}
            </button>
            <button
              v-if="slaSummary.warning > 0"
              type="button"
              class="rounded-full border px-2.5 py-0.5 text-xs font-medium tabular-nums"
              :class="slaStatus === 'warning' ? 'border-amber-600 bg-amber-600 text-white' : 'border-amber-200 bg-amber-50 text-amber-800'"
              :aria-pressed="slaStatus === 'warning'"
              @click="slaStatus = slaStatus === 'warning' ? '' : 'warning'; applyFilters()"
            >
              {{ __('Warning: {0}', [slaSummary.warning]) }}
            </button>
          </div>
        </form>

        <div class="min-h-0 flex-1 overflow-y-auto">
          <p v-if="listPending && !threads.length" class="p-4 text-sm text-ink-gray-5">{{ __('Loading email threads…') }}</p>
          <p v-else-if="!threads.length && !listError" class="p-4 text-sm text-ink-gray-5">{{ __('No email threads match these filters.') }}</p>
          <button
            v-for="item in threads" :key="item.name" type="button"
            class="block w-full border-b border-outline-gray-1 px-4 py-3 text-left hover:bg-surface-gray-1"
            :class="{ 'bg-surface-gray-2': activeThread === item.name }"
            :aria-pressed="activeThread === item.name" @click="select(item.name)"
          >
            <span class="block truncate text-sm" :class="{ 'font-semibold': item.unread }">{{ item.subject || __('(No subject)') }}</span>
            <span class="mt-1 block truncate text-xs text-ink-gray-6">{{ item.sender_full_name || item.sender }}</span>
            <span class="mt-1 flex flex-wrap items-center justify-between gap-1.5 text-xs text-ink-gray-5">
              <span>{{ timestamp(item.communication_date) }}</span>
              <span class="flex flex-wrap items-center gap-1">
                <span
                  v-if="slaBadgeMeta(item) && item.sla_status !== 'on_track'"
                  class="rounded-full px-2 py-0.5 font-medium tabular-nums"
                  :class="slaBadgeMeta(item).pillClass"
                >
                  {{ __(slaBadgeMeta(item).labelKey) }} · {{ slaBadgeMeta(item).isOverdue ? `+${slaBadgeMeta(item).duration}` : slaBadgeMeta(item).duration }}
                </span>
                <Badge v-if="item.unread" :label="__('Unread')" theme="blue" />
                <Badge v-if="item.identity_status === 'Needs Review'" :label="__('Needs Review')" theme="orange" />
              </span>
            </span>
          </button>
          <div v-if="nextList !== null" class="p-3">
            <Button :label="__('Load more')" :loading="listPending" @click="loadList(nextList)" />
          </div>
        </div>
      </aside>

      <div v-if="activeThread" class="flex min-h-0 min-w-0 flex-1 flex-col">
        <div class="flex flex-wrap items-start gap-3 border-b border-outline-gray-2 p-3">
          <Button class="md:hidden" :label="__('Back')" @click="select(null)" />
          <div v-if="thread" class="min-w-0 flex-1">
            <h2 class="break-words text-base font-semibold">{{ thread.subject || __('(No subject)') }}</h2>
            <div class="mt-1 flex flex-wrap items-center gap-2">
              <RouterLink v-if="recordLink" :to="recordLink" class="text-sm text-ink-blue-4 underline">
                {{ thread.reference_name }}
              </RouterLink>
              <Badge v-else-if="thread.identity_status === 'Needs Review'" :label="__('Needs Review')" theme="orange" />
              <span
                v-if="slaBadgeMeta(thread)"
                class="rounded-full px-2.5 py-0.5 text-xs font-medium tabular-nums"
                :class="slaBadgeMeta(thread).pillClass"
              >
                {{ __(slaBadgeMeta(thread).labelKey) }} ·
                {{ slaBadgeMeta(thread).isOverdue ? __('Overdue by {0}', [slaBadgeMeta(thread).duration]) : __('{0} left', [slaBadgeMeta(thread).duration]) }}
              </span>
            </div>
          </div>
          <Button v-if="thread?.can_link" :label="__('Link record')" @click="action = 'link'" />
          <Button v-if="thread" :disabled="readPending" :label="thread.unread ? __('Mark read') : __('Mark unread')" @click="updateRead(thread, thread.unread)" />
        </div>
        <p v-if="threadError" class="p-4 text-sm text-red-700" role="alert">{{ threadError }}</p>
        <p v-else-if="threadPending && !thread" class="p-4 text-sm text-ink-gray-5">{{ __('Loading messages…') }}</p>

        <div v-if="thread" class="min-h-0 flex-1 divide-y divide-outline-gray-2 overflow-y-auto">
          <div v-if="messages.length" class="flex flex-wrap items-center justify-between gap-2 bg-surface-gray-1/60 px-4 py-2">
            <div class="flex flex-wrap items-center gap-1.5" role="group" :aria-label="__('Filter messages')">
              <button
                v-for="option in messageFilterOptions"
                :key="option.value"
                type="button"
                class="min-h-[30px] rounded-md border px-2.5 py-1 text-xs font-medium transition-colors"
                :class="messageFilter === option.value
                  ? 'border-outline-gray-4 bg-surface-white text-ink-gray-9 shadow-sm'
                  : 'border-transparent text-ink-gray-6 hover:bg-surface-gray-2'"
                :aria-pressed="messageFilter === option.value"
                @click="messageFilter = option.value"
              >
                {{ __(option.label) }}
              </button>
            </div>
            <Button
              v-if="thread.can_note && composerMode !== 'note'"
              size="sm"
              variant="subtle"
              :label="__('Add internal note')"
              @click="openInternalNote"
            />
          </div>
          <div v-if="nextMessages !== null" class="p-3">
            <Button :label="__('Load older messages')" :loading="threadPending" @click="loadThread(nextMessages)" />
          </div>
          <p v-if="!visibleMessages.length && messages.length" class="p-4 text-center text-sm text-ink-gray-5">
            {{ __('No messages match this filter.') }}
          </p>
          <article
            v-for="message in visibleMessages"
            :key="message.name"
            class="space-y-2 p-4"
            :class="message.is_internal_note ? 'border-l-4 border-l-amber-400 bg-amber-50/80' : ''"
          >
            <div class="flex flex-wrap items-center justify-between gap-2">
              <div class="flex flex-wrap items-center gap-2">
                <Badge v-if="message.is_internal_note" :label="__('Internal note')" theme="orange" />
                <Badge v-else :label="message.sent_or_received === 'Received' ? __('Received') : __('Outgoing')" />
                <Badge v-if="message.is_auto_reply" :label="__('Auto-reply')" theme="orange" />
                <Badge v-if="message.delivery_status" :label="__(message.delivery_status)" theme="gray" />
                <span class="text-xs text-ink-gray-5">{{ timestamp(message.communication_date) }}</span>
              </div>
              <Button
                v-if="!message.is_internal_note && thread.can_reply && message.reply_to"
                :label="__('Reply')" :disabled="sending" @click="startReply(message)"
              />
            </div>
            <p class="break-words text-sm text-ink-gray-7">
              {{ message.is_internal_note ? (message.sender_full_name || message.sender) : __('From {0}', [message.sender]) }}
            </p>
            <p v-if="!message.is_internal_note && message.recipients" class="break-words text-sm text-ink-gray-7">{{ __('To {0}', [message.recipients]) }}</p>
            <EmailContent :content="safeContent(message.content)" />
            <div v-if="message.attachments?.length" class="flex flex-wrap gap-2">
              <AttachmentItem
                v-for="attachment in message.attachments" :key="attachment.name"
                :label="attachment.file_name" :url="attachment.file_url"
              />
            </div>
          </article>
        </div>

        <form
          v-if="thread && ((thread.can_reply && replyTo) || (thread.can_note && composerMode === 'note'))"
          class="relative space-y-2 border-t border-outline-gray-2 p-3"
          :class="composerMode === 'note' ? 'bg-amber-50/70' : 'bg-surface-white'"
          @submit.prevent="sendReply"
        >
          <MentionAutocomplete
            v-if="composerMode === 'note'"
            ref="mentionRef"
            :users="mentionableUsers"
            :draft="body"
            :cursor-position="replyCursor"
            :is-composing="replyComposing"
            :disabled="sending"
            @select="applyMention"
          />
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div class="flex flex-wrap items-center gap-2">
              <div class="flex flex-wrap items-center gap-1.5" role="group" :aria-label="__('Composer mode')">
                <button
                  v-if="thread.can_reply && replyTo"
                  type="button"
                  class="min-h-[30px] rounded-md border px-2.5 py-1 text-xs font-medium transition-colors"
                  :class="composerMode === 'reply'
                    ? 'border-outline-gray-4 bg-surface-white text-ink-gray-9 shadow-sm'
                    : 'border-outline-gray-2 bg-surface-gray-1 text-ink-gray-7 hover:bg-surface-gray-2'"
                  :aria-pressed="composerMode === 'reply'"
                  @click="setComposerMode('reply')"
                >
                  {{ __('Reply to customer') }}
                </button>
                <button
                  v-if="thread.can_note"
                  type="button"
                  class="min-h-[30px] rounded-md border px-2.5 py-1 text-xs font-medium transition-colors"
                  :class="composerMode === 'note'
                    ? 'border-amber-400 bg-amber-100 text-amber-900 shadow-sm'
                    : 'border-outline-gray-2 bg-surface-gray-1 text-ink-gray-7 hover:border-amber-300 hover:bg-amber-50'"
                  :aria-pressed="composerMode === 'note'"
                  @click="setComposerMode('note')"
                >
                  {{ __('Internal note') }}
                </button>
              </div>
              <span
                v-if="composerMode === 'note'"
                class="rounded bg-amber-200/80 px-2 py-0.5 text-[11px] font-semibold text-amber-900"
              >
                {{ __('Internal note') }}
              </span>
              <label v-else class="block text-sm font-medium" for="inbox-email-reply">
                {{ __('Reply to {0}', [replyTo.reply_to]) }}
              </label>
            </div>
            <div v-if="composerMode === 'reply'" class="flex flex-wrap items-center gap-2">
              <EmailTemplatePicker
                body-only
                :reference-doctype="thread.reference_doctype || ''"
                :reference-name="thread.reference_name || ''"
                :current-body="body"
                :disabled="sending"
                @apply="applyEmailReplyTemplate"
              />
              <QuickReplyPicker
                ref="quickReplyRef"
                channel="Email"
                :reference-doctype="thread.reference_doctype || ''"
                :reference-name="thread.reference_name || ''"
                :draft="body"
                :cursor-position="replyCursor"
                :is-composing="replyComposing"
                :disabled="sending"
                @insert="insertQuickReply"
              />
            </div>
          </div>
          <label v-if="composerMode === 'note'" class="sr-only" for="inbox-email-reply">
            {{ __('Internal note') }}
          </label>
          <textarea
            id="inbox-email-reply" ref="replyInputRef" v-model="body" rows="3" maxlength="10000" required :disabled="sending"
            class="block w-full rounded-md border px-3 py-2 text-sm"
            :class="composerMode === 'note' ? 'border-amber-300 bg-amber-50/40' : 'border-outline-gray-3 bg-surface-white'"
            :placeholder="composerMode === 'note' ? __('Write an internal note… Type @ to mention a teammate') : ''"
            @input="syncReplyCursor"
            @click="syncReplyCursor"
            @keyup="syncReplyCursor"
            @compositionstart="replyComposing = true"
            @compositionend="onReplyCompositionEnd"
            @keydown="onReplyKeydown"
          />
          <p v-if="replyError" class="text-sm text-red-700" role="alert">{{ replyError }}</p>
          <div class="flex flex-wrap items-center justify-between gap-2">
            <p v-if="composerMode === 'note'" class="text-xs text-amber-900">
              {{ __('Internal notes are never sent to the customer.') }}
            </p>
            <span v-else />
            <div class="flex justify-end gap-2">
              <Button :label="__('Cancel')" :disabled="sending" @click="clearReply" />
              <Button
                type="submit"
                variant="solid"
                :label="composerMode === 'note' ? __('Save internal note') : __('Send reply')"
                :loading="sending"
                :disabled="!body.trim()"
              />
            </div>
          </div>
        </form>
      </div>
      <p v-else class="hidden flex-1 place-content-center text-center text-sm text-ink-gray-5 md:grid">
        {{ __('Select an email thread to view its messages.') }}
      </p>
    </div>
  </section>
</template>

<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { Badge, Button, call } from 'frappe-ui'
import DOMPurify from 'dompurify'
import EmailContent from '@/components/Activities/EmailContent.vue'
import AttachmentItem from '@/components/AttachmentItem.vue'
import EmailActionDialog from '@/components/Email/EmailActionDialog.vue'
import MentionAutocomplete from '@/components/ContactCenter/MentionAutocomplete.vue'
import EmailTemplatePicker from '@/components/Templates/EmailTemplatePicker.vue'
import QuickReplyPicker from '@/components/Templates/QuickReplyPicker.vue'
import { filterThreadMessages } from '@/utils/internalNotes'
import { insertTextAtCursor } from '@/utils/messageTemplates'
import { slaBadgeMeta } from '@/utils/contactCenterQueueSla'
import { emailRequestId } from '@/utils/emailInbox'
import LayoutHeader from '@/components/LayoutHeader.vue'

const api = 'doublet_crm.email_inbox'
const route = useRoute()
const router = useRouter()
const activeThread = computed(() => typeof route.query.thread === 'string' ? route.query.thread : null)
const threads = ref([])
const thread = ref(null)
const messages = ref([])
const draftSearch = ref(route.query.q || '')
const status = ref(route.query.status || '')
const readStatus = ref(route.query.read || '')
const slaStatus = ref(route.query.sla || '')
const slaSummary = ref({ on_track: 0, warning: 0, breached: 0, at_risk: 0 })
const settings = ref(null)
const settingsError = ref('')
const action = ref('')
const notice = ref('')
const readPending = ref(false)
const nextList = ref(null)
const nextMessages = ref(null)
const listPending = ref(false)
const threadPending = ref(false)
const listError = ref('')
const threadError = ref('')
const replyError = ref('')
const replyTo = ref(null)
const body = ref('')
const sending = ref(false)
const replyInputRef = ref(null)
const quickReplyRef = ref(null)
const mentionRef = ref(null)
const composerMode = ref('reply')
const messageFilter = ref('all')
const mentionableUsers = ref([])
const replyCursor = ref(0)
const replyComposing = ref(false)
let listRequest = 0
let threadRequest = 0
let search = ''
let replyRequestId = null

const messageFilterOptions = [
  { value: 'all', label: 'All' },
  { value: 'customer', label: 'Customer messages' },
  { value: 'notes', label: 'Internal notes' },
]

const visibleMessages = computed(() => filterThreadMessages(messages.value, messageFilter.value))

async function loadMentionableUsers() {
  if (mentionableUsers.value.length) return
  try {
    const rows = await call('doublet_crm.api.contact_center.list_mentionable_users')
    if (Array.isArray(rows)) mentionableUsers.value = rows
  } catch {
    // Non-fatal: mention autocomplete stays empty if user list fails.
  }
}

function setComposerMode(mode) {
  composerMode.value = mode
  replyError.value = ''
  if (mode === 'note') loadMentionableUsers()
}

function openInternalNote() {
  setComposerMode('note')
  nextTick(() => replyInputRef.value?.focus())
}

const recordRoutes = {
  'DoubleT Lead': ['LeadDetail', 'leadId'],
  'DoubleT Deal': ['DealDetail', 'dealId'],
  'DoubleT Contact': ['ContactDetail', 'contactId'],
  'DoubleT Quotation': ['QuotationDetail', 'quotationId'],
}
const recordLink = computed(() => {
  const target = thread.value
  const destination = recordRoutes[target?.reference_doctype]
  return destination && target.reference_name ? {
    name: destination[0], params: { [destination[1]]: target.reference_name },
  } : null
})

function safeContent(content) {
  return DOMPurify.sanitize(content || '', {
    USE_PROFILES: { html: true },
    FORBID_TAGS: ['img', 'iframe', 'style', 'form', 'video', 'audio', 'source', 'link'],
    FORBID_ATTR: ['style', 'background', 'srcset'],
  })
}

function timestamp(value) {
  if (!value) return ''
  const raw = String(value).trim()
  const match = /^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2}))?/.exec(raw)
  if (match) {
    const datePart = `${match[3]}/${match[2]}/${match[1]}`
    return match[4] && match[5] ? `${datePart} ${match[4]}:${match[5]}` : datePart
  }
  const time = new Date(raw.replace(' ', 'T'))
  if (Number.isNaN(time.valueOf())) return ''
  const dd = String(time.getDate()).padStart(2, '0')
  const mm = String(time.getMonth() + 1).padStart(2, '0')
  const yyyy = time.getFullYear()
  const hh = String(time.getHours()).padStart(2, '0')
  const min = String(time.getMinutes()).padStart(2, '0')
  return `${dd}/${mm}/${yyyy} ${hh}:${min}`
}

async function loadList(offset = 0) {
  const request = ++listRequest
  if (!offset) search = draftSearch.value.trim()
  listPending.value = true
  listError.value = ''
  try {
    const result = await call(`${api}.list_threads`, {
      search, status: status.value, read_status: readStatus.value, sla_status: slaStatus.value, offset,
    })
    if (request !== listRequest) return
    threads.value = offset ? [...threads.value, ...result.items] : result.items
    nextList.value = result.next_offset
    slaSummary.value = result.sla_summary || { on_track: 0, warning: 0, breached: 0, at_risk: 0 }
  } catch (error) {
    if (request !== listRequest) return
    threads.value = []
    nextList.value = null
    listError.value = error.messages?.[0] || __('Unable to load email threads.')
  } finally {
    if (request === listRequest) listPending.value = false
  }
}

function applyFilters() {
  const query = { ...route.query }
  for (const [key, value] of Object.entries({
    q: draftSearch.value.trim(), status: status.value, read: readStatus.value, sla: slaStatus.value,
  })) {
    if (value) query[key] = value
    else delete query[key]
  }
  router.replace({ name: 'Inbox', query })
  loadList()
}

async function loadSettings() {
  settingsError.value = ''
  try {
    settings.value = await call(api + '.mailbox_settings')
  } catch (error) {
    settings.value = null
    settingsError.value = error.messages?.[0] || __('Unable to load mailbox settings.')
  }
}

function actionSaved(name) {
  notice.value = action.value === 'compose' ? __('Email queued.') : __('Thread linked.')
  action.value = ''
  if (name === activeThread.value) loadThread()
  else select(name)
  loadList()
}

async function updateRead(detail, read) {
  readPending.value = true
  try {
    await call(api + '.set_read', { thread: detail.name, communication: detail.receipt_message, read: Number(read) })
    if (thread.value?.receipt_message === detail.receipt_message) {
      thread.value.unread = !read
      if (!read) select(null)
    }
    await loadList()
  } catch (error) {
    if (activeThread.value === detail.name) threadError.value = error.messages?.[0] || __('Unable to change read status.')
  } finally {
    readPending.value = false
  }
}

function select(name) {
  const query = { ...route.query }
  if (name) query.thread = name
  else delete query.thread
  router.replace({ name: 'Inbox', query })
}

async function loadThread(offset = 0, markRead = false) {
  const request = ++threadRequest
  const name = activeThread.value
  if (!name) return
  threadPending.value = true
  threadError.value = ''
  try {
    const result = await call(`${api}.get_thread`, { thread: name, offset })
    if (request !== threadRequest) return
    thread.value = result
    messages.value = offset ? [
      ...result.messages.filter((item) => !messages.value.some((previous) => previous.name === item.name)),
      ...messages.value,
    ] : result.messages
    nextMessages.value = result.next_offset
    if (markRead && result.unread) await updateRead(result, true)
  } catch (error) {
    if (request !== threadRequest) return
    thread.value = null
    messages.value = []
    threadError.value = error.messages?.[0] || __('Unable to open this email thread.')
  } finally {
    if (request === threadRequest) threadPending.value = false
  }
}

function refresh() {
  loadSettings()
  loadList()
  if (activeThread.value) loadThread()
}

function syncReplyCursor() {
  replyCursor.value = replyInputRef.value?.selectionStart ?? body.value.length
}

function onReplyCompositionEnd() {
  replyComposing.value = false
  syncReplyCursor()
}

function onReplyKeydown(event) {
  if (composerMode.value === 'note' && mentionRef.value?.handleComposerKeydown(event)) return
  if (composerMode.value === 'reply' && quickReplyRef.value?.handleComposerKeydown(event)) return
}

function applyMention({ text, cursor }) {
  body.value = text
  replyCursor.value = cursor
  nextTick(() => {
    const el = replyInputRef.value
    if (el) {
      el.focus()
      el.setSelectionRange(cursor, cursor)
    }
  })
}

function applyEmailReplyTemplate(result) {
  body.value = result.body
  nextTick(() => {
    replyCursor.value = body.value.length
    replyInputRef.value?.focus()
  })
}

function insertQuickReply({ content, replaceRange }) {
  const cursor = replyInputRef.value?.selectionStart ?? replyCursor.value
  const updated = insertTextAtCursor(body.value, cursor, content, replaceRange)
  body.value = updated.text
  replyCursor.value = updated.cursor
  nextTick(() => {
    const el = replyInputRef.value
    if (el) {
      el.focus()
      el.setSelectionRange(updated.cursor, updated.cursor)
    }
  })
}

function clearReply() {
  replyTo.value = null
  body.value = ''
  replyError.value = ''
  replyRequestId = null
  composerMode.value = 'reply'
}

function startReply(message) {
  if (replyTo.value?.name === message.name && composerMode.value === 'reply') return
  clearReply()
  replyTo.value = message
  composerMode.value = 'reply'
}

async function sendReply() {
  const isNote = composerMode.value === 'note'
  if (sending.value || !body.value.trim()) return
  if (isNote && !thread.value?.can_note) return
  if (!isNote && (!thread.value?.can_reply || !replyTo.value)) return
  const name = activeThread.value
  replyRequestId ||= emailRequestId()
  sending.value = true
  replyError.value = ''
  try {
    if (isNote) {
      await call('doublet_crm.api.contact_center.save_internal_note', {
        channel: 'email',
        target_id: name,
        content: body.value,
        request_id: replyRequestId,
      })
      if (name === activeThread.value) {
        clearReply()
        notice.value = __('Internal note saved.')
        await loadThread()
      }
    } else {
      const message = replyTo.value.name
      await call(`${api}.reply`, {
        thread: name, communication: message, body: body.value, request_id: replyRequestId,
      })
      if (name === activeThread.value) {
        clearReply()
        notice.value = __('Reply queued.')
        await loadThread()
      }
      await loadList()
    }
  } catch (error) {
    if (name === activeThread.value) {
      replyError.value = error.messages?.[0] || (isNote ? __('Unable to save internal note.') : __('Unable to send the reply.'))
    }
  } finally {
    sending.value = false
  }
}

watch(activeThread, () => {
  ++threadRequest
  threadPending.value = false
  thread.value = null
  messages.value = []
  nextMessages.value = null
  threadError.value = ''
  messageFilter.value = 'all'
  clearReply()
  action.value = ''
  if (activeThread.value) loadThread(0, true)
}, { immediate: true })

onMounted(() => {
  loadSettings()
  loadList()
})
</script>
