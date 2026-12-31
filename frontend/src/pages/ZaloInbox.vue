<template>
  <div class="flex h-full min-h-0 flex-col bg-surface-white">
    <LayoutHeader stack-on-mobile>
      <template #left-header>
        <h1 class="text-lg-medium text-ink-gray-9">{{ __('Inbox') }}</h1>
        <Badge :label="__('Zalo OA · MOCK')" theme="orange" class="ml-2" />
      </template>
      <template #right-header>
        <span class="text-xs text-ink-gray-7" role="status">
          {{ connection === 'connected' ? __('Connected') : connection === 'reconnecting' ? __('Reconnecting') : __('Offline') }}
        </span>
        <Button :label="__('Refresh')" :loading="listPending" @click="retry" />
      </template>
    </LayoutHeader>

    <div v-if="listError" class="flex flex-wrap items-center gap-2 border-b border-outline-gray-2 px-4 py-2">
      <p class="flex-1 text-sm text-red-700" role="alert">{{ listError }}</p>
      <Button :label="__('Retry')" :loading="listPending" @click="retry" />
    </div>
    <p v-if="notice" class="border-b border-outline-gray-2 px-4 py-2 text-sm text-ink-gray-7" role="status">
      {{ notice }}
    </p>
    <p v-if="!canRead && !listError" class="p-5 text-sm text-ink-gray-5">{{ __('You do not have access to the Inbox.') }}</p>
    <div v-else-if="canRead" class="flex min-h-0 flex-1 flex-col lg:flex-row">
      <aside
        class="flex min-h-0 w-full shrink-0 flex-col border-b border-outline-gray-2 lg:w-72 lg:max-w-[38%] lg:border-b-0 lg:border-r 2xl:w-80"
        :class="typeof route.query.conversation === 'string' ? 'hidden lg:flex' : 'flex-1 lg:flex-none'"
        :aria-label="__('Zalo OA conversations')"
      >
        <h2 class="border-b border-outline-gray-2 px-4 py-3 text-sm font-semibold">{{ __('Zalo OA conversations') }}</h2>
        <div class="space-y-2 border-b border-outline-gray-2 px-3 py-2">
          <input
            v-model="searchQuery"
            type="search"
            class="form-input block h-9 w-full rounded-lg border border-outline-gray-2 bg-surface-white px-3 text-sm text-ink-gray-9"
            :placeholder="__('Search conversations')"
            :aria-label="__('Search conversations')"
          />
          <div class="grid grid-cols-2 gap-2">
            <select v-model="oaFilter" :aria-label="__('Official account')" class="dt-filter-select min-w-0 w-full truncate rounded-md border border-outline-gray-3 bg-surface-white py-2 pl-2.5 pr-7 text-sm">
              <option value="">{{ __('All OAs') }}</option>
              <option v-for="oa in oaOptions" :key="oa" :value="oa">{{ oa }}</option>
            </select>
            <select v-model="replyFilter" :aria-label="__('Reply status')" class="dt-filter-select min-w-0 w-full truncate rounded-md border border-outline-gray-3 bg-surface-white py-2 pl-2.5 pr-7 text-sm">
              <option value="All">{{ __('All') }}</option>
              <option value="Needs reply">{{ __('Needs reply') }}</option>
              <option value="Replied">{{ __('Replied') }}</option>
            </select>
          </div>
          <div class="grid grid-cols-1 gap-2 2xl:grid-cols-2">
            <select v-model="handlingFilter" :aria-label="__('Handling status')" class="dt-filter-select min-w-0 w-full truncate rounded-md border border-outline-gray-3 bg-surface-white py-2 pl-2.5 pr-7 text-sm">
              <option value="">{{ __('All statuses') }}</option>
              <option v-for="status in handlingStatuses" :key="status" :value="status">{{ __(status) }}</option>
            </select>
            <select v-model="slaFilter" :aria-label="__('SLA status')" class="dt-filter-select min-w-0 w-full truncate rounded-md border border-outline-gray-3 bg-surface-white py-2 pl-2.5 pr-7 text-sm">
              <option value="">{{ __('All SLA') }}</option>
              <option value="at_risk">{{ __('At risk (Warning & Breached)') }}</option>
              <option value="breached">{{ __('SLA Breached') }}</option>
              <option value="warning">{{ __('SLA Warning') }}</option>
              <option value="on_track">{{ __('On track') }}</option>
            </select>
          </div>
          <div v-if="slaSummary.breached > 0 || slaSummary.warning > 0" class="flex flex-wrap gap-1.5">
            <button
              v-if="slaSummary.breached > 0"
              type="button"
              class="rounded-full border px-2.5 py-0.5 text-xs font-medium tabular-nums transition-colors"
              :class="slaFilter === 'breached' ? 'border-red-600 bg-red-600 text-white' : 'border-red-200 bg-red-50 text-red-700 hover:bg-red-100'"
              :aria-pressed="slaFilter === 'breached'"
              @click="slaFilter = slaFilter === 'breached' ? '' : 'breached'"
            >
              {{ __('Breached: {0}', [slaSummary.breached]) }}
            </button>
            <button
              v-if="slaSummary.warning > 0"
              type="button"
              class="rounded-full border px-2.5 py-0.5 text-xs font-medium tabular-nums transition-colors"
              :class="slaFilter === 'warning' ? 'border-amber-600 bg-amber-600 text-white' : 'border-amber-200 bg-amber-50 text-amber-800 hover:bg-amber-100'"
              :aria-pressed="slaFilter === 'warning'"
              @click="slaFilter = slaFilter === 'warning' ? '' : 'warning'"
            >
              {{ __('Warning: {0}', [slaSummary.warning]) }}
            </button>
          </div>
          <p v-if="totalConversations != null && !listError && !filtersPending" class="text-xs text-ink-gray-6">
            {{ __('{0} conversations', [totalConversations]) }}
          </p>
        </div>
        <div class="min-h-0 flex-1 overflow-y-auto" :aria-busy="listPending || filtersPending">
          <p v-if="filtersPending || (listPending && !conversations.length && !listError)" class="p-4 text-sm text-ink-gray-5" role="status">
            {{ __('Loading conversations…') }}
          </p>
          <p v-else-if="!listError && !conversations.length" class="p-4 text-sm text-ink-gray-5">
            {{ __('No conversations match these filters.') }}
          </p>
          <template v-if="!listError && !filtersPending">
            <button
              v-for="item in conversations"
              :key="item.name"
              type="button"
              class="block w-full border-b border-outline-gray-1 px-4 py-3 text-left hover:bg-surface-gray-1 focus-visible:outline focus-visible:-outline-offset-2"
              :class="{ 'bg-surface-gray-2': selected?.name === item.name }"
              :aria-pressed="selected?.name === item.name"
              @click="openConversation(item)"
            >
              <span class="flex items-start justify-between gap-2">
                <span class="min-w-0 truncate text-sm font-medium">{{ customerLabel(item) }}</span>
                <span class="shrink-0 text-xs text-ink-gray-6">{{ formatMessageTime(item.last_message_sent_at) }}</span>
              </span>
              <span class="mt-1 flex flex-wrap items-center justify-between gap-1.5 text-xs text-ink-gray-5">
                <span class="min-w-0 break-words">{{ __(item.handling_status) }} · {{ item.assigned_to || __('Unassigned') }}</span>
                <span class="flex flex-wrap items-center gap-1">
                  <span
                    v-if="slaBadgeMeta(item) && item.sla_status !== 'on_track'"
                    class="shrink-0 rounded-full px-2 py-0.5 font-medium tabular-nums"
                    :class="slaBadgeMeta(item).pillClass"
                  >
                    {{ __(slaBadgeMeta(item).labelKey) }} · {{ slaBadgeMeta(item).isOverdue ? `+${slaBadgeMeta(item).duration}` : slaBadgeMeta(item).duration }}
                  </span>
                  <span
                    v-else-if="item.reply_status"
                    class="shrink-0 rounded-full px-2 py-0.5"
                    :class="item.reply_status === 'Needs reply' ? 'bg-orange-50 text-orange-700' : 'bg-green-50 text-green-700'"
                  >{{ __(item.reply_status) }}</span>
                  <span
                    v-if="item.csat_rating"
                    class="shrink-0 rounded-full border border-amber-200 bg-amber-50 px-2 py-0.5 font-medium text-amber-700 tabular-nums"
                  >★ {{ item.csat_rating }}/5</span>
                </span>
              </span>
              <span class="mt-2 block truncate text-xs text-ink-gray-7">
                {{ item.last_message_content || __('No messages yet.') }}
              </span>
            </button>
            <div v-if="moreConversations" class="p-3">
              <Button :label="__('Load more conversations')" :loading="listPending" @click="loadConversations(true)" />
            </div>
          </template>
        </div>
      </aside>

      <div v-if="typeof route.query.conversation === 'string'" class="flex min-h-0 min-w-0 flex-1 flex-col">
        <div v-if="detailError || !selected" class="flex flex-wrap items-center gap-2 border-b border-outline-gray-2 px-4 py-2">
          <Button class="lg:hidden" :label="__('Conversations')" @click="closeConversation" />
          <p v-if="detailError" class="flex-1 text-sm text-red-700" role="alert">{{ detailError }}</p>
          <p v-else class="flex-1 text-sm text-ink-gray-7" role="status">{{ __('Loading conversation…') }}</p>
          <Button v-if="detailError" :label="__('Retry')" @click="retry" />
        </div>
        <div v-if="selected" v-show="!detailError" class="flex min-h-0 flex-1 flex-col">
          <header class="flex flex-wrap items-center gap-3 border-b border-outline-gray-2 px-4 py-3">
            <Button class="lg:hidden" :label="__('Conversations')" @click="closeConversation" />
            <div class="min-w-0 basis-32 grow">
              <h2 class="truncate text-sm font-semibold">{{ customerLabel(selected) }}</h2>
              <p class="mt-1 truncate text-xs text-ink-gray-5">{{ __('OA') }} {{ selected.oa_id }}</p>
              <p class="mt-1 text-xs" :class="selected.identity_requires_review ? 'text-orange-700' : 'text-blue-700'">
                {{ __(zaloIdentityLabel(selected.identity_status, selected.customer_linked)) }}
              </p>
            </div>
            <Button
              :aria-expanded="detailsOpen"
              :label="detailsOpen ? __('Hide customer details') : __('Customer details')"
              @click="detailsOpen = !detailsOpen"
            />
          </header>

          <div class="space-y-2 border-b border-outline-gray-2 px-4 py-2">
            <div class="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-ink-gray-7">
              <Badge :label="__(selected.handling_status)" />
              <span>{{ selected.assigned_to || __('Unassigned') }}</span>
              <span>{{ __('First response') }} · {{ formatZaloElapsed(selected.first_response_seconds) }}</span>
              <span v-if="selected.reply_status === 'Needs reply'">{{ __('Waiting for reply') }} · {{ formatZaloElapsed(selected.waiting_seconds) }}</span>
              <span
                v-if="slaBadgeMeta(selected)"
                class="rounded-full px-2.5 py-0.5 font-medium tabular-nums"
                :class="slaBadgeMeta(selected).pillClass"
              >
                {{ __(slaBadgeMeta(selected).labelKey) }} ·
                {{ slaBadgeMeta(selected).isOverdue ? __('Overdue by {0}', [slaBadgeMeta(selected).duration]) : __('{0} left', [slaBadgeMeta(selected).duration]) }}
              </span>
            </div>
            <ZaloConversationActions v-if="!detailError" :key="selected.name" :conversation="selected" @changed="retry" />
            <ConversationCsatSection v-if="!detailError" :conversation="selected" @saved="retry" />
          </div>

          <div class="flex min-h-0 flex-1">
            <ZaloConversationThread
              :key="selected.name"
              ref="thread"
              class="min-w-0"
              :class="detailsOpen ? 'hidden xl:flex' : 'flex'"
              :conversation="selected"
              @reply-saved="retry"
              @access-lost="removeConversationAccess"
            />
            <ZaloCustomerDetails
              v-if="detailsOpen && !detailError"
              :key="selected.name"
              ref="detailsPanel"
              :conversation="selected"
              @access-lost="removeConversationAccess"
              @close="detailsOpen = false"
            />
          </div>
        </div>
      </div>
      <p v-else class="hidden flex-1 place-content-center text-center text-sm text-ink-gray-5 lg:grid">
        {{ __('Select a conversation to view its messages.') }}
      </p>
    </div>
  </div>
