<template>
  <div class="flex h-full min-h-0 flex-col bg-gray-50/70">
    <LayoutHeader>
      <template #left-header>
        <div class="flex min-w-0 items-center gap-2">
          <h1 class="truncate text-lg font-semibold text-ink-gray-9">{{ __('Data Hygiene') }}</h1>
          <span class="hidden text-xs text-ink-gray-5 sm:inline">
            {{ __('Unified Needs Review & Duplicate Merge') }}
          </span>
        </div>
      </template>
      <template #right-header>
        <Button
          variant="subtle"
          icon-left="refresh-cw"
          :label="__('Refresh')"
          :loading="loading"
          @click="refreshCurrentTab"
        />
      </template>
    </LayoutHeader>

    <nav
      class="flex shrink-0 gap-2 overflow-x-auto border-b border-outline-gray-2 bg-white px-4 py-2 sm:px-6"
      :aria-label="__('Data Hygiene sections')"
    >
      <Button
        v-for="tab in HYGIENE_TABS"
        :key="tab.key"
        :variant="activeTab === tab.key ? 'subtle' : 'ghost'"
        :aria-pressed="activeTab === tab.key"
        :label="__(tab.label)"
        @click="switchTab(tab.key)"
      />
    </nav>

    <div class="min-h-0 flex-1 overflow-y-auto p-4 sm:p-6">
      <div class="mx-auto max-w-6xl space-y-4">
        <RecordLoadError
          v-if="loadError"
          :error="loadError"
          entity="Data Hygiene"
          list-route="Deals"
          @retry="refreshCurrentTab"
        />

        <!-- TAB 1: UNIFIED NEEDS REVIEW -->
        <template v-else-if="activeTab === 'needs-review'">
          <div class="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <div class="rounded-xl border border-outline-gray-2 bg-white p-3.5">
              <div class="text-xs text-ink-gray-5">{{ __('Total Needs Review') }}</div>
              <div class="mt-1 text-xl font-semibold text-ink-gray-9 tabular-nums">
                {{ reviewCounts.total ?? '—' }}
              </div>
            </div>
            <div class="rounded-xl border border-outline-gray-2 bg-white p-3.5">
              <div class="text-xs text-ink-gray-5">{{ __('Zalo OA') }}</div>
              <div class="mt-1 text-xl font-semibold text-blue-700 tabular-nums">
                {{ reviewCounts.zalo ?? '—' }}
              </div>
            </div>
            <div class="rounded-xl border border-outline-gray-2 bg-white p-3.5">
              <div class="text-xs text-ink-gray-5">{{ __('Email') }}</div>
              <div class="mt-1 text-xl font-semibold text-amber-700 tabular-nums">
                {{ reviewCounts.email ?? '—' }}
              </div>
            </div>
            <div class="rounded-xl border border-outline-gray-2 bg-white p-3.5">
              <div class="text-xs text-ink-gray-5">{{ __('WooCommerce') }}</div>
              <div class="mt-1 text-xl font-semibold text-purple-700 tabular-nums">
                {{ channelAccess.woocommerce ? (reviewCounts.woocommerce ?? 0) : __('Restricted') }}
              </div>
            </div>
          </div>

          <div class="flex flex-wrap items-center gap-2.5 rounded-xl border border-outline-gray-2 bg-white p-3">
            <select
              v-model="reviewChannel"
              class="dt-filter-select h-9 rounded-md border border-outline-gray-2 bg-white text-sm"
              :aria-label="__('Filter by channel')"
              @change="loadNeedsReview"
            >
              <option value="">{{ __('All Channels') }}</option>
              <option value="zalo">{{ __('Zalo OA') }}</option>
              <option value="email">{{ __('Email') }}</option>
              <option v-if="channelAccess.woocommerce" value="woocommerce">{{ __('WooCommerce') }}</option>
            </select>
            <input
              v-model="reviewSearch"
              type="search"
              class="h-9 min-w-[200px] flex-1 rounded-md border border-outline-gray-2 px-3 text-sm"
              :placeholder="__('Search by subject, sender, phone, or ID...')"
              @keydown.enter="loadNeedsReview"
            />
            <Button variant="outline" :label="__('Search')" @click="loadNeedsReview" />
          </div>

          <div v-if="loading" class="rounded-xl border border-outline-gray-2 bg-white p-8 text-center text-sm text-ink-gray-5">
            {{ __('Loading review queue...') }}
          </div>
          <div v-else-if="!reviewItems.length" class="rounded-xl border border-outline-gray-2 bg-white p-8 text-center text-sm text-ink-gray-5">
            {{ __('No items require identity review right now.') }}
          </div>
          <div v-else class="space-y-2.5">
            <div
              v-for="item in reviewItems"
              :key="`${item.channel}-${item.item_id}`"
              class="flex flex-col justify-between gap-3 rounded-xl border border-outline-gray-2 bg-white p-4 sm:flex-row sm:items-center"
            >
              <div class="min-w-0 space-y-1">
                <div class="flex flex-wrap items-center gap-2">
                  <span
                    class="inline-flex items-center rounded-full border px-2 py-0.5 text-xs font-medium"
                    :class="CHANNEL_META[item.channel]?.badgeClass || 'bg-gray-100 text-gray-700 border-gray-200'"
                  >
                    {{ __(CHANNEL_META[item.channel]?.label || item.channel) }}
                  </span>
                  <span class="inline-flex items-center rounded-full border border-orange-200 bg-orange-50 px-2 py-0.5 text-xs font-medium text-orange-800">
                    {{ __(item.status_badge) }}
                  </span>
                  <span class="text-xs text-ink-gray-5">{{ formatHygieneDateTime(item.occurred_at) }}</span>
                </div>
                <div class="truncate font-semibold text-ink-gray-9">{{ item.title }}</div>
                <div class="truncate text-xs text-ink-gray-6">{{ item.subtitle }}</div>
                <div class="text-xs text-ink-gray-5">{{ item.reason }}</div>
              </div>
              <div class="flex shrink-0 items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  icon-right="arrow-right"
                  :label="__('Open & Resolve')"
                  @click="router.push(item.deep_link)"
                />
              </div>
            </div>
          </div>
        </template>

        <!-- TAB 2: DUPLICATE DETECTION -->
        <template v-else-if="activeTab === 'duplicates'">
          <div class="flex flex-wrap items-center gap-2.5 rounded-xl border border-outline-gray-2 bg-white p-3">
            <select
              v-model="dupEntityType"
              class="dt-filter-select h-9 rounded-md border border-outline-gray-2 bg-white text-sm"
              :aria-label="__('Entity Type')"
              @change="loadDuplicates"
            >
              <option v-for="opt in ENTITY_OPTIONS" :key="opt.value" :value="opt.value">
                {{ __(opt.label) }}
              </option>
            </select>
            <select
              v-model="dupConfidence"
              class="dt-filter-select h-9 rounded-md border border-outline-gray-2 bg-white text-sm"
              :aria-label="__('Confidence')"
              @change="loadDuplicates"
            >
              <option value="">{{ __('All Confidence Levels') }}</option>
              <option value="Definite">{{ __('Definite Duplicate') }}</option>
              <option value="Probable">{{ __('Probable Duplicate') }}</option>
            </select>
            <input
              v-model="dupSearch"
              type="search"
              class="h-9 min-w-[200px] flex-1 rounded-md border border-outline-gray-2 px-3 text-sm"
              :placeholder="__('Search duplicate pairs...')"
              @keydown.enter="loadDuplicates"
            />
            <Button variant="outline" :label="__('Scan Duplicates')" @click="loadDuplicates" />
          </div>

          <div v-if="loading" class="rounded-xl border border-outline-gray-2 bg-white p-8 text-center text-sm text-ink-gray-5">
            {{ __('Scanning for duplicate records...') }}
          </div>
          <div v-else-if="!duplicatePairs.length" class="rounded-xl border border-outline-gray-2 bg-white p-8 text-center text-sm text-ink-gray-5">
            {{ __('No duplicate pairs found for the selected criteria.') }}
          </div>
          <div v-else class="space-y-3">
            <div
              v-for="pair in duplicatePairs"
              :key="pair.pair_key"
              class="rounded-xl border border-outline-gray-2 bg-white p-4"
            >
              <div class="flex flex-wrap items-center justify-between gap-2 border-b border-outline-gray-2 pb-2.5">
                <div class="flex flex-wrap items-center gap-2">
                  <span
                    class="inline-flex items-center rounded-full border px-2 py-0.5 text-xs font-medium"
                    :class="CONFIDENCE_META[pair.match_confidence]?.badgeClass"
                  >
                    {{ __(CONFIDENCE_META[pair.match_confidence]?.label || pair.match_confidence) }}
                  </span>
                  <span class="text-xs text-ink-gray-6">
                    {{ __('Matched on') }}: {{ pair.match_reasons.join(', ') }}
                  </span>
                  <span
                    v-if="pair.pending_request_name"
                    class="inline-flex items-center rounded-full border border-amber-200 bg-amber-50 px-2 py-0.5 text-xs font-medium text-amber-800"
                  >
                    {{ __('Pending Approval') }}
                  </span>
                </div>
                <div class="flex flex-wrap items-center gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    :label="__('Keep Separate')"
                    @click="openDismissDialog(pair)"
                  />
                  <Button
                    v-if="pair.pending_request_name"
                    variant="subtle"
                    size="sm"
                    :label="__('View Request')"
                    @click="openRequestDetail(pair.pending_request_name)"
                  />
                  <Button
                    v-else
                    variant="solid"
                    size="sm"
                    :label="__('Compare & Merge')"
                    @click="openMergeModal(pair)"
                  />
                </div>
              </div>

              <div class="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div class="rounded-lg border border-outline-gray-2 bg-gray-50/60 p-3">
                  <div class="font-medium text-ink-gray-9">{{ pair.primary_candidate.label }}</div>
                  <div class="mt-0.5 text-xs text-ink-gray-6">
                    {{ [pair.primary_candidate.email, pair.primary_candidate.phone, pair.primary_candidate.tax_id, pair.primary_candidate.company].filter(Boolean).join(' · ') || pair.primary_candidate.name }}
                  </div>
                </div>
                <div class="rounded-lg border border-outline-gray-2 bg-gray-50/60 p-3">
                  <div class="font-medium text-ink-gray-9">{{ pair.duplicate_candidate.label }}</div>
                  <div class="mt-0.5 text-xs text-ink-gray-6">
                    {{ [pair.duplicate_candidate.email, pair.duplicate_candidate.phone, pair.duplicate_candidate.tax_id, pair.duplicate_candidate.company].filter(Boolean).join(' · ') || pair.duplicate_candidate.name }}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </template>

        <!-- TAB 3: MERGE REQUESTS -->
        <template v-else>
          <div class="flex flex-wrap items-center gap-2.5 rounded-xl border border-outline-gray-2 bg-white p-3">
            <select
              v-model="reqStatus"
              class="dt-filter-select h-9 rounded-md border border-outline-gray-2 bg-white text-sm"
              :aria-label="__('Request Status')"
              @change="loadMergeRequests"
            >
              <option value="">{{ __('All Statuses') }}</option>
              <option value="Pending">{{ __('Pending') }}</option>
              <option value="Merged">{{ __('Merged') }}</option>
              <option value="Rejected">{{ __('Rejected') }}</option>
              <option value="Failed">{{ __('Failed') }}</option>
              <option value="Dismissed">{{ __('Kept Separate') }}</option>
              <option value="Cancelled">{{ __('Cancelled') }}</option>
            </select>
            <select
              v-model="reqEntityType"
              class="dt-filter-select h-9 rounded-md border border-outline-gray-2 bg-white text-sm"
              :aria-label="__('Entity Type')"
              @change="loadMergeRequests"
            >
              <option value="">{{ __('All Entity Types') }}</option>
              <option v-for="opt in ENTITY_OPTIONS" :key="opt.value" :value="opt.value">
                {{ __(opt.label) }}
              </option>
            </select>
          </div>

          <div v-if="loading" class="rounded-xl border border-outline-gray-2 bg-white p-8 text-center text-sm text-ink-gray-5">
            {{ __('Loading merge requests...') }}
          </div>
          <div v-else-if="!mergeRequests.length" class="rounded-xl border border-outline-gray-2 bg-white p-8 text-center text-sm text-ink-gray-5">
            {{ __('No merge requests found.') }}
          </div>
          <div v-else class="space-y-2.5">
            <div
              v-for="req in mergeRequests"
              :key="req.name"
              class="flex flex-col justify-between gap-3 rounded-xl border border-outline-gray-2 bg-white p-4 sm:flex-row sm:items-center"
            >
              <div class="min-w-0 space-y-1">
                <div class="flex flex-wrap items-center gap-2">
                  <span
                    class="inline-flex items-center rounded-full border px-2 py-0.5 text-xs font-medium"
                    :class="REQUEST_STATUS_META[req.status]?.badgeClass || 'bg-gray-100 text-gray-700 border-gray-200'"
                  >
                    {{ __(REQUEST_STATUS_META[req.status]?.label || req.status) }}
                  </span>
                  <span class="text-xs text-ink-gray-5">{{ req.entity_type }}</span>
                  <span class="text-xs text-ink-gray-5">{{ formatHygieneDateTime(req.requested_at) }}</span>
                </div>
                <div class="truncate font-semibold text-ink-gray-9">
                  {{ req.duplicate_label }} → {{ req.primary_label }}
                </div>
                <div class="truncate text-xs text-ink-gray-6">
                  {{ __('Requested by') }}: {{ req.requested_by }} · {{ req.reason }}
                </div>
              </div>
              <div class="flex shrink-0 items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  :label="__('View Details')"
                  @click="openRequestDetail(req.name)"
                />
              </div>
            </div>
          </div>
        </template>
      </div>
    </div>

    <!-- KEEP SEPARATE DIALOG (DLG-01) -->
    <div
      v-if="dismissDialog.open"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
      role="dialog"
      aria-modal="true"
      :aria-label="__('Keep Separate')"
    >
      <div
        class="w-full max-w-md rounded-xl border border-outline-gray-2 bg-white p-5 shadow-xl"
        style="background-color: #ffffff;"
      >
        <h3 class="text-base font-semibold text-ink-gray-9">{{ __('Keep Records Separate') }}</h3>
        <p class="mt-1 text-xs text-ink-gray-6">
          {{ __('Provide a reason why these two records are distinct and should not be flagged again.') }}
        </p>
        <textarea
          v-model="dismissDialog.reason"
          rows="3"
          maxlength="500"
          class="mt-3 w-full rounded-md border border-outline-gray-2 px-3 py-2 text-sm"
          :placeholder="__('Reason for keeping separate...')"
        />
        <div v-if="dismissDialog.error" class="mt-2 text-xs text-red-600">{{ dismissDialog.error }}</div>
        <div class="mt-4 flex justify-between gap-2">
          <Button variant="subtle" :label="__('Cancel')" :disabled="dismissDialog.saving" @click="dismissDialog.open = false" />
          <Button
            variant="solid"
            :label="__('Confirm Keep Separate')"
            :loading="dismissDialog.saving"
            :disabled="!dismissDialog.reason.trim()"
            @click="confirmDismiss"
          />
        </div>
      </div>
    </div>

    <MergeComparisonModal
      :open="mergeModal.open"
      :entity-type="mergeModal.entityType"
      :primary-record="mergeModal.primaryRecord"
      :duplicate-record="mergeModal.duplicateRecord"
      @close="mergeModal.open = false"
      @submitted="onMergeSubmitted"
    />

    <MergeRequestDetailModal
      :open="detailModal.open"
      :request-name="detailModal.requestName"
      @close="detailModal.open = false"
      @updated="onRequestUpdated"
    />
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Button, call, toast } from 'frappe-ui'
import LayoutHeader from '@/components/LayoutHeader.vue'
import RecordLoadError from '@/components/RecordLoadError.vue'
import MergeComparisonModal from '@/components/DataHygiene/MergeComparisonModal.vue'
import MergeRequestDetailModal from '@/components/DataHygiene/MergeRequestDetailModal.vue'
import {
  CHANNEL_META,
  CONFIDENCE_META,
  ENTITY_OPTIONS,
  HYGIENE_TABS,
  REQUEST_STATUS_META,
  formatHygieneDateTime,
  normalizeHygieneTab,
} from '@/utils/duplicateMerge'
import { recordErrorText } from '@/utils/recordErrors'

