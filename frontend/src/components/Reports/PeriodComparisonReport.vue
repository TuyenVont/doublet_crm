<template>
  <div class="space-y-5">
    <section class="rounded-xl border border-outline-gray-2 bg-surface-white p-4">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 class="text-sm font-semibold text-ink-gray-9">{{ __('Comparison Mode') }}</h2>
          <p class="text-xs text-ink-gray-5">
            {{ __('Choose MoM, QoQ, or equal-length Previous Period comparison.') }}
          </p>
        </div>
        <div class="flex flex-wrap gap-2" role="group" :aria-label="__('Comparison Mode')">
          <button
            v-for="item in COMPARISON_MODES"
            :key="item.value"
            type="button"
            class="rounded-md border px-3 py-1.5 text-xs transition-colors disabled:cursor-not-allowed disabled:opacity-50"
            :class="filters.mode === item.value
              ? 'border-gray-900 bg-gray-200/80 font-semibold text-gray-900 shadow-sm'
              : 'border-gray-200 bg-white font-medium text-gray-600 hover:bg-gray-50 hover:text-gray-900'"
            :style="filters.mode === item.value
              ? { backgroundColor: '#e5e7eb', borderColor: '#111827', color: '#111827' }
              : { backgroundColor: '#ffffff', borderColor: '#e5e7eb', color: '#4b5563' }"
            :aria-pressed="filters.mode === item.value"
            :disabled="loading"
            @click="selectMode(item.value)"
          >
            {{ __(item.label) }}
          </button>
        </div>
      </div>
    </section>

    <ReportsFilters
      v-model:start-date="filters.startDate"
      v-model:end-date="filters.endDate"
      v-model:salesperson="filters.salesperson"
      :salesperson-options="salespeople"
      :salesperson-supported="canFilterOwner"
      person-label="Salesperson (Owner)"
      all-people-label="All salespeople"
      :person-unsupported-text="data && !canFilterOwner ? __('Sales User view is scoped to your own records.') : ''"
      :show-compare="false"
      :loading="loading"
      report-key="period-comparison"
      export-format="xlsx"
      :export-filters="appliedFilters || {}"
      :export-enabled="Boolean(appliedFilters)"
      @apply="loadReport"
      @reset="resetFilters"
      @restore="restoreFilters"
    />

    <div v-if="permissionDenied" class="rounded-xl border border-outline-gray-2 bg-surface-gray-1 p-6 text-center" role="alert">
      <h2 class="font-semibold text-ink-gray-9">{{ __('Permission required') }}</h2>
      <p class="mt-1 text-sm text-ink-gray-5">{{ __('You do not have permission to view period comparison metrics.') }}</p>
    </div>

    <div v-else-if="errorMessage" class="rounded-xl border border-outline-gray-2 bg-surface-gray-1 p-6 text-center" role="alert">
      <h2 class="font-semibold text-ink-gray-9">{{ __('Unable to load period comparison') }}</h2>
      <p class="mt-1 text-sm text-ink-gray-5">{{ errorMessage }}</p>
      <Button class="mt-4" :label="__('Try again')" :loading="loading" @click="loadReport" />
    </div>

    <template v-else-if="data">
      <section class="grid gap-3 rounded-xl border border-outline-gray-2 bg-surface-gray-1 p-4 sm:grid-cols-2">
        <div class="min-w-0">
          <p class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">{{ __('Current Period') }}</p>
          <p class="mt-1 text-sm font-semibold tabular-nums text-ink-gray-9">
            {{ formatPeriodRange(data.current_period) }}
          </p>
        </div>
        <div class="min-w-0">
          <p class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">{{ __('Comparison Period') }}</p>
          <p class="mt-1 text-sm font-semibold tabular-nums text-ink-gray-9">
            {{ formatPeriodRange(data.previous_period) }}
          </p>
        </div>
      </section>

      <section class="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4" :aria-label="__('Period comparison summary')">
        <article
          v-for="row in rows"
          :key="row.key"
          class="flex min-w-0 flex-col justify-between rounded-xl border border-outline-gray-2 bg-surface-white p-4"
        >
          <div class="flex items-start justify-between gap-2">
            <p class="text-sm text-ink-gray-6">{{ __(row.label) }}</p>
            <span
              class="shrink-0 rounded-full border px-2 py-0.5 text-xs font-medium tabular-nums"
              :class="pctBadgeClass(formatPctBadge(row).tone)"
            >
              {{ __(formatPctBadge(row).text) }}
            </span>
          </div>
          <p class="mt-2 text-2xl font-semibold tabular-nums text-ink-gray-9">
            {{ formatMetricValue(row.current, row.value_type) }}
          </p>
          <p class="mt-1 text-xs tabular-nums text-ink-gray-5">
            {{ __('Previous') }}: {{ formatMetricValue(row.previous, row.value_type) }}
            <span v-if="row.delta != null">
              &middot; {{ __('Delta') }}: {{ formatDeltaValue(row.delta, row.value_type) }}
            </span>
          </p>
        </article>
      </section>

      <section class="overflow-hidden rounded-xl border border-outline-gray-2 bg-surface-white">
        <div class="flex flex-wrap items-center justify-between gap-3 p-4 sm:p-5">
          <div class="min-w-0">
            <h2 class="font-semibold text-ink-gray-9">{{ __('Detailed Metric Comparison') }}</h2>
            <p class="mt-1 text-sm text-ink-gray-5">
              {{ __('Current vs previous period values, absolute delta, and percentage change.') }}
            </p>
          </div>
          <Button
            class="shrink-0"
            :label="__('Export Excel')"
            :loading="exporting"
            :disabled="!appliedFilters"
            @click="exportExcel"
          />
        </div>
        <p v-if="exportMessage" class="border-t border-outline-gray-1 bg-surface-gray-1 px-4 py-2 text-xs text-ink-gray-6" role="status">
          {{ exportMessage }}
        </p>
        <p v-if="exportError" class="border-t border-red-200 bg-red-50 px-4 py-2 text-xs text-red-700" role="alert">
          {{ exportError }}
        </p>
        <div class="overflow-x-auto">
          <table class="min-w-full text-left text-sm">
            <thead class="border-y border-outline-gray-2 bg-surface-gray-1 text-ink-gray-5">
              <tr>
                <th class="whitespace-nowrap px-4 py-3">{{ __('Metric') }}</th>
                <th class="whitespace-nowrap px-4 py-3 text-right">{{ __('Current Period') }}</th>
                <th class="whitespace-nowrap px-4 py-3 text-right">{{ __('Previous Period') }}</th>
                <th class="whitespace-nowrap px-4 py-3 text-right">{{ __('Delta') }}</th>
                <th class="whitespace-nowrap px-4 py-3 text-right">{{ __('% Change') }}</th>
              </tr>
            </thead>
            <tbody class="text-ink-gray-7">
              <tr v-for="row in rows" :key="row.key" class="border-t border-outline-gray-1">
                <td class="px-4 py-3 font-medium text-ink-gray-9">{{ __(row.label) }}</td>
                <td class="whitespace-nowrap px-4 py-3 text-right tabular-nums">{{ formatMetricValue(row.current, row.value_type) }}</td>
                <td class="whitespace-nowrap px-4 py-3 text-right tabular-nums">{{ formatMetricValue(row.previous, row.value_type) }}</td>
                <td class="whitespace-nowrap px-4 py-3 text-right tabular-nums">{{ formatDeltaValue(row.delta, row.value_type) }}</td>
                <td class="whitespace-nowrap px-4 py-3 text-right">
                  <span
                    class="inline-block rounded-full border px-2 py-0.5 text-xs font-medium tabular-nums"
                    :class="pctBadgeClass(formatPctBadge(row).tone)"
                  >
                    {{ __(formatPctBadge(row).text) }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </template>

    <div v-else class="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4" aria-live="polite">
      <div v-for="index in 8" :key="index" class="h-28 animate-pulse rounded-xl bg-surface-gray-2" />
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { Button, call } from 'frappe-ui'

import ReportsFilters from '@/components/Reports/ReportsFilters.vue'
import {
  COMPARISON_MODES,
  downloadBase64File,
  formatPctBadge,
  formatPeriodRange,
  pctBadgeClass,
} from '@/utils/periodComparison'
import { isPermissionError, reportDatePreset } from '@/utils/reportFilters'
import { message, money } from '@/utils/quotation'

const initialRange = reportDatePreset('this-month')
const filters = reactive({
  mode: 'mom',
  startDate: initialRange.startDate,
  endDate: initialRange.endDate,
  salesperson: '',
})

const data = ref(null)
const loading = ref(false)
const errorMessage = ref('')
const permissionDenied = ref(false)
const appliedFilters = ref(null)
const exporting = ref(false)
const exportMessage = ref('')
const exportError = ref('')

const rows = computed(() => data.value?.rows || [])
const salespeople = computed(() => data.value?.salespeople || [])
const canFilterOwner = computed(() => Boolean(data.value?.can_filter_owner))

function formatInt(value) {
  return value == null ? __('Unavailable') : new Intl.NumberFormat('en-US', { maximumFractionDigits: 0 }).format(Number(value) || 0)
}

function formatDecimal(value) {
  return new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 }).format(Number(value) || 0)
}

