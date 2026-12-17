<template>
  <div class="flex min-h-0 flex-1 flex-col">
    <div v-if="threadError" class="flex flex-wrap items-center gap-2 border-b border-outline-gray-2 px-4 py-2">
      <p class="flex-1 text-sm text-red-700" role="alert">{{ threadError }}</p>
      <Button :label="__('Retry')" :loading="threadPending" @click="loadThread()" />
    </div>
    <div
      ref="history"
      class="min-h-0 flex-1 overflow-y-auto bg-surface-gray-1 px-4 py-4 md:px-6"
      :aria-busy="threadPending"
    >
      <div v-if="moreMessages && !threadError" class="mb-4 text-center">
        <Button
          :label="__('Load older messages')"
          :loading="threadPending"
          :disabled="sending"
          @click="loadThread(true)"
        />
      </div>
      <div v-if="!threadError && messages.length" class="mb-3 flex flex-wrap items-center gap-1.5" role="group" :aria-label="__('Filter messages')">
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
      <p v-if="threadPending && !messages.length && !threadError" role="status" class="text-center text-sm text-ink-gray-5">
        {{ __('Loading messages…') }}
      </p>
      <p v-else-if="!threadError && !visibleMessages.length" class="text-center text-sm text-ink-gray-5">
        {{ messageFilter === 'all' ? __('No messages yet.') : __('No messages match this filter.') }}
      </p>
      <ol v-if="!threadError && visibleMessages.length" class="space-y-3" :aria-label="__('Message history')">
        <li
          v-for="message in visibleMessages"
          :key="message.name"
          class="w-fit max-w-[90%] rounded-xl border px-3 py-2 sm:max-w-[80%] lg:max-w-[70%]"
          :class="message.is_internal_note
            ? 'ml-auto border-amber-300 bg-amber-50'
            : (message.direction === 'outbound' ? 'ml-auto border-blue-200 bg-blue-50' : 'border-outline-gray-2 bg-white')"
        >
          <div v-if="message.is_internal_note" class="mb-1 flex flex-wrap items-center gap-1.5 text-xs">
            <span class="rounded bg-amber-200/80 px-1.5 py-0.5 font-semibold text-amber-900">
              {{ __('Internal note') }}
            </span>
            <span v-if="message.author_name || message.owner" class="font-medium text-amber-900">
              {{ message.author_name || message.owner }}
            </span>
          </div>
          <p class="whitespace-pre-wrap break-words text-sm [overflow-wrap:anywhere]">{{ message.content }}</p>
          <p class="mt-2 flex flex-wrap gap-x-2 text-xs text-ink-gray-5">
            <span v-if="!message.is_internal_note">{{ message.direction === 'outbound' ? __('Outbound') : __('Inbound') }}</span>
            <span>{{ message.sent_at }}</span>
            <span v-if="message.is_auto_reply" class="rounded bg-amber-100 px-1.5 py-0.5 font-medium text-amber-800">
              {{ __('Auto-reply') }}
            </span>
            <span v-if="message.is_simulated">
              {{ message.direction === 'outbound' ? __('Mock reply') : __('Mock inbound') }}
            </span>
          </p>
        </li>
      </ol>
    </div>

    <form
      v-if="(canReply || canNote) && !threadError"
      class="relative shrink-0 space-y-2 border-t border-outline-gray-2 p-3 sm:p-4"
      :class="composerMode === 'note' ? 'bg-amber-50/70' : 'bg-surface-white'"
      @submit.prevent="saveReply"
    >
      <MentionAutocomplete
        v-if="composerMode === 'note'"
        ref="mentionRef"
        :users="mentionableUsers"
        :draft="draft"
        :cursor-position="draftCursor"
        :is-composing="isComposing"
        :disabled="sending || threadPending"
        @select="applyMention"
      />
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div class="flex flex-wrap items-center gap-1.5" role="group" :aria-label="__('Composer mode')">
          <button
            v-if="canReply"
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
            v-if="canNote"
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
          <span
            v-if="composerMode === 'note'"
            class="rounded bg-amber-200/80 px-2 py-0.5 text-[11px] font-semibold text-amber-900"
          >
            {{ __('Internal note') }}
          </span>
        </div>
        <QuickReplyPicker
          v-if="composerMode === 'reply'"
          ref="quickReplyRef"
          channel="Zalo OA"
          reference-doctype="DoubleT Conversation"
          :reference-name="conversationName"
          :draft="draft"
          :cursor-position="draftCursor"
          :is-composing="isComposing"
          :disabled="sending || threadPending"
          @insert="insertQuickReply"
        />
      </div>
      <label :for="replyId" class="sr-only">
        {{ composerMode === 'note' ? __('Internal note') : __('Simulated reply') }}
      </label>
      <textarea
        :id="replyId"
        ref="composerRef"
        v-model="draft"
        rows="2"
        maxlength="10000"
        class="block w-full max-h-[25dvh] resize-y rounded-md border px-3 py-2 text-sm"
        :class="composerMode === 'note'
          ? 'border-amber-300 bg-amber-50/40 focus:border-amber-500'
          : 'border-outline-gray-3 bg-surface-white focus:border-outline-gray-5'"
        :placeholder="composerMode === 'note'
          ? __('Write an internal note… Type @ to mention a teammate')
          : __('Write a reply…')"
        @input="syncCursor"
        @click="syncCursor"
        @keyup="syncCursor"
        @compositionstart="isComposing = true"
        @compositionend="onCompositionEnd"
        @keydown="onComposerKeydown"
      />
      <div class="flex flex-wrap items-center justify-between gap-2">
        <p class="text-xs" :class="composerMode === 'note' ? 'text-amber-900' : 'text-ink-gray-5'">
          {{ composerMode === 'note'
            ? __('Internal notes are never sent to the customer.')
            : __('Saved to history as MOCK.') }}
        </p>
        <Button
          type="submit"
          variant="solid"
          :label="composerMode === 'note' ? __('Save internal note') : __('Save mock reply')"
          :loading="sending"
          :disabled="sending || threadPending || !draft.trim()"
        />
      </div>
      <p v-if="replyError" class="text-sm text-red-700" role="alert">{{ replyError }}</p>
    </form>
    <p v-else-if="!threadPending && !threadError" class="border-t border-outline-gray-2 p-4 text-sm text-ink-gray-5">
      {{ __('You can read this conversation, but you do not have permission to save replies.') }}
    </p>
  </div>