</template>

<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Badge, Button, call } from 'frappe-ui'
import { formatZaloElapsed, isZaloAccessError, mergeZaloRows, zaloIdentityLabel } from '@/utils/zaloInbox'
import { slaBadgeMeta } from '@/utils/contactCenterQueueSla'
import { useZaloRealtime } from '@/composables/useZaloRealtime'
import ConversationCsatSection from '@/components/ContactCenter/ConversationCsatSection.vue'
import ZaloConversationActions from '@/components/Zalo/ZaloConversationActions.vue'
import LayoutHeader from '@/components/LayoutHeader.vue'
import ZaloConversationThread from '@/components/Zalo/ZaloConversationThread.vue'
import ZaloCustomerDetails from '@/components/Zalo/ZaloCustomerDetails.vue'

const route = useRoute()
const router = useRouter()
const conversations = ref([])
const selected = ref(null)
const thread = ref(null)
const detailsPanel = ref(null)
const canRead = ref(true)
const moreConversations = ref(false)
const listPending = ref(false)
const listError = ref('')
const detailError = ref('')
const notice = ref('')
const filtersPending = ref(false)
const searchQuery = ref('')
const oaFilter = ref('')
const replyFilter = ref('All')
const handlingFilter = ref('')
const slaFilter = ref(typeof route.query.sla === 'string' ? route.query.sla : '')
const slaSummary = ref({ on_track: 0, warning: 0, breached: 0, at_risk: 0 })
const handlingStatuses = ['Waiting', 'In Progress', 'Resolved']
const oaOptions = ref([])
const totalConversations = ref(null)
const detailsOpen = ref(false)
let listRequest = 0
let detailRequest = 0
let filterTimer = null

