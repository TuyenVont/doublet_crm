<template>
  <div class="flex h-full flex-col overflow-hidden bg-surface-white">
    <!-- Header -->
    <LayoutHeader>
      <template #left-header>
        <ViewBreadcrumbs routeName="Deals" />
      </template>

      <template #right-header>
        <div class="flex flex-wrap items-center gap-2">
          <ListExportMenu
            doctype="DoubleT Deal"
            :filters="{ pipeline: selectedPipeline, stage: selectedStage }"
            :search="searchQuery"
            :tag="selectedTag"
          />
          <Button
            v-if="canManagePlaybooks"
            variant="subtle"
            :label="__('Stage Playbooks')"
            iconLeft="list-checks"
            @click="router.push({ name: 'StagePlaybooks' })"
          />
          <Button
            variant="solid"
            :label="__('Create')"
            iconLeft="plus"
            @click="openDeskCreate"
          />
        </div>
      </template>
    </LayoutHeader>

    <!-- Controls -->
    <div
      class="dt-list-toolbar flex flex-wrap items-center justify-between gap-2 border-b border-outline-gray-2/60 bg-surface-white px-4 py-3 sm:px-5"
    >
      <!-- Left -->
      <div class="flex min-w-0 flex-wrap flex-1 items-center gap-2">
        <!-- Search -->
        <div class="relative w-full sm:w-64">
          <TextInput
            v-model="searchQuery"
            size="md"
            type="search"
            :placeholder="__('Search deals...')"
          >
            <template #prefix>
              <FeatherIcon
                name="search"
                class="h-4 w-4 text-ink-gray-4"
              />
            </template>
          </TextInput>
        </div>

        <!-- Pipeline Filter -->
        <Dropdown :options="pipelineDropdownOptions">
          <template #default="{ open }">
            <Button
              variant="subtle"
              :label="selectedPipelineLabel"
              :iconRight="open ? 'chevron-up' : 'chevron-down'"
            />
          </template>
        </Dropdown>

        <!-- Stage Filter -->
        <Dropdown :options="stageDropdownOptions">
          <template #default="{ open }">
            <Button
              variant="subtle"
              :label="selectedStageLabel"
              :iconRight="open ? 'chevron-up' : 'chevron-down'"
            >
              <template #prefix>
                <FilterIcon class="h-4 w-4" />
              </template>
            </Button>
          </template>
        </Dropdown>

        <!-- Campaign Filter -->
        <Dropdown :options="campaignDropdownOptions">
          <template #default="{ open }">
            <Button
              variant="subtle"
              :label="selectedCampaignLabel"
              :iconRight="open ? 'chevron-up' : 'chevron-down'"
            />
          </template>
        </Dropdown>

        <TagFilterSelect
          v-model="selectedTag"
          doctype="DoubleT Deal"
          @docnames-resolved="taggedDocnames = $event"
        />

        <TeamRegionFilterSelect
          v-model:team="selectedTeam"
          v-model:region="selectedRegion"
          resolve-owners
          @owners-resolved="teamAllowedOwners = $event"
        />

        <SavedViewSelector
          doctype-name="DoubleT Deal"
          :current-filters="{ search: searchQuery, pipeline: selectedPipeline, stage: selectedStage, tag: selectedTag }"
          :view-mode="viewMode"
          @apply-view="applySavedView"
          @clear-view="clearSavedView"
        />

        <!-- Renewal Filter -->
        <Dropdown :options="renewalDropdownOptions">
          <template #default="{ open }">
            <Button
              variant="subtle"
              :label="selectedRenewalLabel"
              :iconRight="open ? 'chevron-up' : 'chevron-down'"
            />
          </template>
        </Dropdown>

        <!-- UTM Filter -->
        <div class="relative w-full sm:w-44">
          <TextInput
            v-model="utmQuery"
            size="md"
            type="search"
            :placeholder="__('Filter UTM...')"
          />
        </div>
      </div>

      <!-- Right -->
      <div class="flex items-center gap-2">
        <!-- View Mode -->
        <div
          class="flex items-center rounded-lg border border-outline-gray-2 bg-surface-white p-1"
        >
          <Button
            icon="list"
            variant="ghost"
            :class="viewMode === 'list' ? 'bg-surface-gray-2' : ''"
            :tooltip="__('List View')"
            :disabled="!!pendingMove"
            @click="setViewMode('list')"
          />

          <Button
            icon="columns"
            variant="ghost"
            :class="viewMode === 'kanban' ? 'bg-surface-gray-2' : ''"
            :tooltip="__('Kanban View')"
            :disabled="!!pendingMove"
            @click="setViewMode('kanban')"
          />
        </div>

        <!-- Refresh -->
        <Button
          :tooltip="__('Refresh')"
          :label="__('Refresh')"
          :icon="RefreshIcon"
          :loading="dealsResource.list.loading"
          :disabled="!!pendingMove"
          @click="reload"
        />
      </div>
    </div>

    <p
      v-if="moveError"
      role="alert"
      class="border-b border-red-200 bg-red-50 px-5 py-2 text-sm text-red-700"
    >
      {{ moveError }}
    </p>

    <!-- Main -->
    <div class="relative flex min-h-0 flex-1 flex-col overflow-hidden">
      <!-- Loading -->
      <div
        v-if="dealsResource.list.loading && !dealsResource.data?.length"
        class="flex h-64 items-center justify-center text-sm text-ink-gray-5"
      >
        <div class="flex items-center gap-2">
          <LoadingIndicator class="size-5" />
          <span>{{ __('Loading deals...') }}</span>
        </div>
      </div>

      <!-- Kanban -->
      <DoubleTDealKanban
        v-else-if="viewMode === 'kanban'"
        :stages="kanbanStages"
        :deals="rawDeals"
        :overdue-counts="overdueCounts"
        @create="openDeskCreate"
        @move="handleDealMove"
      />

      <!-- List -->
      <DealsListView
        v-else-if="filteredRows.length"
        ref="dealsListRef"
        :rows="filteredRows"
        :columns="columns"
        :options="{
          selectable: true,
          showTooltip: true,
          resizeColumn: true,
        }"
        @selectionsChanged="setSelections"
      />

      <!-- Empty -->
      <EmptyState
        v-else
        name="Deals"
        :title="__('No Deals Found')"
        :description="__('No DoubleT deals match the selected criteria.')"
      />
      <div
        v-if="viewMode === 'list' && dealsResource.data?.length && dealsResource.hasNextPage"
        class="flex shrink-0 justify-end border-t border-outline-gray-2 px-4 py-2"
      >
        <Button :label="__('Load More')" :loading="dealsResource.list.loading" @click="loadMore" />
      </div>
    </div>
    <!-- LOST MODAL -->
