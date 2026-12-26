<template>
  <div class="flex h-full flex-col overflow-hidden bg-surface-white">
    <LayoutHeader>
      <template #left-header>
        <div class="flex items-center gap-2">
          <h1 class="text-lg-medium text-ink-gray-9">{{ __('Sales Targets') }}</h1>
        </div>
      </template>

      <template #right-header>
        <div class="flex flex-wrap items-center gap-2">
          <Button
            v-if="canManage"
            variant="solid"
            icon-left="plus"
            :label="__('New Target')"
            @click="openCreate"
          />
          <Button variant="subtle" icon="refresh-cw" :loading="loading" @click="loadProgress" />
        </div>
      </template>
    </LayoutHeader>

    <div class="min-h-0 flex-1 overflow-y-auto bg-gray-50/70 p-4 sm:p-6">
      <div class="mx-auto max-w-6xl space-y-5">
        <!-- Filters -->
        <section class="rounded-xl border border-outline-gray-2 bg-white p-4">
          <div class="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
            <label class="block space-y-1">
              <span class="text-xs font-medium text-ink-gray-6">{{ __('Period Type') }}</span>
              <select
                v-model="filters.period_type"
                class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm"
                @change="onPeriodTypeChange"
              >
                <option v-for="pt in periodTypes" :key="pt" :value="pt">{{ __(pt) }}</option>
              </select>
            </label>

            <label class="block space-y-1">
              <span class="text-xs font-medium text-ink-gray-6">{{ __('Year') }}</span>
              <input
                v-model.number="filters.year"
                type="number"
                min="2020"
                max="2100"
                class="h-9 w-full rounded-md border border-outline-gray-2 px-3 text-sm tabular-nums"
                @change="loadProgress"
              />
            </label>

            <label class="block space-y-1">
              <span class="text-xs font-medium text-ink-gray-6">{{ __('Period') }}</span>
              <select
                v-model.number="filters.period_no"
                :disabled="filters.period_type === 'Yearly'"
                class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm disabled:bg-surface-gray-1"
                @change="loadProgress"
              >
                <option v-for="no in periodNumbers" :key="no" :value="no">
                  {{ formatPeriodLabel(filters.period_type, filters.year, no) }}
                </option>
              </select>
            </label>

            <label class="block space-y-1">
              <span class="text-xs font-medium text-ink-gray-6">{{ __('Target Metric') }}</span>
              <select
                v-model="filters.target_metric"
                class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm"
                @change="loadProgress"
              >
                <option value="">{{ __('All Metrics') }}</option>
                <option v-for="m in targetMetrics" :key="m" :value="m">{{ __(m) }}</option>
              </select>
            </label>

            <label v-if="canManage || salespeople.length > 1" class="block space-y-1">
              <span class="text-xs font-medium text-ink-gray-6">{{ __('Salesperson') }}</span>
              <select
                v-model="filters.salesperson"
                class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm"
                @change="loadProgress"
              >
                <option value="">{{ __('All Salespeople') }}</option>
                <option v-for="sp in salespeople" :key="sp.value" :value="sp.value">{{ sp.label }}</option>
              </select>
            </label>
          </div>
          <div class="mt-3">
            <TeamRegionFilterSelect
              v-model:team="filters.team"
              v-model:region="filters.region"
              @update:team="loadProgress"
              @update:region="loadProgress"
            />
          </div>
        </section>

        <!-- Error / Loading -->
        <div v-if="errorMessage" role="alert" class="rounded-xl border border-red-200 bg-white p-6 text-center">
          <h2 class="font-semibold text-ink-gray-9">{{ __('Unable to load Sales Targets') }}</h2>
          <p class="mt-1 text-sm text-ink-gray-6">{{ errorMessage }}</p>
          <Button class="mt-4" :label="__('Try again')" :loading="loading" @click="loadProgress" />
        </div>

        <div v-else-if="loading && !data" class="rounded-xl border border-outline-gray-2 bg-white p-10 text-center text-sm text-ink-gray-5">
          {{ __('Loading Sales Targets...') }}
        </div>

        <template v-else-if="data">
          <!-- KPI Summary -->
          <section class="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <div class="rounded-xl border border-outline-gray-2 bg-white p-4">
              <div class="text-xs font-medium text-ink-gray-5">{{ __('Total Target') }}</div>
              <div class="mt-1 text-xl font-semibold tabular-nums text-ink-gray-9">
                {{ data.summary.total_target == null ? '—' : formatMoney(data.summary.total_target) }}
              </div>
            </div>
            <div class="rounded-xl border border-outline-gray-2 bg-white p-4">
              <div class="text-xs font-medium text-ink-gray-5">{{ __('Total Actual') }}</div>
              <div class="mt-1 text-xl font-semibold tabular-nums text-ink-gray-9">
                {{ data.summary.mixed_metrics ? '—' : data.summary.total_actual == null ? __('Unavailable') : formatMoney(data.summary.total_actual) }}
              </div>
            </div>
            <div class="rounded-xl border border-outline-gray-2 bg-white p-4">
              <div class="text-xs font-medium text-ink-gray-5">{{ __('Attainment') }}</div>
              <div class="mt-1 text-xl font-semibold tabular-nums text-ink-gray-9">
                {{ data.summary.attainment_pct == null ? '—' : `${data.summary.attainment_pct}%` }}
              </div>
            </div>
            <div class="rounded-xl border border-outline-gray-2 bg-white p-4">
              <div class="text-xs font-medium text-ink-gray-5">{{ __('Remaining') }}</div>
              <div class="mt-1 text-xl font-semibold tabular-nums text-ink-gray-9">
                {{ data.summary.remaining_amount == null ? '—' : formatMoney(data.summary.remaining_amount) }}
              </div>
            </div>
          </section>

          <!-- Empty State -->
          <div v-if="!data.items.length" class="rounded-xl border border-dashed border-outline-gray-3 bg-white px-5 py-12 text-center">
            <h2 class="font-semibold text-ink-gray-9">{{ __('No Sales Targets for this period') }}</h2>
            <p class="mt-1 text-sm text-ink-gray-5">
              {{ canManage ? __('Create a target to track team performance for this period.') : __('No target has been assigned to you for this period.') }}
            </p>
            <Button v-if="canManage" class="mt-4" variant="solid" icon-left="plus" :label="__('New Target')" @click="openCreate" />
          </div>

          <!-- Table -->
          <section v-else class="overflow-hidden rounded-xl border border-outline-gray-2 bg-white">
            <div class="overflow-x-auto">
              <table class="min-w-full divide-y divide-outline-gray-1 text-sm">
                <thead class="bg-surface-gray-1 text-left text-xs font-medium text-ink-gray-6">
                  <tr>
                    <th class="px-4 py-3">{{ __('Salesperson') }}</th>
                    <th class="px-4 py-3">{{ __('Metric') }}</th>
                    <th class="px-4 py-3 text-right">{{ __('Target') }}</th>
                    <th class="px-4 py-3 text-right">{{ __('Actual') }}</th>
                    <th class="px-4 py-3">{{ __('Progress') }}</th>
                    <th class="px-4 py-3">{{ __('Status') }}</th>
                    <th class="px-4 py-3 text-right">{{ __('Actions') }}</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-outline-gray-1">
                  <tr v-for="item in data.items" :key="item.name" class="hover:bg-surface-gray-1/60">
                    <td class="px-4 py-3 font-medium text-ink-gray-9">
                      <div>{{ item.salesperson_label }}</div>
                      <div class="text-xs text-ink-gray-5">{{ formatPeriodLabel(item.period_type, item.year, item.period_no) }}</div>
                    </td>
                    <td class="px-4 py-3 text-ink-gray-7">{{ __(item.target_metric) }}</td>
                    <td class="px-4 py-3 text-right tabular-nums text-ink-gray-9">{{ formatMoney(item.target_amount) }}</td>
                    <td class="px-4 py-3 text-right tabular-nums text-ink-gray-9">
                      <span v-if="item.restricted" class="text-ink-gray-5">{{ __('Unavailable') }}</span>
                      <span v-else>{{ formatMoney(item.actual_amount) }}</span>
                    </td>
                    <td class="min-w-[160px] px-4 py-3">
                      <div class="flex items-center gap-2">
                        <div class="h-2 flex-1 overflow-hidden rounded-full bg-surface-gray-2">
                          <div
                            class="h-full rounded-full transition-all"
                            :class="progressBarClass(item.status)"
                            :style="{ width: clampedProgressWidth(item.attainment_pct) }"
                          />
                        </div>
                        <span class="w-12 text-right text-xs font-medium tabular-nums text-ink-gray-7">
                          {{ item.attainment_pct == null ? '—' : `${item.attainment_pct}%` }}
                        </span>
                      </div>
                    </td>
                    <td class="px-4 py-3">
                      <span class="inline-flex rounded-full border px-2 py-0.5 text-xs font-medium" :class="statusBadgeClass(item.status)">
                        {{ __(item.status) }}
                      </span>
                    </td>
                    <td class="px-4 py-3 text-right">
                      <div class="inline-flex items-center justify-end gap-1.5">
                        <Button
                          v-if="!item.restricted"
                          size="sm"
                          variant="subtle"
                          :label="__('Details')"
                          @click="openDrilldown(item)"
                        />
                        <Button
                          v-if="canManage"
                          size="sm"
                          variant="subtle"
                          icon="edit-2"
                          :aria-label="__('Edit')"
                          @click="openEdit(item)"
                        />
                        <Button
                          v-if="canManage"
                          size="sm"
                          variant="subtle"
                          theme="red"
                          icon="trash-2"
                          :aria-label="__('Delete')"
                          @click="confirmDelete(item)"
                        />
                      </div>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </section>
        </template>
      </div>
    </div>

    <SalesTargetModal
      v-model="modalOpen"
      :target="editingTarget"
      :salespeople="salespeople"
      :currency="currency"
      :default-filters="filters"
      @saved="loadProgress"
    />

    <!-- Drill-down Dialog -->
    <Dialog v-model="drilldownOpen" :options="{ size: 'xl' }">
      <template #body-title>
        <h3 class="text-base font-semibold text-ink-gray-9">
          {{ drilldownTarget?.salesperson_label }} · {{ __(drilldownTarget?.target_metric || '') }}
        </h3>
      </template>
      <template #body-content>
        <div class="space-y-3 bg-white">
          <div v-if="!drilldownTarget?.drilldown?.length" class="py-8 text-center text-sm text-ink-gray-5">
            {{ __('No qualifying records in this period.') }}
          </div>
          <div v-else class="max-h-[60vh] overflow-auto rounded-lg border border-outline-gray-2">
            <table class="min-w-full divide-y divide-outline-gray-1 text-sm">
              <thead class="bg-surface-gray-1 text-left text-xs font-medium text-ink-gray-6">
                <tr v-if="drilldownTarget?.target_metric === 'Won Deal Value'">
                  <th class="px-3 py-2">{{ __('Deal') }}</th>
                  <th class="px-3 py-2">{{ __('Won On') }}</th>
                  <th class="px-3 py-2 text-right">{{ __('Amount') }}</th>
                </tr>
                <tr v-else>
                  <th class="px-3 py-2">{{ __('Order') }}</th>
                  <th class="px-3 py-2">{{ __('Order Date') }}</th>
                  <th class="px-3 py-2">{{ __('Status') }}</th>
                  <th class="px-3 py-2 text-right">{{ __('Total') }}</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-outline-gray-1">
                <template v-if="drilldownTarget?.target_metric === 'Won Deal Value'">
                  <tr v-for="row in drilldownTarget.drilldown" :key="row.name">
                    <td class="px-3 py-2">
                      <RouterLink :to="{ name: 'DealDetail', params: { dealId: row.name } }" class="font-medium text-blue-600 hover:underline">
                        {{ row.deal_title || row.name }}
                      </RouterLink>
                    </td>
                    <td class="px-3 py-2 text-ink-gray-6">{{ row.event_date }}</td>
                    <td class="px-3 py-2 text-right tabular-nums">{{ formatMoney(row.amount) }}</td>
                  </tr>
                </template>
                <template v-else>
                  <tr v-for="row in drilldownTarget.drilldown" :key="row.name">
                    <td class="px-3 py-2">
                      <RouterLink :to="{ name: 'OrderDetail', params: { orderId: row.name } }" class="font-medium text-blue-600 hover:underline">
                        {{ row.name }}
                      </RouterLink>
                    </td>
                    <td class="px-3 py-2 text-ink-gray-6">{{ row.order_date }}</td>
                    <td class="px-3 py-2 text-ink-gray-6">{{ __(row.status) }}</td>
                    <td class="px-3 py-2 text-right tabular-nums">{{ formatMoney(row.total) }}</td>
                  </tr>
                </template>
              </tbody>
            </table>
          </div>
        </div>
      </template>
      <template #actions>
        <Button variant="subtle" :label="__('Close')" @click="drilldownOpen = false" />
      </template>
    </Dialog>

    <!-- Delete Confirmation Dialog -->
    <Dialog v-model="deleteOpen" :options="{ size: 'sm' }">
      <template #body-title>
        <h3 class="text-base font-semibold text-ink-gray-9">{{ __('Delete Sales Target') }}</h3>
      </template>
      <template #body-content>
        <p class="text-sm text-ink-gray-7">
          {{ __('Are you sure you want to delete this Sales Target?') }}
        </p>
      </template>
      <template #actions>
        <div class="flex w-full justify-end gap-2">
          <Button variant="subtle" :label="__('Cancel')" :disabled="deleting" @click="deleteOpen = false" />
          <Button variant="solid" theme="red" :label="__('Delete')" :loading="deleting" @click="executeDelete" />
        </div>
      </template>
    </Dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { Button, Dialog, call } from 'frappe-ui'