function clearInbox() {
  conversations.value = []
  oaOptions.value = []
  oaFilter.value = ''
  totalConversations.value = null
  moreConversations.value = false
  canRead.value = false
  closeConversation()
}

async function loadConversations(append = false) {
  if (append && listPending.value) return
  const request = ++listRequest
  listPending.value = true
  try {
    const result = await call('doublet_crm.zalo_inbox.list_conversations', {
      start: append ? conversations.value.length : 0,
      search: searchQuery.value,
      oa_id: oaFilter.value,
      reply_status: replyFilter.value,
      handling_status: handlingFilter.value,
      sla_status: slaFilter.value,
    })
    if (request !== listRequest) return
    listError.value = ''
    if (!result.can_read) {
      clearInbox()
      return
    }
    canRead.value = true
    moreConversations.value = result.has_more
    oaOptions.value = result.oa_options || []
    totalConversations.value = result.total
    slaSummary.value = result.sla_summary || { on_track: 0, warning: 0, breached: 0, at_risk: 0 }
    conversations.value = append ? mergeZaloRows(conversations.value, result.conversations) : result.conversations
  } catch (error) {
    if (request !== listRequest) return
    if (isZaloAccessError(error)) {
      listError.value = ''
      clearInbox()
      return
    }
    oaOptions.value = []
    listError.value = __('Could not load conversations. Try again.')
    return false
  } finally {
    if (request === listRequest) {
      filtersPending.value = false
      listPending.value = false
    }
  }
}