const route = useRoute()
const router = useRouter()

const activeTab = computed(() => normalizeHygieneTab(route.query.tab))
const loading = ref(false)
const loadError = ref(null)

// Tab 1: Needs Review
const reviewItems = ref([])
const reviewCounts = ref({ total: 0, zalo: 0, email: 0, woocommerce: null })
const channelAccess = ref({ zalo: true, email: true, woocommerce: false })
const reviewChannel = ref('')
const reviewSearch = ref('')

// Tab 2: Duplicates
const dupEntityType = ref('DoubleT Contact')
const dupConfidence = ref('')
const dupSearch = ref('')
const duplicatePairs = ref([])

// Tab 3: Merge Requests
const reqStatus = ref('')
const reqEntityType = ref('')
const mergeRequests = ref([])

const mergeModal = reactive({
  open: false,
  entityType: 'DoubleT Contact',
  primaryRecord: '',
  duplicateRecord: '',
})

const detailModal = reactive({
  open: false,
  requestName: '',
})

const dismissDialog = reactive({
  open: false,
  pair: null,
  reason: '',
  saving: false,
  error: '',
})

function switchTab(tabKey) {
  router.push({ name: 'DataHygiene', query: { ...route.query, tab: tabKey } })
}

async function loadNeedsReview() {
  loading.value = true
  loadError.value = null
  try {
    const res = await call('doublet_crm.api.duplicate_merge.get_unified_needs_review', {
      channel: reviewChannel.value,
      search: reviewSearch.value,
    })
    reviewItems.value = res.items || []
    reviewCounts.value = res.counts || { total: 0, zalo: 0, email: 0, woocommerce: null }
    channelAccess.value = res.channel_access || { zalo: true, email: true, woocommerce: false }
  } catch (err) {
    loadError.value = err
  } finally {
    loading.value = false
  }
}

