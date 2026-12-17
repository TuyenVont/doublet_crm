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
      <p v-if="threadPending && !messages.length && !threadError" role="status" class="text-center text-sm text-ink-gray-5">
        {{ __('Loading messages…') }}
      </p>
      <p v-else-if="!threadError && !messages.length" class="text-center text-sm text-ink-gray-5">
        {{ __('No messages yet.') }}
      </p>
      <ol v-if="!threadError" class="space-y-3" :aria-label="__('Message history')">
        <li
          v-for="message in messages"
          :key="message.name"
          class="w-fit max-w-[90%] rounded-xl border px-3 py-2 sm:max-w-[80%] lg:max-w-[70%]"
          :class="message.direction === 'outbound' ? 'ml-auto border-blue-200 bg-blue-50' : 'border-outline-gray-2 bg-white'"
        >
          <p class="whitespace-pre-wrap break-words text-sm [overflow-wrap:anywhere]">{{ message.content }}</p>
          <p class="mt-2 flex flex-wrap gap-x-2 text-xs text-ink-gray-5">
            <span>{{ message.direction === 'outbound' ? __('Outbound') : __('Inbound') }}</span>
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

    <form v-if="canReply && !threadError" class="shrink-0 space-y-2 border-t border-outline-gray-2 p-3 sm:p-4" @submit.prevent="saveReply">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <label :for="replyId" class="block text-sm font-medium">{{ __('Simulated reply') }}</label>
        <QuickReplyPicker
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
      <textarea
        :id="replyId"
        ref="composerRef"
        v-model="draft"
        rows="2"
        maxlength="10000"
        class="block w-full max-h-[25dvh] resize-y rounded-md border border-outline-gray-3 px-3 py-2 text-sm focus:border-outline-gray-5"
        :placeholder="__('Write a reply…')"
        @input="syncCursor"
        @click="syncCursor"
        @keyup="syncCursor"
        @compositionstart="isComposing = true"
        @compositionend="onCompositionEnd"
        @keydown="onComposerKeydown"
      />
      <div class="flex flex-wrap items-center justify-between gap-2">
        <p class="text-xs text-ink-gray-5">{{ __('Saved to history as MOCK.') }}</p>
        <Button
          type="submit"
          variant="solid"
          :label="__('Save mock reply')"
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
import QuickReplyPicker from '@/components/Templates/QuickReplyPicker.vue'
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

const conversationName = computed(() => props.conversation?.name || '')
const contextKey = computed(() => JSON.stringify(props.requestContext || {}))
const replyId = computed(() => `zalo-reply-${conversationName.value}`)

function resetThread() {
  currentLoad = undefined
  messages.value = []
  canReply.value = false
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
    canReply.value = result.can_reply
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
  if (!conversationName.value || !canReply.value || threadError.value || sending.value || threadPending.value || !draft.value.trim()) return
  const conversation = conversationName.value
  const content = draft.value
  if (replyRequest?.content !== content) replyRequest = { content, id: newZaloRequestId() }
  const request = replyRequest
  sending.value = true
  replyError.value = ''
  try {
    const message = await call(props.replyMethod, {
      ...props.requestContext,
      conversation,
      content,
      request_id: request.id,
    })
    if (request === replyRequest) {
      if (draft.value === content) draft.value = ''
      emit('reply-saved', message)
      await loadThread()
    }
  } catch (error) {
    if (request === replyRequest) {
      replyError.value = __('Could not save the mock reply. Your draft has been kept.')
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

function onComposerKeydown(event) {
  if (quickReplyRef.value?.handleComposerKeydown(event)) return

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