<div
  v-if="showLostModal"
  class="fixed inset-0 z-[100] flex items-center justify-center bg-black/35 px-4 py-6"
  @click.self="cancelPendingMove"
>
  <div
    class="w-full max-w-[720px] overflow-hidden rounded-2xl bg-white shadow-2xl"
  >
    <!-- Header -->
    <div class="flex items-center gap-4 border-b border-outline-gray-2 px-7 py-6">
      <div
        class="flex size-12 shrink-0 items-center justify-center rounded-xl bg-red-50"
      >
        <FeatherIcon
          name="x-circle"
          class="size-6 text-red-600"
        />
      </div>

      <div>
        <h2 class="text-xl font-semibold text-ink-gray-9">
          {{ __('Mark Deal as Lost') }}
        </h2>

        <p class="mt-1 text-sm text-ink-gray-5">
          {{ __('Enter the reason this deal was lost.') }}
        </p>
      </div>
    </div>

    <!-- Body -->
    <div class="px-7 py-6">
      <label class="mb-2 block text-sm font-medium text-ink-gray-8">
        {{ __('Lost Reason') }}
        <span class="text-red-500">*</span>
      </label>

      <textarea
        v-model="lostReason"
        rows="7"
        autofocus
        maxlength="500"
        class="w-full resize-none rounded-xl border border-outline-gray-2 bg-white px-4 py-3 text-sm text-ink-gray-9 outline-none transition focus:border-red-400 focus:ring-2 focus:ring-red-100"
        :placeholder="__('Example: Budget issue, competitor selected, no response...')"
      />

      <div class="mt-2 flex justify-between text-xs text-ink-gray-4">
        <span>{{ __('Required') }}</span>
        <span>{{ lostReason.length }}/500</span>
      </div>
    </div>

    <!-- Footer -->
    <div
      class="flex items-center justify-end gap-3 border-t border-outline-gray-2 bg-surface-gray-1 px-7 py-5"
    >
      <Button
        :label="__('Cancel')"
        variant="subtle"
        :disabled="savingMove"
        @click="cancelPendingMove"
      />

      <Button
        :label="__('Mark as Lost')"
        variant="solid"
        :loading="savingMove"
        :disabled="savingMove || !lostReason.trim()"
        class="!bg-red-600 !text-white hover:!bg-red-700 disabled:!bg-red-300"
        @click="confirmLost"
      />
    </div>
  </div>
