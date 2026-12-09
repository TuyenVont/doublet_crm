<template>
  <section class="flex min-h-0 flex-1 flex-col overflow-hidden bg-surface-white" :aria-label="__('Email History')">
    <!-- Top bar -->
    <div class="flex flex-wrap items-center justify-between gap-2 border-b border-outline-gray-2 px-4 py-3">
      <div class="min-w-0">
        <h2 class="text-sm font-semibold text-ink-gray-9">{{ __('Email Threads') }}</h2>
        <p class="mt-0.5 text-xs text-ink-gray-5">
          {{
            doctype === 'DoubleT Deal'
              ? __('Emails linked strictly to this Deal and its Quotations.')
              : __('Aggregated email threads across permitted customer records.')
          }}
        </p>
      </div>
      <div class="flex shrink-0 items-center gap-2">
        <RouterLink
          v-if="selectedThread"
          :to="{ name: 'Inbox', query: { channel: 'email', thread: selectedThread.name } }"
          class="inline-flex items-center gap-1 text-xs font-medium text-blue-600 hover:underline"
        >
          <span>{{ __('Open in Inbox') }}</span>
          <FeatherIcon name="arrow-up-right" class="size-3.5" aria-hidden="true" />
        </RouterLink>
        <Button variant="subtle" icon="refresh-cw" :label="__('Refresh')" :loading="loadingList" @click="loadThreads" />
      </div>
    </div>

    <!-- Restricted / Partial Error Banners -->
    <div
      v-if="hasRestrictedScopes && !listError"
      role="status"
      class="mx-4 mt-3 flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50/70 px-3.5 py-2.5 text-xs text-amber-900"
    >
      <FeatherIcon name="shield" class="mt-0.5 size-4 shrink-0 text-amber-700" aria-hidden="true" />
      <span>{{ __('Some email threads or linked records are restricted based on your permissions.') }}</span>
    </div>

    <div
      v-if="hasPartialError && !listError"
      role="alert"
      class="mx-4 mt-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-red-200 bg-red-50/70 px-3.5 py-2.5 text-xs text-red-700"
    >
      <span>{{ __('Some linked email sources could not be loaded.') }}</span>
      <Button variant="subtle" :label="__('Retry')" @click="loadThreads" />
    </div>

    <!-- Loading / Error / Empty -->
    <div v-if="loadingList && !threads.length" class="flex flex-1 items-center justify-center p-6 text-sm text-ink-gray-5">
      {{ __('Loading email threads...') }}
    </div>
    <div v-else-if="listError" role="alert" class="m-4 rounded-xl border border-red-200 bg-red-50/70 p-4 text-sm text-red-700">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <span>{{ listError }}</span>
        <Button variant="subtle" :label="__('Retry')" @click="loadThreads" />
      </div>
    </div>
    <div v-else-if="!threads.length" class="flex flex-1 flex-col items-center justify-center p-8 text-center text-sm text-ink-gray-5">
      <FeatherIcon :name="hasRestrictedScopes ? 'lock' : 'mail'" class="size-8 text-ink-gray-4" aria-hidden="true" />
      <p class="mt-2 font-medium text-ink-gray-7">
        {{ hasRestrictedScopes ? __('No accessible email threads in your permission scope') : __('No email threads found') }}
      </p>
      <p class="mt-1 text-xs">
        {{
          hasRestrictedScopes
            ? __('Threads on restricted records or mailboxes are hidden rather than shown as empty.')
            : __('Incoming and outgoing emails linked to this scope will appear here.')
        }}
      </p>
    </div>

    <!-- Responsive Split: List + Thread Detail -->
    <div v-else class="mt-3 grid min-h-0 flex-1 grid-cols-1 border-t border-outline-gray-2 md:mt-0 md:border-t-0 md:grid-cols-[minmax(240px,320px)_minmax(0,1fr)]">
      <!-- Thread list (hidden on mobile when a thread is active) -->
      <div
        class="min-h-0 overflow-y-auto border-b border-outline-gray-2 md:border-b-0 md:border-r"
        :class="mobileShowDetail && selectedThread ? 'hidden md:block' : 'block'"
      >
        <ul class="divide-y divide-outline-gray-1">
          <li v-for="t in threads" :key="t.name">
            <button
              type="button"
              class="w-full px-4 py-3 text-left transition-colors hover:bg-surface-gray-1"
              :class="selectedThread?.name === t.name ? 'bg-surface-gray-1' : ''"
              @click="openThread(t)"
            >
              <div class="flex items-center justify-between gap-2">
                <span class="truncate text-xs font-medium text-ink-gray-6">{{ t.sender_full_name || t.sender || '—' }}</span>
                <time v-if="t.communication_date" class="shrink-0 text-[11px] tabular-nums text-ink-gray-5">
                  {{ formatDate(t.communication_date) }}
                </time>
              </div>
              <div class="mt-1 truncate text-sm font-medium text-ink-gray-9">
                {{ t.subject || __('(No subject)') }}
              </div>
              <div class="mt-1 flex flex-wrap items-center gap-1.5">
                <Badge v-if="t.identity_status" :label="__(t.identity_status)" variant="subtle" theme="blue" />
                <span v-if="t.reference_doctype && t.reference_doctype !== doctype" class="truncate rounded bg-surface-gray-2 px-1.5 py-0.5 text-[11px] text-ink-gray-6">
                  {{ t.reference_name }}
                </span>
              </div>
            </button>
          </li>
        </ul>
      </div>

      <!-- Thread detail -->
      <div
        class="flex min-h-0 flex-col overflow-hidden"
        :class="mobileShowDetail && selectedThread ? 'flex' : 'hidden md:flex'"
      >
        <div v-if="selectedThread" class="flex items-center gap-2 border-b border-outline-gray-2 px-4 py-2.5 md:hidden">
          <Button variant="ghost" icon="chevron-left" :label="__('Back to threads')" @click="mobileShowDetail = false" />
        </div>

        <div v-if="loadingThread" class="flex flex-1 items-center justify-center p-6 text-sm text-ink-gray-5">
          {{ __('Loading messages...') }}
        </div>
        <div v-else-if="threadError" role="alert" class="m-4 rounded-xl border border-red-200 bg-red-50/70 p-4 text-sm text-red-700">
          {{ threadError }}
        </div>
        <div v-else-if="threadDetail" class="min-h-0 flex-1 space-y-4 overflow-y-auto p-4">
          <div class="border-b border-outline-gray-2 pb-3">
            <h3 class="break-words text-base font-semibold text-ink-gray-9">{{ threadDetail.subject || __('(No subject)') }}</h3>
            <p class="mt-1 text-xs text-ink-gray-5">
              {{ threadDetail.mailbox || '' }}
              <span v-if="threadDetail.reference_name"> · {{ threadDetail.reference_doctype }}: {{ threadDetail.reference_name }}</span>
            </p>
          </div>

          <article
            v-for="msg in messages"
            :key="msg.name"
            class="rounded-xl border border-outline-gray-2 bg-surface-white p-3.5"
          >
            <div class="flex flex-wrap items-start justify-between gap-2">
              <div class="min-w-0">
                <div class="flex flex-wrap items-center gap-1.5">
                  <Badge
                    :label="msg.sent_or_received === 'Received' ? __('Received') : __('Sent')"
                    variant="subtle"
                    :theme="msg.sent_or_received === 'Received' ? 'blue' : 'green'"
                  />
                  <Badge
                    v-if="msg.sent_or_received === 'Sent'"
                    :label="__(msg.delivery_status || 'Unknown')"
                    variant="subtle"
                    theme="gray"
                  />
                  <span class="truncate text-xs font-medium text-ink-gray-8">{{ msg.sender_full_name || msg.sender }}</span>
                </div>
                <div class="mt-1 text-xs text-ink-gray-5">{{ __('To') }}: {{ msg.recipients || '—' }}</div>
              </div>
              <time v-if="msg.communication_date" class="shrink-0 text-[11px] tabular-nums text-ink-gray-5">
                {{ formatDate(msg.communication_date) }}
              </time>
            </div>

            <div class="mt-3 rounded-lg border border-outline-gray-1 p-3 text-sm">
              <EmailContent :key="`${msg.name}:${msg.content}`" :content="msg.content || ''" />
            </div>

            <div v-if="msg.attachments?.length" class="mt-2 flex flex-wrap gap-2">
              <a
                v-for="att in msg.attachments"
                :key="att.name"
                :href="att.file_url"
                target="_blank"
                rel="noopener noreferrer"
                class="inline-flex items-center gap-1 rounded-md border border-outline-gray-2 px-2 py-1 text-xs text-ink-gray-7 hover:bg-surface-gray-1"
              >
                <FeatherIcon name="paperclip" class="size-3" aria-hidden="true" />
                <span class="max-w-[180px] truncate">{{ att.file_name }}</span>
              </a>
            </div>

            <div v-if="threadDetail.can_reply && msg.sent_or_received === 'Received' && msg.reply_to" class="mt-3 flex justify-end">
              <Button variant="subtle" :label="__('Reply')" @click="startReply(msg)" />
            </div>
          </article>

          <!-- Reply Box -->
          <form v-if="replyTarget" class="rounded-xl border border-outline-gray-2 bg-surface-gray-1/50 p-3.5" @submit.prevent="sendReply">
            <div class="mb-2 flex items-center justify-between gap-2 text-xs text-ink-gray-7">
              <span>{{ __('Reply to') }}: <strong>{{ replyTarget.reply_to }}</strong></span>
              <Button variant="ghost" :label="__('Cancel')" @click="replyTarget = null" />
            </div>
            <textarea
              v-model="replyBody"
              rows="3"
              class="w-full rounded-lg border border-outline-gray-2 bg-surface-white p-2.5 text-sm"
              :placeholder="__('Write your reply...')"
            />
            <p v-if="replyError" role="alert" class="mt-2 text-xs text-red-700">{{ replyError }}</p>
            <div class="mt-2 flex justify-end">
              <Button type="submit" variant="solid" :label="__('Send Reply')" :loading="sendingReply" />
            </div>
          </form>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { onBeforeUnmount, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { Badge, Button, FeatherIcon, call, toast } from 'frappe-ui'
import EmailContent from '@/components/Activities/EmailContent.vue'
import { formatDate } from '@/utils'
import { buildEmailScopesFromHistory, dedupeEmailThreads } from '@/utils/history'
import { isRecordPermissionError } from '@/utils/recordErrors'

const props = defineProps({
  doctype: { type: String, required: true },
  docname: { type: String, required: true },
})

const threads = ref([])
const loadingList = ref(false)
const listError = ref('')
const hasRestrictedScopes = ref(false)
const hasPartialError = ref(false)

const selectedThread = ref(null)
const threadDetail = ref(null)
const messages = ref([])
const loadingThread = ref(false)
const threadError = ref('')
const mobileShowDetail = ref(false)

const replyTarget = ref(null)
const replyBody = ref('')
const replyRequestId = ref('')
const sendingReply = ref(false)
const replyError = ref('')

let listVersion = 0
let threadVersion = 0

function formatError(e, fallback) {
  return e?.messages?.join?.('; ') || e?.message || fallback
}

async function loadThreads() {
  if (!props.doctype || !props.docname) return
  const req = ++listVersion
  loadingList.value = true
  listError.value = ''
  hasRestrictedScopes.value = false
  hasPartialError.value = false
  try {
    const summary = await call('doublet_crm.api.history.get_customer_history', {
      doctype: props.doctype,
      docname: props.docname,
    })
    if (req !== listVersion) return

    const emailPermAllowed = summary?.permissions?.emails !== false
    let restricted = !emailPermAllowed || (props.doctype === 'DoubleT Deal'
      ? summary?.permissions?.quotations === false
      : !summary?.complete)

    if (!emailPermAllowed) {
      hasRestrictedScopes.value = true
      threads.value = []
      selectedThread.value = null
      threadDetail.value = null
      messages.value = []
      return
    }

    const scopes = buildEmailScopesFromHistory(props.doctype, props.docname, summary)
    const settled = await Promise.allSettled(
      scopes.map((s) =>
        call('doublet_crm.email_inbox.list_threads', {
          reference_doctype: s.doctype,
          reference_name: s.name,
        }),
      ),
    )
    if (req !== listVersion) return

    const collected = []
    let succeededCount = 0
    let partialError = false
    let firstUnexpectedError = null

    for (const outcome of settled) {
      if (outcome.status === 'fulfilled') {
        succeededCount++
        collected.push(...(outcome.value?.items || []))
      } else if (isRecordPermissionError(outcome.reason)) {
        restricted = true
      } else {
        partialError = true
        if (!firstUnexpectedError) firstUnexpectedError = outcome.reason
      }
    }

    hasRestrictedScopes.value = restricted
    if (scopes.length > 0 && succeededCount === 0 && partialError && !restricted) {
      listError.value = formatError(firstUnexpectedError, __('Failed to load email threads'))
      threads.value = []
      selectedThread.value = null
      threadDetail.value = null
      messages.value = []
      return
    }
    hasPartialError.value = partialError

    const merged = dedupeEmailThreads(collected)
    merged.sort((a, b) => String(b.communication_date || '').localeCompare(String(a.communication_date || '')))
    threads.value = merged
    if (merged.length && (!selectedThread.value || !merged.some((t) => t.name === selectedThread.value.name))) {
      await openThread(merged[0], false)
    } else if (!merged.length) {
      selectedThread.value = null
      threadDetail.value = null
      messages.value = []
    }
  } catch (e) {
    if (req === listVersion) {
      if (isRecordPermissionError(e)) {
        hasRestrictedScopes.value = true
        threads.value = []
      } else {
        listError.value = formatError(e, __('Failed to load email threads'))
      }
    }
  } finally {
    if (req === listVersion) loadingList.value = false
  }
}

async function openThread(thread, openMobile = true) {
  if (!thread?.name) return
  selectedThread.value = thread
  if (openMobile) mobileShowDetail.value = true
  replyTarget.value = null
  replyBody.value = ''
  replyError.value = ''
  const req = ++threadVersion
  loadingThread.value = true
  threadError.value = ''
  try {
    const res = await call('doublet_crm.email_inbox.get_thread', { thread: thread.name, offset: 0 })
    if (req !== threadVersion) return
    threadDetail.value = res
    messages.value = res?.messages || []
  } catch (e) {
    if (req === threadVersion) {
      threadError.value = formatError(e, __('Failed to load email thread'))
    }
  } finally {
    if (req === threadVersion) loadingThread.value = false
  }
}

function startReply(msg) {
  replyTarget.value = msg
  replyBody.value = ''
  replyError.value = ''
  replyRequestId.value = globalThis.crypto?.randomUUID?.() || `${Date.now()}-${Math.random().toString(16).slice(2)}`
}

async function sendReply() {
  if (!replyTarget.value || !selectedThread.value) return
  if (!replyBody.value.trim()) {
    replyError.value = __('Reply cannot be empty')
    return
  }
  sendingReply.value = true
  replyError.value = ''
  try {
    await call('doublet_crm.email_inbox.reply', {
      thread: selectedThread.value.name,
      communication: replyTarget.value.name,
      body: replyBody.value,
      request_id: replyRequestId.value,
    })
    toast.success(__('Reply queued'))
    replyTarget.value = null
    replyBody.value = ''
    await openThread(selectedThread.value, mobileShowDetail.value)
  } catch (e) {
    replyError.value = formatError(e, __('Failed to send reply'))
  } finally {
    sendingReply.value = false
  }
}

watch(
  () => [props.doctype, props.docname],
  () => {
    threads.value = []
    selectedThread.value = null
    threadDetail.value = null
    messages.value = []
    hasRestrictedScopes.value = false
    hasPartialError.value = false
    mobileShowDetail.value = false
    loadThreads()
  },
  { immediate: true },
)

onBeforeUnmount(() => {
  listVersion++
  threadVersion++
})
</script>
