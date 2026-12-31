<template>
  <div class="flex min-h-0 flex-1 flex-col bg-surface-white">
    <div class="flex min-h-[52px] flex-wrap items-center gap-3 border-b border-outline-gray-2 px-4 py-3">
      <div class="min-w-0 flex-1">
        <h2 class="text-sm font-semibold">{{ __('Zalo OA conversations') }}</h2>
        <p v-if="selected && !error && !restricted" class="mt-1 truncate text-xs text-ink-gray-5">
          {{ customerLabel(selected) }} · {{ __('OA') }} {{ selected.oa_id }}
        </p>
      </div>
      <select
        v-if="!error && !restricted && conversations.length > 1"
        v-model="selectedName"
        class="dt-filter-select max-w-full rounded-md border border-outline-gray-3 bg-surface-white px-3 py-2 text-sm"
        :aria-label="__('Select a Zalo OA conversation')"
      >
        <option v-for="item in conversations" :key="item.name" :value="item.name">
          {{ customerLabel(item) }} · {{ item.oa_id }}
        </option>
      </select>
      <RouterLink
        v-if="selected && !error && !restricted"
        class="shrink-0 text-sm text-blue-600 underline"
        :to="{ name: 'Inbox', query: { conversation: selected.name } }"
      >
        {{ __('Open in Inbox') }}
      </RouterLink>
      <span class="text-xs text-ink-gray-7" role="status">
        {{ connection === 'connected' ? __('Connected') : connection === 'reconnecting' ? __('Reconnecting') : __('Offline') }}
      </span>
      <Button :label="__('Refresh')" :loading="loading" @click="retry" />
    </div>

    <div v-if="selected && !error && !restricted" class="space-y-2 border-b border-outline-gray-2 px-4 py-2">
      <div class="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-ink-gray-7">
        <span>{{ __(selected.handling_status) }}</span>
        <span>{{ __('Handled by {0}', [selected.assigned_to || __('Unassigned')]) }}</span>
        <span v-if="selected.last_message_sent_at">
          {{ __('Last message') }} · <time :datetime="selected.last_message_sent_at">{{ formatDate(selected.last_message_sent_at, 'DD/MM/YYYY HH:mm') }}</time>
        </span>
      </div>
      <ZaloConversationActions :conversation="selected" @changed="retry" />
    </div>

    <p v-if="loading && !conversations.length && !error" role="status" class="m-auto p-5 text-sm text-ink-gray-5">
      {{ __('Loading conversations…') }}
    </p>
    <p v-else-if="restricted" class="m-auto p-5 text-center text-sm text-ink-gray-7" role="status">
      {{ __('This Zalo OA conversation is unavailable or you do not have access.') }}
    </p>
    <div v-else-if="error" class="m-auto flex flex-col items-center gap-3 p-5 text-center">
      <p class="text-sm text-red-700" role="alert">{{ error }}</p>
      <Button :label="__('Retry')" @click="retry" />
    </div>
    <p v-else-if="!selected" class="m-auto p-5 text-center text-sm text-ink-gray-5">
      {{ __('No linked Zalo OA conversation was found for this record.') }}
    </p>
    <ZaloConversationThread
      v-if="selected"
      v-show="!error && !restricted"
      ref="thread"
      @access-lost="removeConversationAccess"
      :key="`${referenceDoctype}:${referenceName}:${selected.name}`"
      :conversation="selected"
      message-method="doublet_crm.zalo_inbox.get_record_messages"
      reply-method="doublet_crm.zalo_inbox.save_record_mock_reply"
      :request-context="requestContext"
    />
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { Button, call } from 'frappe-ui'
import ZaloConversationThread from './ZaloConversationThread.vue'
import ZaloConversationActions from './ZaloConversationActions.vue'
import { isZaloAccessError, selectZaloRecordConversation } from '@/utils/zaloInbox'
import { useZaloRealtime } from '@/composables/useZaloRealtime'
import { formatDate } from '@/utils'

const props = defineProps({
  referenceDoctype: { type: String, required: true },
  referenceName: { type: String, required: true },
  conversationName: { type: String, default: '' },
})

const conversations = ref([])
const thread = ref(null)
const selectedName = ref('')
const loading = ref(false)
const restricted = ref(false)
const error = ref('')
let listRequest = 0

const selected = computed(() =>
  conversations.value.find((item) => item.name === selectedName.value) || null,
)
const referenceKey = computed(() => `${props.referenceDoctype}:${props.referenceName}:${props.conversationName}`)
const requestContext = computed(() => ({
  reference_doctype: props.referenceDoctype,
  reference_name: props.referenceName,
}))

async function loadConversations() {
  const request = ++listRequest
  const reference = referenceKey.value
  loading.value = true
  try {
    const result = await call('doublet_crm.zalo_inbox.list_record_conversations', requestContext.value)
    if (request !== listRequest || reference !== referenceKey.value) return
    error.value = ''
    const rows = result.can_read ? result.conversations || [] : []
    const selection = selectZaloRecordConversation(rows, props.conversationName, selectedName.value)
    conversations.value = selection.requestedUnavailable ? [] : rows
    restricted.value = !result.can_read || selection.requestedUnavailable
    selectedName.value = selection.selectedName
  } catch (reason) {
    if (request !== listRequest || reference !== referenceKey.value) return
    if (isZaloAccessError(reason)) {
      conversations.value = []
      selectedName.value = ''
      error.value = ''
      restricted.value = true
      return
    }
    restricted.value = false
    error.value = __('Could not load Zalo OA conversations. Try again.')
    return false
  } finally {
    if (request === listRequest) loading.value = false
  }
}

function removeConversationAccess(conversation) {
  ++listRequest
  loading.value = false
  conversations.value = conversations.value.filter(row => row.name !== conversation)
  if (selectedName.value === conversation) {
    selectedName.value = ''
    restricted.value = true
  }
}

async function refreshConversation() {
  const reference = referenceKey.value
  const previous = selectedName.value
  const result = await loadConversations()
  if (result === false) return false
  await nextTick()
  if (reference !== referenceKey.value || !selectedName.value) return
  return selectedName.value === previous ? thread.value?.loadThread() : thread.value?.initialLoad()
}

function customerLabel(conversation) {
  return conversation.display_name
    || __(conversation.customer_linked ? 'Linked customer' : 'Unidentified Customer')
}

const { connection, retry } = useZaloRealtime(refreshConversation)

watch(referenceKey, () => {
  ++listRequest
  conversations.value = []
  selectedName.value = ''
  restricted.value = false
  error.value = ''
  retry()
}, { immediate: true })

onBeforeUnmount(() => { ++listRequest })
</script>