function formatMetricValue(value, valueType) {
  if (value == null) return __('Unavailable')
  if (valueType === 'currency') return money(value, data.value?.currency)
  if (valueType === 'percent') return `${formatDecimal(value)}%`
  return formatInt(value)
}

function formatDeltaValue(delta, valueType) {
  if (delta == null) return '—'
  const num = Number(delta)
  const sign = num > 0 ? '+' : num < 0 ? '-' : ''
  const abs = Math.abs(num)
  if (valueType === 'currency') return `${sign}${money(abs, data.value?.currency)}`
  if (valueType === 'percent') return `${sign}${formatDecimal(abs)} pp`
  return `${sign}${formatInt(abs)}`
}

async function loadReport() {
  loading.value = true
  errorMessage.value = ''
  permissionDenied.value = false
  try {
    const request = {
      mode: filters.mode,
      start_date: filters.startDate,
      end_date: filters.endDate,
      salesperson: filters.salesperson || null,
    }
    data.value = await call('doublet_crm.reports.get_period_comparison', request)
    appliedFilters.value = request
  } catch (error) {
    data.value = null
    permissionDenied.value = isPermissionError(error)
    if (!permissionDenied.value) errorMessage.value = message(error)
  } finally {
    loading.value = false
  }
}

function selectMode(modeValue) {
  if (loading.value) return
  filters.mode = modeValue
  const modeMeta = COMPARISON_MODES.find((item) => item.value === modeValue)
  if (modeMeta) {
    Object.assign(filters, reportDatePreset(modeMeta.preset))
  }
  loadReport()
}

function resetFilters() {
  filters.mode = 'mom'
  filters.salesperson = ''
  Object.assign(filters, reportDatePreset('this-month'))
  loadReport()
}

function restoreFilters(saved) {
  Object.assign(filters, {
    mode: saved.mode || 'mom',
    startDate: saved.start_date || filters.startDate,
    endDate: saved.end_date || filters.endDate,
    salesperson: saved.salesperson || saved.owner || '',
  })
  loadReport()
}

async function exportExcel() {
  if (!appliedFilters.value || exporting.value) return
  exporting.value = true
  exportMessage.value = ''
  exportError.value = ''
  try {
    const result = await call('doublet_crm.report_tools.export_report_xlsx', {
      report: 'period-comparison',
      filters: JSON.stringify(appliedFilters.value),
    })
    downloadBase64File(result.content_base64, result.mime_type, result.filename)
    exportMessage.value = __('Exported {0} authorized row(s).'.replace('{0}', String(result.row_count)))
  } catch (error) {
    exportError.value = message(error)
  } finally {
    exporting.value = false
  }
}

onMounted(loadReport)
</script>