</template>

<script setup>
import { computed, nextTick, onScopeDispose, ref, watch } from 'vue'
import { Button, call } from 'frappe-ui'
import MentionAutocomplete from '@/components/ContactCenter/MentionAutocomplete.vue'
import QuickReplyPicker from '@/components/Templates/QuickReplyPicker.vue'
import { filterThreadMessages } from '@/utils/internalNotes'
import { insertTextAtCursor } from '@/utils/messageTemplates'
import { isZaloAccessError, loadZaloHistory, mergeZaloRows, newZaloRequestId } from '@/utils/zaloInbox'

const props = defineProps({
  conversation: { type: Object, required: true },
  messageMethod: { type: String, default: 'doublet_crm.zalo_inbox.get_messages' },
  replyMethod: { type: String, default: 'doublet_crm.zalo_inbox.save_mock_reply' },
  requestContext: { type: Object, default: () => ({}) },
})
const emit = defineEmits(['reply-saved', 'access-lost'])

const messages = ref([])
const history = ref(null)
const canReply = ref(false)
const canNote = ref(false)
const composerMode = ref('reply')
const messageFilter = ref('all')
const mentionableUsers = ref([])
const mentionRef = ref(null)
const moreMessages = ref(false)
const threadPending = ref(false)
const sending = ref(false)
const draft = ref('')
const composerRef = ref(null)
const quickReplyRef = ref(null)
const draftCursor = ref(0)
const threadError = ref('')
const replyError = ref('')
const isComposing = ref(false)
let currentLoad
let initialLoad
let replyRequest
let lastScrollTop

const messageFilterOptions = [
  { value: 'all', label: 'All' },
  { value: 'customer', label: 'Customer messages' },
  { value: 'notes', label: 'Internal notes' },
]

const conversationName = computed(() => props.conversation?.name || '')
const contextKey = computed(() => JSON.stringify(props.requestContext || {}))
const replyId = computed(() => `zalo-reply-${conversationName.value}`)
const visibleMessages = computed(() => filterThreadMessages(messages.value, messageFilter.value))

async function loadMentionableUsers() {
  if (mentionableUsers.value.length) return
  try {
    const rows = await call('doublet_crm.api.contact_center.list_mentionable_users')
    if (Array.isArray(rows)) mentionableUsers.value = rows
  } catch {
    // Non-fatal: mention autocomplete simply stays empty if user list fails to load.
  }
}

function setComposerMode(mode) {
  composerMode.value = mode
  replyError.value = ''
  if (mode === 'note') {
    loadMentionableUsers()
  }
}

function resetThread() {
  currentLoad = undefined
  messages.value = []
  canReply.value = false
  canNote.value = false
  composerMode.value = 'reply'
  messageFilter.value = 'all'
  moreMessages.value = false
  draft.value = ''
  replyRequest = undefined
  lastScrollTop = undefined
  isComposing.value = false
  threadError.value = ''
  replyError.value = ''
  threadPending.value = false
  sending.value = false
}

async function loadThread(prepend = false) {
  const conversation = conversationName.value
  if (!conversation) return
  if (currentLoad) {
    if (!prepend) currentLoad.refreshPending = true
    return currentLoad.promise
  }

  const load = { conversation, context: contextKey.value, refreshPending: false }
  currentLoad = load
  load.promise = runThreadLoad(load, prepend)
  return load.promise
}

function isCurrentLoad(load) {
  return currentLoad === load && load.conversation === conversationName.value && load.context === contextKey.value
}

