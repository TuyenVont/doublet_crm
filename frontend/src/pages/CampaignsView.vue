<template>
  <div class="flex h-full flex-col overflow-hidden bg-gray-50/70">
    <LayoutHeader class="bg-surface-white">
      <template #left-header>
        <ViewBreadcrumbs routeName="Campaigns" />
      </template>

      <template #right-header>
        <Button
          v-if="permissions.create"
          variant="solid"
          class="active:scale-[0.98] transition-transform duration-150"
          :label="__('Create Campaign')"
          iconLeft="plus"
          @click="openCreate"
        />
      </template>
    </LayoutHeader>

    <div v-if="loadError" class="flex-1 overflow-y-auto p-5">
      <RecordLoadError
        :error="loadError"
        entity="Campaigns"
        list-route="Deals"
        @retry="load"
      />
    </div>

    <div v-else class="flex min-h-0 flex-1 flex-col overflow-hidden">
      <!-- KPI Summary Cards (Skeleton-guarded against layout shift) -->
      <div class="grid grid-cols-2 gap-3 border-b border-outline-gray-2/70 bg-gray-50/70 px-4 py-4 sm:px-5 lg:grid-cols-5">
        <template v-if="loading && !campaigns.length">
          <div
            v-for="n in 5"
            :key="`kpi-skel-${n}`"
            class="h-[88px] animate-pulse rounded-xl border border-outline-gray-2 bg-surface-white p-3.5 shadow-[0_1px_2px_rgba(0,0,0,0.03)]"
            :class="n === 5 ? 'col-span-2 lg:col-span-1' : ''"
          >
            <div class="flex items-center justify-between">
              <div class="h-3 w-24 rounded bg-gray-200/80" />
              <div class="size-7 rounded-lg bg-gray-100" />
            </div>
            <div class="mt-3 h-6 w-16 rounded bg-gray-200" />
          </div>
        </template>

        <template v-else>
          <div class="rounded-xl border border-outline-gray-2 bg-surface-white p-3.5 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
            <div class="flex items-center justify-between gap-2">
              <span class="text-xs font-medium text-ink-gray-5">{{ __('Total Campaigns') }}</span>
              <span class="flex size-7 shrink-0 items-center justify-center rounded-lg bg-gray-100 text-ink-gray-6">
                <FeatherIcon name="target" class="size-3.5" />
              </span>
            </div>
            <div class="mt-2 flex items-baseline gap-2">
              <span class="text-xl font-semibold tabular-nums text-ink-gray-9">
                {{ summary.total_campaigns }}
              </span>
              <span class="text-xs tabular-nums text-ink-gray-5">
                {{ summary.active_campaigns }} {{ __('active') }}
              </span>
            </div>
          </div>

          <div class="rounded-xl border border-outline-gray-2 bg-surface-white p-3.5 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
            <div class="flex items-center justify-between gap-2">
              <span class="text-xs font-medium text-ink-gray-5">{{ __('Attributed Leads') }}</span>
              <span class="flex size-7 shrink-0 items-center justify-center rounded-lg bg-blue-50 text-blue-600">
                <FeatherIcon name="users" class="size-3.5" />
              </span>
            </div>
            <div class="mt-2 text-xl font-semibold tabular-nums text-ink-gray-9">
              {{ summary.total_leads }}
            </div>
          </div>

          <div class="rounded-xl border border-outline-gray-2 bg-surface-white p-3.5 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
            <div class="flex items-center justify-between gap-2">
              <span class="text-xs font-medium text-ink-gray-5">{{ __('Attributed Deals') }}</span>
              <span class="flex size-7 shrink-0 items-center justify-center rounded-lg bg-violet-50 text-violet-600">
                <FeatherIcon name="briefcase" class="size-3.5" />
              </span>
            </div>
            <div class="mt-2 flex items-baseline gap-2">
              <span class="text-xl font-semibold tabular-nums text-ink-gray-9">
                {{ summary.total_deals }}
              </span>
              <span class="text-xs tabular-nums text-ink-gray-5">
                {{ summary.won_deals }} {{ __('won') }}
              </span>
            </div>
          </div>

          <div class="rounded-xl border border-outline-gray-2 bg-surface-white p-3.5 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
            <div class="flex items-center justify-between gap-2">
              <span class="text-xs font-medium text-ink-gray-5">{{ __('Lead → Deal Rate') }}</span>
              <span class="flex size-7 shrink-0 items-center justify-center rounded-lg bg-emerald-50 text-emerald-600">
                <FeatherIcon name="trending-up" class="size-3.5" />
              </span>
            </div>
            <div class="mt-2 flex items-baseline gap-2">
              <span class="text-xl font-semibold tabular-nums text-emerald-700">
                {{ leadToDealRate }}
              </span>
              <span class="text-xs text-ink-gray-5">{{ __('conversion') }}</span>
            </div>
          </div>

          <div class="col-span-2 rounded-xl border border-outline-gray-2 bg-surface-white p-3.5 shadow-[0_1px_2px_rgba(0,0,0,0.03)] lg:col-span-1">
            <div class="flex items-center justify-between gap-2">
              <span class="text-xs font-medium text-ink-gray-5">{{ __('Deal Value & ROI') }}</span>
              <span class="flex size-7 shrink-0 items-center justify-center rounded-lg bg-amber-50 text-amber-600">
                <FeatherIcon name="dollar-sign" class="size-3.5" />
              </span>
            </div>
            <div class="mt-2 flex items-baseline justify-between gap-2">
              <span class="truncate text-xl font-semibold tabular-nums text-ink-gray-9">
                {{ formatMoney(summary.total_deal_value) }}
              </span>
              <span
                v-if="overallRoiLabel"
                class="shrink-0 rounded-md bg-emerald-50 px-1.5 py-0.5 text-[11px] font-medium tabular-nums text-emerald-700"
              >
                {{ overallRoiLabel }}
              </span>
            </div>
          </div>
        </template>
      </div>

      <!-- Controls -->
      <div class="flex flex-wrap items-center justify-between gap-2 border-b border-outline-gray-2/70 bg-surface-white px-4 py-3 sm:px-5">
        <div class="flex flex-wrap flex-1 items-center gap-2 min-w-0">
          <div class="relative w-full sm:w-64">
            <TextInput
              v-model="searchQuery"
              size="md"
              type="search"
              :placeholder="__('Search campaigns...')"
            >
              <template #prefix>
                <FeatherIcon name="search" class="h-4 w-4 text-ink-gray-4" />
              </template>
            </TextInput>
          </div>

          <Dropdown :options="statusDropdownOptions">
            <template #default="{ open }">
              <Button
                variant="subtle"
                :label="selectedStatus ? __(selectedStatus) : __('All Statuses')"
                :iconRight="open ? 'chevron-up' : 'chevron-down'"
              >
                <template #prefix>
                  <FilterIcon class="h-4 w-4" />
                </template>
              </Button>
            </template>
          </Dropdown>
        </div>

        <div class="flex items-center gap-2">
          <Button
            :tooltip="__('Refresh')"
            :icon="RefreshIcon"
            :loading="loading"
            @click="load"
          />
        </div>
      </div>

      <!-- Content Area -->
      <div class="relative flex-1 overflow-auto p-4 sm:p-5">
        <!-- Skeleton Table (prevents layout shift) -->
        <div
          v-if="loading && !campaigns.length"
          class="overflow-hidden rounded-xl border border-outline-gray-2 bg-surface-white shadow-[0_1px_2px_rgba(0,0,0,0.03)]"
        >
          <div class="border-b border-outline-gray-2 bg-surface-gray-1 px-4 py-3">
            <div class="h-3 w-48 animate-pulse rounded bg-gray-200" />
          </div>
          <div class="divide-y divide-outline-gray-2/70">
            <div
              v-for="r in 4"
              :key="`row-skel-${r}`"
              class="flex items-center justify-between gap-4 px-4 py-3.5"
            >
              <div class="space-y-1.5">
                <div class="h-4 w-44 animate-pulse rounded bg-gray-200" />
                <div class="h-3 w-28 animate-pulse rounded bg-gray-100" />
              </div>
              <div class="h-5 w-16 animate-pulse rounded-full bg-gray-100" />
              <div class="hidden h-4 w-24 animate-pulse rounded bg-gray-100 md:block" />
              <div class="h-4 w-20 animate-pulse rounded bg-gray-200" />
            </div>
          </div>
        </div>

        <template v-else-if="campaigns.length">
          <!-- Mobile Card List (< 640px) -->
          <div class="space-y-3 sm:hidden">
            <div
              v-for="row in campaigns"
              :key="`m-${row.name}`"
              class="rounded-xl border border-outline-gray-2 bg-surface-white p-4 shadow-[0_1px_2px_rgba(0,0,0,0.03)]"
            >
              <div class="flex items-start justify-between gap-3">
                <div class="min-w-0 flex-1">
                  <div class="break-words font-medium text-ink-gray-9">
                    {{ row.campaign_name }}
                  </div>
                  <div class="mt-0.5 truncate font-mono text-xs text-ink-gray-5">
                    {{ row.campaign_code }}
                  </div>
                </div>
                <span
                  class="inline-flex shrink-0 items-center rounded-full border px-2 py-0.5 text-xs font-medium"
                  :class="statusBadgeClass(row.status)"
                >
                  {{ __(row.status) }}
                </span>
              </div>

              <div class="mt-3 grid grid-cols-3 gap-2 rounded-lg bg-gray-50 p-2.5 text-center">
                <button
                  type="button"
                  class="min-h-[44px] rounded-md px-1 py-1 hover:bg-white active:scale-[0.98]"
                  @click="openDrilldown('leads', row.name)"
                >
                  <div class="text-[11px] text-ink-gray-5">{{ __('Leads') }}</div>
                  <div class="mt-0.5 text-sm font-semibold tabular-nums text-blue-600">
                    {{ row.lead_count }}
                  </div>
                </button>
                <button
                  type="button"
                  class="min-h-[44px] rounded-md px-1 py-1 hover:bg-white active:scale-[0.98]"
                  @click="openDrilldown('deals', row.name)"
                >
                  <div class="text-[11px] text-ink-gray-5">{{ __('Deals') }}</div>
                  <div class="mt-0.5 text-sm font-semibold tabular-nums text-blue-600">
                    {{ row.deal_count }}
                  </div>
                </button>
                <div class="flex flex-col justify-center px-1 py-1">
                  <div class="text-[11px] text-ink-gray-5">{{ __('Value') }}</div>
                  <div class="mt-0.5 truncate text-sm font-semibold tabular-nums text-ink-gray-9">
                    {{ formatMoney(row.total_deal_value) }}
                  </div>
                </div>
              </div>

              <div class="mt-3 flex items-center justify-between gap-2 text-xs text-ink-gray-5">
                <span class="truncate tabular-nums">{{ formatPeriod(row.start_date, row.end_date) }}</span>
                <div v-if="permissions.write || permissions.delete" class="flex shrink-0 items-center gap-1.5">
                  <Button
                    v-if="permissions.write"
                    size="sm"
                    variant="subtle"
                    icon="edit-2"
                    :aria-label="__('Edit Campaign')"
                    @click="openEdit(row)"
                  />
                  <Button
                    v-if="permissions.delete"
                    size="sm"
                    variant="subtle"
                    theme="red"
                    icon="trash-2"
                    :aria-label="__('Delete Campaign')"
                    @click="confirmDelete(row)"
                  />
                </div>
              </div>
            </div>
          </div>

          <!-- Desktop / Tablet Table (>= 640px) -->
          <div class="hidden sm:block overflow-x-auto rounded-xl border border-outline-gray-2 bg-surface-white shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
            <table class="min-w-full divide-y divide-outline-gray-2 text-sm">
              <thead class="bg-surface-gray-1/80 text-left text-xs font-medium uppercase tracking-wide text-ink-gray-5">
                <tr>
                  <th class="px-4 py-3">{{ __('Campaign') }}</th>
                  <th class="px-4 py-3">{{ __('Status') }}</th>
                  <th class="hidden md:table-cell px-4 py-3">{{ __('Period') }}</th>
                  <th class="hidden lg:table-cell px-4 py-3 text-right">{{ __('Budget') }}</th>
                  <th class="hidden lg:table-cell px-4 py-3 text-right">{{ __('Actual Cost') }}</th>
                  <th class="px-4 py-3 text-right">{{ __('Leads') }}</th>
                  <th class="px-4 py-3 text-right">{{ __('Deals') }}</th>
                  <th class="px-4 py-3 text-right">{{ __('Order Revenue') }}</th>
                  <th class="px-4 py-3 text-right">{{ __('ROAS') }} / {{ __('ROI') }}</th>
                  <th
                    v-if="permissions.write || permissions.delete"
                    class="px-4 py-3 text-right"
                  >
                    {{ __('Actions') }}
                  </th>
                </tr>
              </thead>
              <tbody class="divide-y divide-outline-gray-2/70 bg-surface-white">
                <tr
                  v-for="row in campaigns"
                  :key="row.name"
                  class="hover:bg-gray-50/80 transition-colors"
                >
                  <td class="px-4 py-3 max-w-[260px] lg:max-w-[320px]">
                    <div
                      class="font-medium text-ink-gray-9 break-words line-clamp-2"
                      :title="row.campaign_name"
                    >
                      {{ row.campaign_name }}
                    </div>
                    <div
                      class="mt-0.5 truncate font-mono text-xs text-ink-gray-5"
                      :title="row.campaign_code"
                    >
                      {{ row.campaign_code }}
                    </div>
                  </td>
                  <td class="px-4 py-3 whitespace-nowrap">
                    <span
                      class="inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium"
                      :class="statusBadgeClass(row.status)"
                    >
                      {{ __(row.status) }}
                    </span>
                  </td>
                  <td class="hidden md:table-cell px-4 py-3 whitespace-nowrap tabular-nums text-ink-gray-7">
                    {{ formatPeriod(row.start_date, row.end_date) }}
                  </td>
                  <td class="hidden lg:table-cell px-4 py-3 whitespace-nowrap text-right tabular-nums text-ink-gray-7">
                    {{ formatMoney(row.budget, row.currency) }}
                  </td>
                  <td class="hidden lg:table-cell px-4 py-3 whitespace-nowrap text-right tabular-nums text-ink-gray-7">
                    {{ formatMoney(row.actual_cost || 0, row.currency) }}
                  </td>
                  <td class="px-4 py-3 whitespace-nowrap text-right tabular-nums">
                    <button
                      type="button"
                      class="font-medium text-blue-600 hover:underline focus:outline-none focus:underline"
                      @click="openDrilldown('leads', row.name)"
                    >
                      {{ row.lead_count }}
                    </button>
                  </td>
                  <td class="px-4 py-3 whitespace-nowrap text-right tabular-nums">
                    <button
                      type="button"
                      class="font-medium text-blue-600 hover:underline focus:outline-none focus:underline"
                      @click="openDrilldown('deals', row.name)"
                    >
                      {{ row.deal_count }}
                    </button>
                  </td>
                  <td class="px-4 py-3 whitespace-nowrap text-right font-medium tabular-nums text-ink-gray-9">
                    <div>{{ formatMoney(row.order_revenue || 0) }}</div>
                    <div class="text-[11px] font-normal tabular-nums text-ink-gray-5">
                      {{ row.order_count || 0 }} {{ __('Orders') }}
                    </div>
                  </td>
                  <td class="px-4 py-3 whitespace-nowrap text-right tabular-nums">
                    <div class="font-medium text-ink-gray-9">{{ row.roas !== null && row.roas !== undefined ? `${Number(row.roas).toFixed(2)}x` : '—' }}</div>
                    <div class="text-[11px] text-emerald-700">{{ row.roi_percent !== null && row.roi_percent !== undefined ? `${Number(row.roi_percent) > 0 ? '+' : ''}${Number(row.roi_percent).toFixed(1)}%` : '—' }}</div>
                  </td>
                  <td
                    v-if="permissions.write || permissions.delete"
                    class="px-4 py-3 whitespace-nowrap text-right"
                  >
                    <div class="inline-flex items-center justify-end gap-1.5">
                      <Button
                        v-if="permissions.write"
                        size="sm"
                        variant="subtle"
                        icon="edit-2"
                        :aria-label="__('Edit Campaign')"
                        :tooltip="__('Edit')"
                        @click="openEdit(row)"
                      />
                      <Button
                        v-if="permissions.delete"
                        size="sm"
                        variant="subtle"
                        theme="red"
                        icon="trash-2"
                        :aria-label="__('Delete Campaign')"
                        :tooltip="__('Delete')"
                        @click="confirmDelete(row)"
                      />
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <div class="mt-3 flex items-center justify-between px-1 text-xs text-ink-gray-5">
            <span>{{ __('Showing {0} campaigns', [campaigns.length]) }}</span>
          </div>
        </template>

        <EmptyState
          v-else
          name="Campaigns"
          :title="__('No Campaigns Found')"
          :description="
            searchQuery || selectedStatus
              ? __('No campaigns match the selected criteria.')
              : __('Create your first campaign to track Leads, Deals, and UTM attribution.')
          "
        />
      </div>
    </div>

    <CampaignModal
      v-model="showModal"
      :campaign="editingCampaign"
      @saved="load"
    />

    <Dialog
      v-model:open="showDeleteDialog"
      :title="__('Delete Campaign')"
      size="sm"
    >
      <template #default>
        <p class="text-sm text-ink-gray-7">
          {{ __('Are you sure you want to delete campaign') }}
          <strong class="break-words text-ink-gray-9">{{ deletingCampaign?.campaign_name }}</strong>?
        </p>
        <p
          v-if="deleteError"
          role="alert"
          class="mt-3 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700"
        >
          {{ deleteError }}
        </p>
      </template>
      <template #actions>
        <div class="flex justify-end gap-2">
          <Button
            :label="__('Cancel')"
            :disabled="deleting"
            @click="showDeleteDialog = false"
          />
          <Button
            variant="solid"
            theme="red"
            :label="__('Delete')"
            :loading="deleting"
            @click="executeDelete"
          />
        </div>
      </template>
    </Dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import {
  Button,
  Dialog,
  Dropdown,
  FeatherIcon,
  TextInput,
  call,
  toast,
} from 'frappe-ui'

