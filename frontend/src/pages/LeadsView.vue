<template>
  <div class="flex h-full flex-col overflow-hidden bg-surface-white">

    <LayoutHeader>
      <template #left-header>
        <ViewBreadcrumbs routeName="Leads" />
      </template>

      <template #right-header>
        <div class="flex flex-wrap items-center gap-2">
          <ListExportMenu
            doctype="DoubleT Lead"
            :filters="currentExportFilters"
            :search="searchQuery"
            :tag="selectedTag"
          />
          <Button
            variant="subtle"
            :label="__('Import')"
            iconLeft="upload"
            @click="showImportModal = true"
          />
          <Button
            variant="subtle"
            :label="__('Assignment Rules')"
            iconLeft="git-branch"
            @click="router.push({ name: 'LeadAssignmentRules' })"
          />
          <Button
            variant="solid"
            :label="__('Create')"
            iconLeft="plus"
            @click="showCreateLead = true"
          />
        </div>
      </template>
    </LayoutHeader>

    <!-- Controls -->
    <div
      class="dt-list-toolbar flex flex-wrap items-center justify-between gap-2 border-b border-outline-gray-2/60 bg-surface-white px-4 py-3 sm:px-5"
    >
      <div class="flex min-w-0 flex-wrap flex-1 items-center gap-2">

        <!-- Search -->
        <div class="relative w-full sm:w-64">
          <TextInput
            v-model="searchQuery"
            size="md"
            type="search"
            :placeholder="__('Search leads...')"
          >
            <template #prefix>
              <FeatherIcon
                name="search"
                class="h-4 w-4 text-ink-gray-4"
              />
            </template>
          </TextInput>
        </div>

        <!-- Status -->
        <Dropdown :options="statusDropdownOptions">
          <template #default="{ open }">
            <Button
              variant="subtle"
              :label="
                selectedStatus
                  ? __(selectedStatus)
                  : __('All Statuses')
              "
              :iconRight="
                open ? 'chevron-up' : 'chevron-down'
              "
            >
              <template #prefix>
                <FilterIcon class="h-4 w-4" />
              </template>
            </Button>
          </template>
        </Dropdown>

        <!-- Source -->
        <Dropdown :options="sourceDropdownOptions">
          <template #default="{ open }">
            <Button
              variant="subtle"
              :label="
                selectedSource === '__none__'
                  ? __('No source')
                  : (selectedSource ? selectedSource : __('All Sources'))
              "
              :iconRight="
                open ? 'chevron-up' : 'chevron-down'
              "
            />
          </template>
        </Dropdown>

        <!-- Campaign -->
        <Dropdown :options="campaignDropdownOptions">
          <template #default="{ open }">
            <Button
              variant="subtle"
              :label="selectedCampaignLabel"
              :iconRight="
                open ? 'chevron-up' : 'chevron-down'
              "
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

        <TagFilterSelect
          v-model="selectedTag"
          doctype="DoubleT Lead"
          @docnames-resolved="taggedDocnames = $event"
        />

        <TeamRegionFilterSelect
          v-model:team="selectedTeam"
          v-model:region="selectedRegion"
          resolve-owners
          @owners-resolved="teamAllowedOwners = $event"
        />

        <SavedViewSelector
          doctype-name="DoubleT Lead"
          :current-filters="currentSavedViewFilters"
          @apply-view="applySavedView"
          @clear-view="clearSavedView"
        />

      </div>

      <!-- Refresh -->
      <div class="flex items-center gap-2">
        <Button
          :tooltip="__('Refresh')"
          :icon="RefreshIcon"
          :loading="leadsResource.loading"
          @click="reload"
        />
      </div>
    </div>

    <!-- List -->
    <div class="relative flex-1 overflow-hidden">

      <div
        v-if="
          leadsResource.loading &&
          !filteredRows.length
        "
        class="flex h-64 items-center justify-center text-sm text-ink-gray-5"
      >
        <div class="flex items-center gap-2">
          <LoadingIndicator class="size-5" />
          <span>{{ __('Loading leads...') }}</span>
        </div>
      </div>

      <LeadsListView
        v-else-if="filteredRows.length"
        ref="leadsListRef"
        :rows="filteredRows"
        :columns="columns"
        :options="{
          selectable: true,
          showTooltip: true,
          resizeColumn: true,
          rowCount: filteredRows.length,
          totalCount: selectedSource || selectedStatus || selectedTag || selectedTeam || selectedRegion || utmQuery.trim() ? filteredRows.length : totalCount,
        }"
        @loadMore="loadMore"
        @selectionsChanged="setSelections"
      />

      <EmptyState
        v-else
        name="Leads"
        :title="__('No Leads Found')"
        :description="
          __('No DoubleT leads match the selected criteria.')
        "
      />
    </div>
        <LeadCreateModal
      v-model="showCreateLead"
      @created="handleLeadCreated"
    />

    <BulkActionBar
      doctype="DoubleT Lead"
      :selected-names="selectedNames"
      :can-delete="bulkOptions.can_delete"
      :can-assign-owner="bulkOptions.can_assign_owner"
      :owners="bulkOptions.owners"
      :statuses="bulkOptions.statuses"
      :loading-options="loadingOptions"
      :running="runningBulk"
      :max-records="bulkOptions.max_records"
      :result="bulkResult"
      :error-message="bulkError"
      @clear="clearLeadSelections"
      @execute="runBulkAction"
      @dismiss-result="clearResult"
    />

    <DataImportModal
      v-model="showImportModal"
      doctype="DoubleT Lead"
      @imported="reload"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { matchesUtmQuery } from '@/utils/campaigns'