function resetSelection() {
  ++detailRequest
  selected.value = null
  detailsOpen.value = false
  detailError.value = ''
}

function closeConversation() {
  resetSelection()
  if (route.query.conversation) {
    const query = { ...route.query }
    delete query.conversation
    router.replace({ query })
  }
}

function removeConversationAccess(conversation) {
  ++listRequest
  filtersPending.value = false
  listPending.value = false
  conversations.value = conversations.value.filter(row => row.name !== conversation)
  totalConversations.value = null
  if (route.query.conversation === conversation) closeConversation()
  notice.value = __('This conversation is unavailable or you do not have access.')
}

function openConversation(item) {
  if (route.query.conversation !== item.name) {
    router.replace({ query: { ...route.query, conversation: item.name } })
  }
}

async function loadConversationInfo(conversation) {
  const request = ++detailRequest
  try {
    const item = await call('doublet_crm.zalo_inbox.get_conversation_info', { conversation })
    if (request !== detailRequest || route.query.conversation !== conversation) return
    selected.value = item
    detailError.value = ''
  } catch (error) {
    if (request !== detailRequest || route.query.conversation !== conversation) return
    if (isZaloAccessError(error)) {
      removeConversationAccess(conversation)
      return
    }
    detailError.value = __('Could not load this conversation. Try again.')
    return false
  }
}