import LayoutHeader from '@/components/LayoutHeader.vue'
import ViewBreadcrumbs from '@/components/ViewBreadcrumbs.vue'
import EmptyState from '@/components/ListViews/EmptyState.vue'
import RecordLoadError from '@/components/RecordLoadError.vue'
import CampaignModal from '@/components/Modals/CampaignModal.vue'
import FilterIcon from '@/components/Icons/FilterIcon.vue'
import RefreshIcon from '@/components/Icons/RefreshIcon.vue'

import { formatCurrency, formatDate } from '@/utils'
import { getBaseCurrency } from '@/utils/currency'
import {
  CAMPAIGN_STATUSES,
  buildCampaignDrilldownRoute,
} from '@/utils/campaigns'

const router = useRouter()

const loading = ref(false)
const loadError = ref(null)
const campaigns = ref([])
const summary = ref({
  total_campaigns: 0,
  active_campaigns: 0,
  total_leads: 0,
  total_deals: 0,
  won_deals: 0,
  total_deal_value: 0,
  won_deal_value: 0,
})
const permissions = ref({
  create: false,
  write: false,
  delete: false,
})

const searchQuery = ref('')
const selectedStatus = ref('')

const showModal = ref(false)
const editingCampaign = ref(null)

const showDeleteDialog = ref(false)
const deletingCampaign = ref(null)
const deleting = ref(false)
const deleteError = ref('')