import LayoutHeader from '@/components/LayoutHeader.vue'
import SalesTargetModal from '@/components/SalesTarget/SalesTargetModal.vue'
import TeamRegionFilterSelect from '@/components/Common/TeamRegionFilterSelect.vue'
import {
  TARGET_METRICS,
  TARGET_PERIOD_TYPES,
  clampedProgressWidth,
  formatPeriodLabel,
  periodNumbersForType,
  progressBarClass,
  statusBadgeClass,
} from '@/utils/salesTargets'

const now = new Date()
const filters = reactive({
  period_type: 'Monthly',
  year: now.getFullYear(),
  period_no: now.getMonth() + 1,
  target_metric: 'Won Deal Value',
  salesperson: '',
  team: '',
  region: '',
})

const periodTypes = TARGET_PERIOD_TYPES
const targetMetrics = TARGET_METRICS
const periodNumbers = computed(() => periodNumbersForType(filters.period_type))

const loading = ref(false)
const errorMessage = ref('')
const data = ref(null)

const canManage = computed(() => Boolean(data.value?.permissions?.can_manage))
const salespeople = computed(() => data.value?.salespeople || [])
const currency = computed(() => data.value?.currency || 'USD')

const modalOpen = ref(false)
const editingTarget = ref(null)
const drilldownOpen = ref(false)
const drilldownTarget = ref(null)
const deleteOpen = ref(false)
const deletingTarget = ref(null)
const deleting = ref(false)