</div>


<!-- WON MODAL -->
<div
  v-if="showWonModal"
  class="fixed inset-0 z-[100] flex items-center justify-center bg-black/35 px-4 py-6"
  @click.self="cancelPendingMove"
>
  <div
    class="w-full max-w-[680px] overflow-hidden rounded-2xl bg-white shadow-2xl"
  >
    <!-- Header -->
    <div class="flex items-center gap-4 border-b border-outline-gray-2 px-7 py-6">
      <div
        class="flex size-12 shrink-0 items-center justify-center rounded-xl bg-green-50"
      >
        <FeatherIcon
          name="check-circle"
          class="size-6 text-green-600"
        />
      </div>

      <div>
        <h2 class="text-xl font-semibold text-ink-gray-9">
          {{ __('Mark Deal as Won') }}
        </h2>

        <p class="mt-1 text-sm text-ink-gray-5">
          {{ __('Confirm that this deal has been successfully closed.') }}
        </p>
      </div>
    </div>

    <!-- Body -->
    <div class="px-7 py-6">
      <div
        class="rounded-xl border border-green-200 bg-green-50 px-5 py-4"
      >
        <div class="flex items-start gap-3">
          <FeatherIcon
            name="check"
            class="mt-0.5 size-5 shrink-0 text-green-600"
          />

          <div>
            <div class="text-sm font-medium text-green-900">
              {{ __('Deal completed successfully') }}
            </div>

            <div class="mt-1 text-sm leading-5 text-green-700">
              {{
                __('The deal will move to Won and the won date will be recorded automatically.')
              }}
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Footer -->
    <div
      class="flex items-center justify-end gap-3 border-t border-outline-gray-2 bg-surface-gray-1 px-7 py-5"
    >
      <Button
        :label="__('Cancel')"
        variant="subtle"
        :disabled="savingMove"
        @click="cancelPendingMove"
      />

      <Button
        :label="__('Mark as Won')"
        variant="solid"
        :loading="savingMove"
        :disabled="savingMove"
        class="!bg-green-600 !text-white hover:!bg-green-700"
        @click="confirmWon"
      />
    </div>
  </div>
</div>

 
    
    <DealCreateModal
      v-model="showCreateDeal"
      :initial-pipeline="createModalContext.pipeline"
      :initial-stage="createModalContext.stage"
      @created="handleDealCreated"
    />

    <BulkActionBar
      doctype="DoubleT Deal"
      :selected-names="selectedNames"
      :can-delete="bulkOptions.can_delete"
      :can-assign-owner="bulkOptions.can_assign_owner"
      :owners="bulkOptions.owners"
      :statuses="filteredBulkStatuses"
      :loading-options="loadingOptions"
      :running="runningBulk"
      :max-records="bulkOptions.max_records"
      :result="bulkResult"
      :error-message="bulkError"
      @clear="clearDealSelections"
      @execute="runBulkAction"
      @dismiss-result="clearResult"
    />

    <StageRequiredFieldsModal
      v-model="showRequiredFieldsModal"
      :deal-name="requiredFieldsContext.dealName"
      :target-stage="requiredFieldsContext.targetStage"
      :target-stage-name="requiredFieldsContext.targetStageName"
      :missing-fields="requiredFieldsContext.missingFields"
      :show-open-deal-button="true"
      @saved="onRequiredFieldsSaved"
      @cancel="cancelRequiredFieldsMove"
      @open-deal="openDealFromRequiredModal"
    />
  </div>