const leadToDealRate = computed(() => {
  const leads = Number(summary.value.total_leads || 0)
  const deals = Number(summary.value.total_deals || 0)
  if (!leads) return '0%'
  return `${Math.round((deals / leads) * 100)}%`
})

const overallRoiLabel = computed(() => {
  const budget = campaigns.value.reduce((acc, row) => acc + Number(row.base_budget ?? row.budget ?? 0), 0)
  const value = Number(summary.value.total_deal_value || 0)
  if (budget <= 0) return ''
  const roi = Math.round(((value - budget) / budget) * 100)
  return `${roi >= 0 ? '+' : ''}${roi}% ROI`
})

const statusDropdownOptions = computed(() => [
  {
    label: __('All Statuses'),
    onClick: () => {
      selectedStatus.value = ''
    },
  },
  ...CAMPAIGN_STATUSES.map((status) => ({
    label: __(status),
    onClick: () => {
      selectedStatus.value = status
    },
  })),
])

function statusBadgeClass(status) {
  switch (status) {
    case 'Active':
      return 'border-emerald-200/80 bg-emerald-50 text-emerald-700'
    case 'Paused':
      return 'border-amber-200/80 bg-amber-50 text-amber-700'
    case 'Completed':
      return 'border-blue-200/80 bg-blue-50 text-blue-700'
    default:
      return 'border-gray-200 bg-gray-100 text-gray-700'
  }
}