import LayoutHeader from '@/components/LayoutHeader.vue'
import ViewBreadcrumbs from '@/components/ViewBreadcrumbs.vue'
import LeadCreateModal from '@/components/Modals/LeadCreateModal.vue'
import LeadsListView from '@/components/ListViews/FrappeLeadsListView.vue'
import EmptyState from '@/components/ListViews/EmptyState.vue'
import BulkActionBar from '@/components/BulkActionBar.vue'

import FilterIcon from '@/components/Icons/FilterIcon.vue'
import RefreshIcon from '@/components/Icons/RefreshIcon.vue'
import LoadingIndicator from '@/components/Icons/LoadingIndicator.vue'

import { useDoubleTLeads } from '@/composables/useDoubleTLeads'
import { useBulkActions } from '@/composables/useBulkActions'
import TagFilterSelect from '@/components/Common/TagFilterSelect.vue'
import TeamRegionFilterSelect from '@/components/Common/TeamRegionFilterSelect.vue'
import { filterRecordsByAllowedOwners } from '@/utils/teamScope'
import SavedViewSelector from '@/components/SavedViewSelector.vue'
import DataImportModal from '@/components/DataImportModal.vue'
import ListExportMenu from '@/components/ListExportMenu.vue'

import {
  Button,
  TextInput,
  Dropdown,
  FeatherIcon,
  call,
} from 'frappe-ui'

const route = useRoute()
const router = useRouter()

const {
  leadsResource,
  columns,
  rows,
  totalCount,
  reload,
  loadMore,
} = useDoubleTLeads(() => ({
  campaign: route.query.campaign,
  utmSource: route.query.utm_source,
  utmCampaign: route.query.utm_campaign,
}))

const searchQuery = ref('')
const utmQuery = ref(String(route.query.utm || ''))
const selectedStatus = ref('')
const selectedSource = ref(route.query.source != null ? String(route.query.source) : '')
const selectedTag = ref('')
const taggedDocnames = ref(null)
const selectedTeam = ref('')
const selectedRegion = ref('')
const teamAllowedOwners = ref(null)
const campaigns = ref([])
const selectedCampaign = computed(() => route.query.campaign || '')
const showCreateLead = ref(false)
const showImportModal = ref(false)
const leadsListRef = ref(null)

const currentSavedViewFilters = computed(() => ({
  search: searchQuery.value,
  status: selectedStatus.value,
  source: selectedSource.value,
  tag: selectedTag.value,
}))

const currentExportFilters = computed(() => ({
  status: selectedStatus.value,
  source: selectedSource.value,
}))

function applySavedView(view) {
  const f = view?.filters || {}
  searchQuery.value = f.search || ''
  selectedStatus.value = f.status || ''
  selectedSource.value = f.source || ''
  selectedTag.value = f.tag || ''
  clearLeadSelections()
}

function clearSavedView() {
  searchQuery.value = ''
  selectedStatus.value = ''
  selectedSource.value = ''
  selectedTag.value = ''
  selectedTeam.value = ''
  selectedRegion.value = ''
  clearLeadSelections()
}

function clearLeadSelections() {
  leadsListRef.value?.clearSelections?.()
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
} = useBulkActions('DoubleT Lead', {
  onAfterSuccess: async () => {
    clearLeadSelections()
    await reload()
  },
})

onMounted(async () => {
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

const statuses = [
  'NEW',
  'CONTACTED',
  'NURTURE',
  'QUALIFIED',
  'CONVERTED',
  'UNQUALIFIED',
  'JUNK',
]

const statusDropdownOptions = computed(() => {
  return [
    {
      label: __('All Statuses'),
      onClick: () => {
        selectedStatus.value = ''
      },
    },

    ...statuses.map((status) => ({
      label: status,
      onClick: () => {
        selectedStatus.value = status
      },
    })),
  ]
})

const availableSources = computed(() => {
  return [
    ...new Set(
      rows.value
        .map((row) => row.source)
        .filter(
          (value) =>
            value &&
            value !== '-'
        )
    ),
  ]
})

const sourceDropdownOptions = computed(() => {
  return [
    {
      label: __('All Sources'),
      onClick: () => {
        selectedSource.value = ''
      },
    },

    ...availableSources.value.map((source) => ({
      label: source,
      onClick: () => {
        selectedSource.value = source
      },
    })),
  ]
})

const filteredRows = computed(() => {
  let result = rows.value

  if (selectedStatus.value) {
    result = result.filter(
      (row) =>
        row.status?.label === selectedStatus.value
    )
  }

  if (selectedSource.value) {
    if (selectedSource.value === '__none__') {
      result = result.filter(
        (row) => !row.source || row.source === '-',
      )
    } else {
      result = result.filter(
        (row) =>
          row.source === selectedSource.value
      )
    }
  }

  if (utmQuery.value.trim()) {
    result = result.filter((row) => matchesUtmQuery(row, utmQuery.value))
  }

  if (taggedDocnames.value !== null) {
    const allowed = new Set(taggedDocnames.value)
    result = result.filter((row) => allowed.has(row.name))
  }

  if (teamAllowedOwners.value !== null) {
    result = filterRecordsByAllowedOwners(result, teamAllowedOwners.value, 'lead_owner')
  }

  if (searchQuery.value.trim()) {
    const query =
      searchQuery.value
        .trim()
        .toLowerCase()

    result = result.filter((row) => {
      return (
        String(row.full_name || '')
          .toLowerCase()
          .includes(query) ||

        String(row.email || '')
          .toLowerCase()
          .includes(query) ||

        String(row.company_name || '')
          .toLowerCase()
          .includes(query) ||

        String(row.phone || '')
          .toLowerCase()
          .includes(query) ||

        String(row.name || '')
          .toLowerCase()
          .includes(query)
      )
    })
  }

  return result
})

async function handleLeadCreated() {
  await reload()
}
</script>