async function runThreadLoad(load, prepend) {
  try {
    let result = await fetchThread(load, prepend)
    // A snapshot requested before an invalidation may not contain the new message.
    while (load.refreshPending && isCurrentLoad(load)) {
      load.refreshPending = false
      result = await fetchThread(load, false)
    }
    return result
  } finally {
    if (currentLoad === load) {
      currentLoad = undefined
      threadPending.value = false
    }
  }
}

async function fetchThread(load, prepend) {
  const { conversation } = load
  const requestContext = props.requestContext
  const fetchPage = before => call(props.messageMethod, { ...requestContext, conversation, before })
  const oldest = messages.value[0]?.name
  if (prepend && (!moreMessages.value || !oldest)) return
  threadPending.value = true
  try {
    const result = prepend ? await fetchPage(oldest) : await loadZaloHistory(fetchPage, oldest)
    if (!isCurrentLoad(load)) return
    const oldHeight = history.value?.scrollHeight || 0
    const oldTop = history.value?.scrollTop || 0
    const atBottom = oldHeight - oldTop - (history.value?.clientHeight || 0) < 48
    const restoreTop = lastScrollTop
    lastScrollTop = undefined
    threadError.value = ''
    canReply.value = Boolean(result.can_reply)
    canNote.value = Boolean(result.can_note)
    if (!canReply.value && canNote.value) {
      setComposerMode('note')
    }
    moreMessages.value = result.has_more
    messages.value = prepend ? mergeZaloRows(result.messages, messages.value) : result.messages
    await nextTick()
    if (isCurrentLoad(load) && history.value) {
      const newHeight = history.value.scrollHeight
      if (restoreTop != null) history.value.scrollTop = restoreTop
      else if (prepend) history.value.scrollTop = oldTop + newHeight - oldHeight
      else if (atBottom) history.value.scrollTop = newHeight
    }
  } catch (error) {
    if (!isCurrentLoad(load)) return
    if (isZaloAccessError(error)) {
      resetThread()
      threadError.value = __('This conversation is unavailable or you do not have access.')
      emit('access-lost', conversation)
      return
    }
    lastScrollTop ??= history.value?.scrollTop
    threadError.value = __('Could not load messages. Try again.')
    return false
  }
}

async function saveReply() {
  const isNote = composerMode.value === 'note'
  const allowed = isNote ? canNote.value : canReply.value
  if (!conversationName.value || !allowed || threadError.value || sending.value || threadPending.value || !draft.value.trim()) return
  const conversation = conversationName.value
  const content = draft.value
  if (replyRequest?.content !== content || replyRequest?.mode !== composerMode.value) {
    replyRequest = { content, mode: composerMode.value, id: newZaloRequestId() }
  }
  const request = replyRequest
  sending.value = true
  replyError.value = ''
  try {
    const message = isNote
      ? await call('doublet_crm.api.contact_center.save_internal_note', {
          channel: 'zalo',
          target_id: conversation,
          content,
          request_id: request.id,
        })
      : await call(props.replyMethod, {
          ...props.requestContext,
          conversation,
          content,
          request_id: request.id,
        })
    if (request === replyRequest) {
      if (draft.value === content) draft.value = ''
      if (!isNote) emit('reply-saved', message)
      await loadThread()
    }
  } catch (error) {
    if (request === replyRequest) {
      replyError.value = isNote
        ? __('Could not save the internal note. Your draft has been kept.')
        : __('Could not save the mock reply. Your draft has been kept.')
      if (isZaloAccessError(error)) await loadThread()
    }
  } finally {
    if (request === replyRequest) {
      sending.value = false
      if (!replyError.value) replyRequest = undefined
    }
  }
}

function syncCursor() {
  draftCursor.value = composerRef.value?.selectionStart ?? draft.value.length
}

function onCompositionEnd() {
  isComposing.value = false
  syncCursor()
}

function insertQuickReply({ content, replaceRange }) {
  const cursor = composerRef.value?.selectionStart ?? draftCursor.value
  const updated = insertTextAtCursor(draft.value, cursor, content, replaceRange)
  draft.value = updated.text
  draftCursor.value = updated.cursor
  nextTick(() => {
    const el = composerRef.value
    if (el) {
      el.focus()
      el.setSelectionRange(updated.cursor, updated.cursor)
    }
  })
}

function applyMention({ text, cursor }) {
  draft.value = text
  draftCursor.value = cursor
  nextTick(() => {
    const el = composerRef.value
    if (el) {
      el.focus()
      el.setSelectionRange(cursor, cursor)
    }
  })
}

function onComposerKeydown(event) {
  if (composerMode.value === 'note' && mentionRef.value?.handleComposerKeydown(event)) return
  if (composerMode.value === 'reply' && quickReplyRef.value?.handleComposerKeydown(event)) return

  if (
    event.key !== 'Enter'
    || event.shiftKey
    || event.isComposing
    || isComposing.value
    || event.keyCode === 229
  ) return

  event.preventDefault()
  saveReply()
}

watch([conversationName, contextKey], () => {
  resetThread()
  initialLoad = loadThread()
}, { immediate: true })

onScopeDispose(resetThread)

defineExpose({ loadThread, initialLoad: () => initialLoad })
</script>