function rowRoiLabel(row) {
  const budget = Number(row?.base_budget ?? row?.budget ?? 0)
  const value = Number(row?.total_deal_value || 0)
  if (budget <= 0) return ''
  const roi = Math.round(((value - budget) / budget) * 100)
  return `${roi >= 0 ? '+' : ''}${roi}% ROI`
}

let searchTimer = null
let requestSeq = 0

async function load() {
  const seq = ++requestSeq
  loading.value = true
  loadError.value = null
  try {
    const res = await call('doublet_crm.api.campaigns.get_campaign_stats', {
      search: searchQuery.value.trim() || undefined,
      status: selectedStatus.value || undefined,
    })
    if (seq !== requestSeq) return
    campaigns.value = res?.campaigns || []
    summary.value = res?.summary || summary.value
    permissions.value = res?.permissions || { create: false, write: false, delete: false }
  } catch (err) {
    if (seq !== requestSeq) return
    loadError.value = err
  } finally {
    if (seq === requestSeq) {
      loading.value = false
    }
  }
}

watch(selectedStatus, () => {
  load()
})

watch(searchQuery, () => {
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    load()
  }, 280)
})

onMounted(() => {
  load()
})

function formatMoney(value, currency = getBaseCurrency()) {
  return formatCurrency(Number(value || 0), currency)
}