</template>

<script setup>
import {
  ref,
  computed,
  watch,
  onMounted,
} from 'vue'
import { matchesUtmQuery } from '@/utils/campaigns'
import { dealNamesKey, normalizeOverdueCounts } from '@/utils/dealOverdue'
import {
  filterStagesByPipeline,
  formatStageWithPipeline,
  isStageInPipeline,
  pickDefaultPipeline,
} from '@/utils/pipelines'
import DealCreateModal from '@/components/Modals/DealCreateModal.vue'
import BulkActionBar from '@/components/BulkActionBar.vue'
import StageRequiredFieldsModal from '@/components/Deal/StageRequiredFieldsModal.vue'

import {
  Button,
  TextInput,
  Dropdown,
  FeatherIcon,
  call,
} from 'frappe-ui'

import {
  useRoute,
  useRouter,
} from 'vue-router'

import LayoutHeader from '@/components/LayoutHeader.vue'
import ViewBreadcrumbs from '@/components/ViewBreadcrumbs.vue'
import DealsListView from '@/components/ListViews/FrappeDealsListView.vue'
import DoubleTDealKanban from '@/components/DoubleTDealKanban.vue'
import EmptyState from '@/components/ListViews/EmptyState.vue'

import FilterIcon from '@/components/Icons/FilterIcon.vue'
import RefreshIcon from '@/components/Icons/RefreshIcon.vue'
import LoadingIndicator from '@/components/Icons/LoadingIndicator.vue'

import {
  useDoubleTDeals,
} from '@/composables/useDoubleTDeals'
import { useBulkActions } from '@/composables/useBulkActions'
import TagFilterSelect from '@/components/Common/TagFilterSelect.vue'
import TeamRegionFilterSelect from '@/components/Common/TeamRegionFilterSelect.vue'
import { filterRecordsByAllowedOwners } from '@/utils/teamScope'
import SavedViewSelector from '@/components/SavedViewSelector.vue'
import ListExportMenu from '@/components/ListExportMenu.vue'

const route = useRoute()
const router = useRouter()
const canManagePlaybooks = ref(false)
const dealsListRef = ref(null)

function clearDealSelections() {
  dealsListRef.value?.clearSelections?.()
  setSelections([])
}

const {
  selectedNames,
  bulkOptions,
  loadingOptions,
  runningBulk,
  bulkResult,
  bulkError,
  setSelections,
  clearResult,
  runBulkAction,
} = useBulkActions('DoubleT Deal', {
  onAfterSuccess: async () => {
    clearDealSelections()
    await reload()
  },
})

const VIEW_STORAGE_KEY =
  'doublet-deals-view-mode'

/*
 * Ưu tiên:
 * 1. query ?view=kanban
 * 2. view đã lưu trước đó
 * 3. list
 */
const storedView =
  window.localStorage.getItem(
    VIEW_STORAGE_KEY,
  )

const initialView =
  route.query.view === 'kanban'
    ? 'kanban'
    : storedView === 'kanban'
      ? 'kanban'
      : 'list'

const viewMode = ref(initialView)

const {
  pipelines,
  defaultPipeline,
  pipelinesMap,
  pipelinesLoaded,
  stages,
  dealsResource,
  dealsWithLabels,
  columns,
  rows,
  reload,
  loadMore,
} = useDoubleTDeals(() => ({
  lifecycle: route.query.lifecycle,
  pipeline: route.query.pipeline || '',
  useDefaultPipelineWhenEmpty: viewMode.value === 'kanban',
  stage: route.query.stage,
  campaign: route.query.campaign,
  utmSource: route.query.utm_source,
  utmCampaign: route.query.utm_campaign,
  creationStart: route.query.creation_start,
  creationEnd: route.query.creation_end,
  dealOwner: route.query.deal_owner,
  renewal: route.query.renewal,
}))

const searchQuery = ref('')
const utmQuery = ref(String(route.query.utm || ''))
const campaigns = ref([])
const overdueCounts = ref({})
const selectedPipeline = computed(() => route.query.pipeline || '')
const selectedStage = computed(() => route.query.stage || '')
const selectedCampaign = computed(() => route.query.campaign || '')