async function refresh() {
  const listResult = await loadConversations()
  const conversation = route.query.conversation
  if (!canRead.value || typeof conversation !== 'string' || !conversation) return listResult
  const previous = selected.value?.name
  const detailResult = await loadConversationInfo(conversation)
  await nextTick()
  if (detailResult === false || route.query.conversation !== conversation || selected.value?.name !== conversation) {
    return listResult !== false && detailResult !== false
  }
  const [threadResult, panelResult] = await Promise.all([
    previous === conversation ? thread.value?.loadThread() : thread.value?.initialLoad(),
    detailsPanel.value?.load(),
  ])
  return listResult !== false && threadResult !== false && panelResult !== false
}

function customerLabel(conversation) {
  return conversation.display_name
    || __(conversation.customer_linked ? 'Linked customer' : 'Unidentified Customer')
}

function formatMessageTime(value) {
  if (!value) return ''
  const raw = String(value).trim()
  const match = /^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2}))?/.exec(raw)
  if (match) {
    const datePart = `${match[3]}/${match[2]}/${match[1]}`
    return match[4] && match[5] ? `${datePart} ${match[4]}:${match[5]}` : datePart
  }
  const date = new Date(raw.replace(' ', 'T'))
  if (Number.isNaN(date.getTime())) return value
  const dd = String(date.getDate()).padStart(2, '0')
  const mm = String(date.getMonth() + 1).padStart(2, '0')
  const yyyy = date.getFullYear()
  const hh = String(date.getHours()).padStart(2, '0')
  const min = String(date.getMinutes()).padStart(2, '0')
  return `${dd}/${mm}/${yyyy} ${hh}:${min}`
}

function scheduleFilterReload() {
  if (filterTimer) clearTimeout(filterTimer)
  ++listRequest
  filtersPending.value = true
  filterTimer = setTimeout(() => {
    filterTimer = null
    retry()
  }, 250)
}

const { connection, retry } = useZaloRealtime(refresh)

onMounted(retry)

watch(() => route.query.conversation, (conversation) => {
  resetSelection()
  if (typeof conversation === 'string' && conversation) {
    notice.value = ''
    retry()
  }
})

watch([searchQuery, oaFilter, replyFilter, handlingFilter, slaFilter], scheduleFilterReload)
onBeforeUnmount(() => {
  ++listRequest
  ++detailRequest
  if (filterTimer) clearTimeout(filterTimer)
})
</script>