function formatPeriod(start, end) {
  if (!start && !end) return '—'
  const fmt = (v) => {
    const raw = String(v || '').trim()
    const m = raw.match(/^(\d{4})-(\d{2})-(\d{2})/)
    return m ? `${m[3]}/${m[2]}/${m[1]}` : raw.replace(/\s+00:00:00(?:\.\d+)?$/, '')
  }
  const s = start ? fmt(start) : '—'
  const e = end ? fmt(end) : '—'
  return `${s} → ${e}`
}

function openCreate() {
  editingCampaign.value = null
  showModal.value = true
}

function openEdit(row) {
  editingCampaign.value = { ...row }
  showModal.value = true
}

function confirmDelete(row) {
  deletingCampaign.value = row
  deleteError.value = ''
  showDeleteDialog.value = true
}

async function executeDelete() {
  if (!deletingCampaign.value?.name) return
  deleting.value = true
  deleteError.value = ''
  try {
    await call('doublet_crm.api.campaigns.delete_campaign', {
      name: deletingCampaign.value.name,
    })
    toast.success(__('Campaign deleted'))
    showDeleteDialog.value = false
    deletingCampaign.value = null
    await load()
  } catch (err) {
    deleteError.value = err?.messages?.[0] || err?.message || __('Unable to delete campaign.')
  } finally {
    deleting.value = false
  }
}

function openDrilldown(target, campaignName) {
  router.push(buildCampaignDrilldownRoute(target, campaignName))
}
</script>