const effectivePipelineFilter = computed(() => {
  if (selectedPipeline.value) return selectedPipeline.value
  if (viewMode.value === 'kanban') {
    return defaultPipeline.value || pickDefaultPipeline(pipelines.value)
  }
  return ''
})

const kanbanStages = computed(() =>
  filterStagesByPipeline(stages.value, effectivePipelineFilter.value)
)

const filteredBulkStatuses = computed(() => {
  const list = bulkOptions.value?.statuses || []
  if (selectedPipeline.value) {
    return list.filter((s) => !s.pipeline || s.pipeline === selectedPipeline.value)
  }
  return list.map((s) => ({
    ...s,
    label: s.pipeline_name ? `${s.label} (${s.pipeline_name})` : s.label,
  }))
})

function setPipeline(pipeline) {
  const query = { ...route.query }
  if (pipeline) query.pipeline = pipeline
  else delete query.pipeline
  if (query.stage && pipeline && !isStageInPipeline(query.stage, stages.value, pipeline)) {
    delete query.stage
  }
  router.replace({ query })
  clearDealSelections()
}

const pipelineDropdownOptions = computed(() => {
  const items = []
  if (viewMode.value !== 'kanban') {
    items.push({ label: __('All Pipelines'), onClick: () => setPipeline('') })
  }
  pipelines.value.forEach((p) => {
    items.push({
      label: p.pipeline_name || p.name,
      onClick: () => setPipeline(p.name),
    })
  })
  return items
})

const selectedPipelineLabel = computed(() => {
  const active = effectivePipelineFilter.value
  if (!active) return __('All Pipelines')
  return pipelinesMap.value[active]?.pipeline_name || active
})

onMounted(async () => {
  call('doublet_crm.api.stage_playbook.list_stage_playbooks')
    .then((res) => {
      canManagePlaybooks.value = Boolean(res?.can_manage)
    })
    .catch(() => {
      canManagePlaybooks.value = false
    })
  try {
    campaigns.value =
      (await call('frappe.client.get_list', {
        doctype: 'DoubleT Campaign',
        fields: ['name', 'campaign_name', 'campaign_code'],
        order_by: 'modified desc',
        limit_page_length: 200,
      })) || []
  } catch {
    campaigns.value = []
  }
})

function setCampaign(campaign) {
  const query = { ...route.query }
  if (campaign) query.campaign = campaign
  else delete query.campaign
  router.replace({ query })
}

const campaignDropdownOptions = computed(() => [
  { label: __('All Campaigns'), onClick: () => setCampaign('') },
  ...campaigns.value.map((c) => ({
    label: c.campaign_name || c.name,
    onClick: () => setCampaign(c.name),
  })),
])

const selectedCampaignLabel = computed(() => {
  if (!selectedCampaign.value) return __('All Campaigns')
  const match = campaigns.value.find((c) => c.name === selectedCampaign.value)
  return match?.campaign_name || selectedCampaign.value
})

const selectedRenewal = computed(() => route.query.renewal || '')

function setRenewal(renewal) {
  const query = { ...route.query }
  if (renewal) query.renewal = renewal
  else delete query.renewal
  router.replace({ query })
}

const renewalDropdownOptions = computed(() => [
  { label: __('All Deals'), onClick: () => setRenewal('') },
  { label: __('Recurring Deals'), onClick: () => setRenewal('recurring') },
  { label: __('Renewed Deals'), onClick: () => setRenewal('renewed') },
])

const selectedRenewalLabel = computed(() => {
  if (selectedRenewal.value === 'recurring') return __('Recurring Deals')
  if (selectedRenewal.value === 'renewed') return __('Renewed Deals')
  return __('All Deals')
})

const pendingMove = ref(null)
const selectedTag = ref('')
const taggedDocnames = ref(null)
const selectedTeam = ref('')
const selectedRegion = ref('')
const teamAllowedOwners = ref(null)

const showCreateDeal = ref(false)
const showLostModal = ref(false)
const showWonModal = ref(false)
const showRequiredFieldsModal = ref(false)
const requiredFieldsContext = ref({
  dealName: '',
  targetStage: '',
  targetStageName: '',
  missingFields: [],
})

