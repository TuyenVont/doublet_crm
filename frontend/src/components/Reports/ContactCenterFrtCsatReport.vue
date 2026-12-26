<template>
  <div class="space-y-5">
    <ReportsFilters
      v-model:start-date="filters.startDate"
      v-model:end-date="filters.endDate"
      v-model:salesperson="filters.owner"
      :salesperson-options="owners"
      :salesperson-supported="canFilterOwner"
      person-label="Agent"
      all-people-label="All agents"
      :person-unsupported-text="data && !canFilterOwner ? __('Sales User view is scoped to your own conversations.') : ''"
      :show-compare="false"
      :loading="loading"
      report-key="contact-center-frt-csat"
      :export-filters="appliedFilters || {}"
      :export-enabled="Boolean(appliedFilters)"
      @apply="loadReport"
      @reset="resetFilters"
      @restore="restoreFilters"
    />

    <section class="rounded-xl border border-outline-gray-2 bg-surface-white p-4">
      <label class="block max-w-sm">
        <span class="mb-1.5 block text-sm font-medium text-ink-gray-7">{{ __('Channel') }}</span>
        <select
          v-model="filters.channel"
          class="dt-filter-select h-9 w-full rounded border border-outline-gray-2 bg-surface-white text-sm"
          :disabled="loading"
        >
          <option value="">{{ __('All channels') }}</option>
          <option v-for="item in channelOptions" :key="item.value" :value="item.value">{{ __(item.label) }}</option>
        </select>
      </label>
    </section>

    <div v-if="errorMessage" class="rounded-xl border border-outline-gray-2 bg-surface-gray-1 p-6 text-center" role="alert">
      <h2 class="font-semibold text-ink-gray-9">{{ __('Unable to load Contact Center FRT & CSAT report') }}</h2>
      <p class="mt-1 text-sm text-ink-gray-5">{{ errorMessage }}</p>
      <Button class="mt-4" :label="__('Try again')" :loading="loading" @click="loadReport" />
    </div>

    <template v-else-if="data">
      <section class="grid gap-3 sm:grid-cols-2 lg:grid-cols-3" :aria-label="__('Summary metrics')">
        <article class="rounded-xl border border-outline-gray-2 bg-surface-white p-4">
          <p class="text-sm text-ink-gray-5">{{ __('Total conversations') }}</p>
          <p class="mt-1 text-2xl font-semibold tabular-nums text-ink-gray-9">{{ formatInt(summary.total_conversations) }}</p>
        </article>
        <article class="rounded-xl border border-outline-gray-2 bg-surface-white p-4">
          <p class="text-sm text-ink-gray-5">{{ __('Avg FRT (min)') }}</p>
          <p class="mt-1 text-2xl font-semibold tabular-nums text-ink-gray-9">{{ formatMetric(summary.avg_frt_minutes) }}</p>
        </article>
        <article class="rounded-xl border border-outline-gray-2 bg-surface-white p-4">
          <p class="text-sm text-ink-gray-5">{{ __('Median FRT (min)') }}</p>
          <p class="mt-1 text-2xl font-semibold tabular-nums text-ink-gray-9">{{ formatMetric(summary.median_frt_minutes) }}</p>
        </article>
        <article class="rounded-xl border border-outline-gray-2 bg-surface-white p-4">
          <p class="text-sm text-ink-gray-5">{{ __('SLA compliance rate') }}</p>
          <p class="mt-1 text-2xl font-semibold tabular-nums text-ink-gray-9">{{ formatPercent(summary.sla_compliance_rate) }}</p>
        </article>
        <article class="rounded-xl border border-outline-gray-2 bg-surface-white p-4">
          <p class="text-sm text-ink-gray-5">{{ __('Avg CSAT (1-5)') }}</p>
          <p class="mt-1 text-2xl font-semibold tabular-nums text-ink-gray-9">{{ formatMetric(summary.avg_csat) }}</p>
        </article>
        <article class="rounded-xl border border-outline-gray-2 bg-surface-white p-4">
          <p class="text-sm text-ink-gray-5">{{ __('CSAT response rate') }}</p>
          <p class="mt-1 text-2xl font-semibold tabular-nums text-ink-gray-9">{{ formatPercent(summary.csat_response_rate) }}</p>
        </article>
      </section>

      <div class="grid gap-4 lg:grid-cols-2">
        <section class="rounded-xl border border-outline-gray-2 bg-surface-white p-4 sm:p-5">
          <h2 class="font-semibold text-ink-gray-9">{{ __('SLA Status Breakdown') }}</h2>
          <div class="mt-4 grid grid-cols-3 gap-3">
            <div class="rounded-lg border border-green-200 bg-green-50 p-3">
              <p class="text-xs font-medium text-green-800">{{ __('On track') }}</p>
              <p class="mt-1 text-xl font-semibold tabular-nums text-green-900">{{ formatInt(slaCounts.on_track) }}</p>
            </div>
            <div class="rounded-lg border border-amber-200 bg-amber-50 p-3">
              <p class="text-xs font-medium text-amber-800">{{ __('Warning') }}</p>
              <p class="mt-1 text-xl font-semibold tabular-nums text-amber-900">{{ formatInt(slaCounts.warning) }}</p>
            </div>
            <div class="rounded-lg border border-red-200 bg-red-50 p-3">
              <p class="text-xs font-medium text-red-800">{{ __('Breached') }}</p>
              <p class="mt-1 text-xl font-semibold tabular-nums text-red-900">{{ formatInt(slaCounts.breached) }}</p>
            </div>
          </div>
        </section>

        <section class="rounded-xl border border-outline-gray-2 bg-surface-white p-4 sm:p-5">
          <h2 class="font-semibold text-ink-gray-9">{{ __('CSAT Rating Distribution') }}</h2>
          <div class="mt-4 space-y-2.5">
            <div v-for="star in ['5', '4', '3', '2', '1']" :key="star" class="flex items-center gap-3 text-sm">
              <span class="w-10 shrink-0 font-medium tabular-nums text-ink-gray-7">{{ star }} ★</span>
              <div class="h-2.5 flex-1 overflow-hidden rounded-full bg-surface-gray-2">
                <div
                  class="h-full rounded-full bg-amber-400 transition-all"
                  :style="{ width: csatBarWidth(csatDistribution[star]) }"
                />
              </div>
              <span class="w-10 shrink-0 text-right tabular-nums text-ink-gray-6">{{ formatInt(csatDistribution[star]) }}</span>
            </div>
          </div>
        </section>
      </div>

      <section class="space-y-3 rounded-xl border border-outline-gray-2 bg-surface-white p-4 sm:p-5">
        <h2 class="font-semibold text-ink-gray-9">{{ __('Agent Performance Breakdown') }}</h2>
        <div v-if="agentBreakdown.length" class="overflow-x-auto rounded-lg border border-outline-gray-2">
          <table class="min-w-full text-left text-sm text-ink-gray-7">
            <thead class="bg-surface-gray-1 text-ink-gray-5">
              <tr>
                <th class="whitespace-nowrap px-4 py-3">{{ __('Agent') }}</th>
                <th class="whitespace-nowrap px-4 py-3 text-right">{{ __('Conversations') }}</th>
                <th class="whitespace-nowrap px-4 py-3 text-right">{{ __('Avg FRT (min)') }}</th>
                <th class="whitespace-nowrap px-4 py-3 text-right">{{ __('SLA Compliance') }}</th>
                <th class="whitespace-nowrap px-4 py-3 text-right">{{ __('Avg CSAT') }}</th>
                <th class="whitespace-nowrap px-4 py-3 text-right">{{ __('CSAT Responses') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in agentBreakdown" :key="row.owner || '__unassigned__'" class="border-t border-outline-gray-1">
                <td class="px-4 py-3 font-medium text-ink-gray-9">{{ row.label }}</td>
                <td class="px-4 py-3 text-right tabular-nums">{{ formatInt(row.conversation_count) }}</td>
                <td class="px-4 py-3 text-right tabular-nums">{{ formatMetric(row.avg_frt_minutes) }}</td>
                <td class="px-4 py-3 text-right tabular-nums">{{ formatPercent(row.sla_compliance_rate) }}</td>
                <td class="px-4 py-3 text-right tabular-nums">{{ formatMetric(row.avg_csat) }}</td>
                <td class="px-4 py-3 text-right tabular-nums">{{ formatInt(row.csat_count) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-else class="rounded-lg bg-surface-gray-1 px-4 py-6 text-center text-sm text-ink-gray-5">
          {{ __('No conversations matched the selected filters.') }}
        </p>
      </section>
    </template>

    <div v-else class="grid gap-3 sm:grid-cols-2 lg:grid-cols-3" aria-live="polite">
      <div v-for="index in 6" :key="index" class="h-24 animate-pulse rounded-xl bg-surface-gray-2" />
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { Button, call } from 'frappe-ui'

import ReportsFilters from '@/components/Reports/ReportsFilters.vue'
import { reportDatePreset } from '@/utils/reportFilters'
import { message } from '@/utils/quotation'

const initialRange = reportDatePreset('30-days')
const filters = reactive({ ...initialRange, channel: '', owner: '' })
const data = ref(null)
const loading = ref(false)
const errorMessage = ref('')
const appliedFilters = ref(null)

const summary = computed(() => data.value?.summary || {})
const slaCounts = computed(() => summary.value?.sla_counts || { on_track: 0, warning: 0, breached: 0 })
const csatDistribution = computed(() => summary.value?.csat_distribution || { 1: 0, 2: 0, 3: 0, 4: 0, 5: 0 })
const agentBreakdown = computed(() => data.value?.agent_breakdown || [])
const owners = computed(() => data.value?.owners || [])
const canFilterOwner = computed(() => Boolean(data.value?.can_filter_owner))
const channelOptions = computed(() => data.value?.channel_options || [
  { value: 'Zalo OA', label: 'Zalo OA' },
  { value: 'Email', label: 'Email' },
])

function formatInt(value) {
  return value == null ? '—' : new Intl.NumberFormat('en-US').format(Number(value))
}

function formatMetric(value) {
  return value == null ? '—' : new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 }).format(Number(value))
}

function formatPercent(value) {
  return value == null ? '—' : `${formatMetric(value)}%`
}

function csatBarWidth(count) {
  const total = Number(summary.value?.csat_count) || 0
  if (!total || !count) return '0%'
  return `${Math.round((Number(count) / total) * 100)}%`
}

async function loadReport() {
  loading.value = true
  errorMessage.value = ''
  try {
    const request = {
      start_date: filters.startDate,
      end_date: filters.endDate,
      channel: filters.channel || null,
      owner: filters.owner || null,
    }
    data.value = await call('doublet_crm.reports.get_contact_center_frt_csat', request)
    appliedFilters.value = request
  } catch (error) {
    data.value = null
    errorMessage.value = message(error)
  } finally {
    loading.value = false
  }
}

function resetFilters() {
  Object.assign(filters, reportDatePreset('30-days'), { channel: '', owner: '' })
  loadReport()
}

function restoreFilters(saved) {
  Object.assign(filters, {
    startDate: saved.start_date || filters.startDate,
    endDate: saved.end_date || filters.endDate,
    channel: saved.channel || '',
    owner: saved.owner || '',
  })
  loadReport()
}

onMounted(loadReport)
</script>