async function loadDuplicates() {
  loading.value = true
  loadError.value = null
  try {
    const res = await call('doublet_crm.api.duplicate_merge.scan_duplicates', {
      entity_type: dupEntityType.value,
      confidence: dupConfidence.value,
      search: dupSearch.value,
    })
    duplicatePairs.value = res.items || []
  } catch (err) {
    loadError.value = err
  } finally {
    loading.value = false
  }
}

async function loadMergeRequests() {
  loading.value = true
  loadError.value = null
  try {
    const res = await call('doublet_crm.api.duplicate_merge.list_merge_requests', {
      status: reqStatus.value,
      entity_type: reqEntityType.value,
    })
    mergeRequests.value = res.items || []
  } catch (err) {
    loadError.value = err
  } finally {
    loading.value = false
  }
}

function refreshCurrentTab() {
  if (activeTab.value === 'needs-review') return loadNeedsReview()
  if (activeTab.value === 'duplicates') return loadDuplicates()
  return loadMergeRequests()
}

watch(activeTab, () => refreshCurrentTab(), { immediate: true })

function openMergeModal(pair) {
  mergeModal.entityType = pair.entity_type
  mergeModal.primaryRecord = pair.primary_candidate.name
  mergeModal.duplicateRecord = pair.duplicate_candidate.name
  mergeModal.open = true
}

function openRequestDetail(name) {
  detailModal.requestName = name
  detailModal.open = true
}

function openDismissDialog(pair) {
  dismissDialog.pair = pair
  dismissDialog.reason = ''
  dismissDialog.error = ''
  dismissDialog.open = true
}

async function confirmDismiss() {
  if (!dismissDialog.pair || !dismissDialog.reason.trim()) return
  dismissDialog.saving = true
  dismissDialog.error = ''
  try {
    await call('doublet_crm.api.duplicate_merge.dismiss_duplicate_pair', {
      entity_type: dismissDialog.pair.entity_type,
      record_a: dismissDialog.pair.primary_candidate.name,
      record_b: dismissDialog.pair.duplicate_candidate.name,
      reason: dismissDialog.reason.trim(),
    })
    toast.success(__('Marked pair as Keep Separate.'))
    dismissDialog.open = false
    await loadDuplicates()
  } catch (err) {
    dismissDialog.error = recordErrorText(err) || __('Could not save decision.')
  } finally {
    dismissDialog.saving = false
  }
}

function onMergeSubmitted() {
  loadDuplicates()
}

function onRequestUpdated() {
  loadMergeRequests()
}
</script>