const lostReason = ref('')
const savingMove = ref(false)
const moveError = ref('')

function applySavedView(view) {
  const f = view?.filters || {}
  searchQuery.value = f.search || ''
  selectedTag.value = f.tag || ''
  const nextQuery = { ...route.query }
  if (f.pipeline) {
    nextQuery.pipeline = f.pipeline
  } else {
    delete nextQuery.pipeline
  }
  if (f.stage) {
    nextQuery.stage = f.stage
  } else {
    delete nextQuery.stage
  }
  router.replace({ query: nextQuery })
  if (view?.view_mode && (view.view_mode === 'list' || view.view_mode === 'kanban')) {
    setViewMode(view.view_mode)
  }
  clearDealSelections()
}

function clearSavedView() {
  searchQuery.value = ''
  selectedTag.value = ''
  const nextQuery = { ...route.query }
  delete nextQuery.pipeline
  delete nextQuery.stage
  router.replace({ query: nextQuery })
  clearDealSelections()
}

/*
 * List / Kanban
 */
function setViewMode(mode) {
  viewMode.value = mode
  if (mode === 'kanban') {
    clearDealSelections()
  }

  window.localStorage.setItem(
    VIEW_STORAGE_KEY,
    mode,
  )

  const query = {
    ...route.query,
  }

  if (mode === 'kanban') {
    query.view = 'kanban'
    if (!query.pipeline) {
      const def = defaultPipeline.value || pickDefaultPipeline(pipelines.value)
      if (def) query.pipeline = def
    }
  } else {
    delete query.view
  }

  router.replace({
    query,
  })
}

/*
 * Stage Filter
 */
function setStage(stage) {
  const query = { ...route.query }
  if (stage) query.stage = stage
  else delete query.stage
  router.replace({ query })
}

const visibleStageOptions = computed(() =>
  filterStagesByPipeline(stages.value, effectivePipelineFilter.value)
)

const stageDropdownOptions = computed(() => [
  { label: __('All Stages'), onClick: () => setStage('') },
  ...visibleStageOptions.value.map((stage) => ({
    label: formatStageWithPipeline(stage, pipelinesMap.value, !effectivePipelineFilter.value),
    onClick: () => setStage(stage.name),
  })),
])

const selectedStageLabel =
  computed(() => {
    if (!selectedStage.value) {
      return __('All Stages')
    }

    const stage =
      stages.value.find(
        (item) =>
          item.name ===
          selectedStage.value,
      )

    return (
      stage?.stage_name ||
      stage?.name ||
      selectedStage.value ||
      __('All Stages')
    )
  })

/*
 * Raw Deals dành cho Kanban
 */
const rawDeals = computed(() => {
  let result = dealsWithLabels.value

  if (utmQuery.value.trim()) {
    result = result.filter((deal) => matchesUtmQuery(deal, utmQuery.value))
  }

  const query =
    searchQuery.value
      .trim()
      .toLowerCase()

  if (query) {
    result = result.filter(
      (deal) => {
        return (
          String(
            deal.deal_title || '',
          )
            .toLowerCase()
            .includes(query) ||
          String(
            deal.company || '',
          )
            .toLowerCase()
            .includes(query) ||
          String(
            deal.contact || '',
          )
            .toLowerCase()
            .includes(query) ||
          String(
            deal.name || '',
          )
            .toLowerCase()
            .includes(query)
        )
      },
    )
  }

  return result
})

watch(
  [() => viewMode.value === 'kanban', () => dealNamesKey(rawDeals.value)],
  async ([isKanban, namesKey], _, onCleanup) => {
    let stale = false
    onCleanup(() => { stale = true })

    if (!isKanban) return
    const names = JSON.parse(namesKey)
    if (!names.length) {
      overdueCounts.value = {}
      return
    }

    try {
      const res = await call('doublet_crm.kanban.get_overdue_task_counts', {
        deals: names,
      })
      if (!stale) {
        overdueCounts.value = normalizeOverdueCounts(res)
      }
    } catch {
      if (!stale) overdueCounts.value = {}
    }
  },
  { immediate: true },
)