function formatMoney(val) {
  const num = Number(val || 0)
  return `${new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 2 }).format(num)} ${currency.value}`
}

function onPeriodTypeChange() {
  const valid = periodNumbersForType(filters.period_type)
  if (!valid.includes(filters.period_no)) {
    filters.period_no = valid[0]
  }
  loadProgress()
}

async function loadProgress() {
  loading.value = true
  errorMessage.value = ''
  try {
    data.value = await call('doublet_crm.api.sales_targets.get_sales_target_progress', {
      period_type: filters.period_type,
      year: filters.year,
      period_no: filters.period_no,
      target_metric: filters.target_metric || undefined,
      salesperson: filters.salesperson || undefined,
      team: filters.team || undefined,
      region: filters.region || undefined,
      include_drilldown: 1,
    })
  } catch (err) {
    errorMessage.value = err?.messages?.[0] || err?.message || __('Unable to load Sales Targets.')
  } finally {
    loading.value = false
  }
}

function openCreate() {
  editingTarget.value = null
  modalOpen.value = true
}

function openEdit(item) {
  editingTarget.value = item
  modalOpen.value = true
}

function openDrilldown(item) {
  drilldownTarget.value = item
  drilldownOpen.value = true
}

function confirmDelete(item) {
  deletingTarget.value = item
  deleteOpen.value = true
}

async function executeDelete() {
  if (!deletingTarget.value) return
  deleting.value = true
  try {
    await call('doublet_crm.api.sales_targets.delete_sales_target', {
      name: deletingTarget.value.name,
    })
    deleteOpen.value = false
    deletingTarget.value = null
    await loadProgress()
  } catch (err) {
    errorMessage.value = err?.messages?.[0] || err?.message || __('Unable to delete Sales Target.')
  } finally {
    deleting.value = false
  }
}

onMounted(loadProgress)
</script>