/*
 * List View
 */
const filteredRows =
  computed(() => {
    const allowedNames =
      new Set(
        rawDeals.value.map(
          (deal) => deal.name,
        ),
      )

    let list = rows.value.filter(
      (row) =>
        allowedNames.has(
          row.name,
        ),
    )
    if (taggedDocnames.value !== null) {
      const tagged = new Set(taggedDocnames.value)
      list = list.filter((row) => tagged.has(row.name))
    }
    if (teamAllowedOwners.value !== null) {
      list = filterRecordsByAllowedOwners(list, teamAllowedOwners.value, 'deal_owner')
    }
    return list
  })

async function handleDealMove(move) {
  const targetStage = stages.value.find((stage) => stage.name === move.to)
  if (!targetStage || pendingMove.value) {
    move.settle(false)
    return
  }

  pendingMove.value = move
  moveError.value = ''
  lostReason.value = ''

  try {
    const reqCheck = await call('doublet_crm.api.stage_rules.check_deal_stage_requirements', {
      deal: move.item,
      target_stage: move.to,
    })
    if (reqCheck && !reqCheck.eligible) {
      requiredFieldsContext.value = {
        dealName: move.item,
        targetStage: move.to,
        targetStageName: reqCheck.target_stage_name || targetStage.stage_name || move.to,
        missingFields: reqCheck.missing_fields || [],
      }
      showRequiredFieldsModal.value = true
      return
    }
  } catch (err) {
    moveError.value = err?.message || __('Could not verify stage requirements.')
    finishDealMove(false)
    return
  }

  const stageType = String(targetStage.stage_type || '').toUpperCase()

  if (stageType === 'LOST') {
    showLostModal.value = true
    return
  }

  if (stageType === 'WON') {
    showWonModal.value = true
    return
  }

  await saveDealMove(move)
}

async function saveDealMove(move, reason = null) {
  if (!move || savingMove.value) return

  savingMove.value = true
  let confirmed = false
  try {
    const result = await call('doublet_crm.api.update_deal_stage', {
      deal_name: move.item,
      stage: move.to,
      lost_reason: reason,
    })

    const deal = dealsResource.data?.find((item) => item.name === move.item)
    if (deal) {
      Object.assign(deal, { stage: move.to, lost_reason: reason }, result)
    }
    confirmed = true
  } catch (error) {
    moveError.value = error?.message || __('Could not update the deal stage.')
  } finally {
    finishDealMove(confirmed)
    savingMove.value = false
  }
}

async function confirmLost() {
  const reason = lostReason.value.trim()
  if (reason) await saveDealMove(pendingMove.value, reason)
}

async function confirmWon() {
  await saveDealMove(pendingMove.value)
}

function cancelPendingMove() {
  if (!savingMove.value) finishDealMove(false)
}

function onRequiredFieldsSaved(result) {
  const move = pendingMove.value
  const deal = dealsResource.data?.find((item) => item.name === move?.item)
  if (deal && move) {
    Object.assign(deal, { stage: move.to }, result || {})
  }
  showRequiredFieldsModal.value = false
  finishDealMove(true)
}

function cancelRequiredFieldsMove() {
  showRequiredFieldsModal.value = false
  finishDealMove(false)
}

function openDealFromRequiredModal(dealName) {
  showRequiredFieldsModal.value = false
  finishDealMove(false)
  if (dealName) {
    router.push({ name: 'DealDetail', params: { dealId: dealName } })
  }
}

function finishDealMove(confirmed) {
  const move = pendingMove.value
  pendingMove.value = null
  showLostModal.value = false
  showWonModal.value = false
  lostReason.value = ''
  move?.settle(confirmed)
}

/*
 * Create Deal
 */
const createModalContext = ref({ pipeline: '', stage: '' })

function openDeskCreate(column = null) {
  createModalContext.value = {
    pipeline: column?.pipeline || effectivePipelineFilter.value || '',
    stage: column?.name || '',
  }
  showCreateDeal.value = true
}

function handleDealCreated(deal) {
  reload()
  if (deal?.name) {
    router.push({ name: 'DealDetail', params: { dealId: deal.name } })
  }
}
</script>
