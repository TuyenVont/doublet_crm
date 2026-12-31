<template>
  <div class="min-w-0 space-y-5">
    <ReportsFilters
      v-model:start-date="filters.startDate"
      v-model:end-date="filters.endDate"
      v-model:salesperson="filters.owner"
      :salesperson-options="salespeople"
      :salesperson-supported="canFilterOwner"
      person-label="Owner"
      all-people-label="All owners"
      :person-unsupported-text="data && !canFilterOwner ? __('Sales User view is scoped to your own records.') : ''"
      :show-compare="false"
      :loading="loading"
      report-key="marketing-roi"
      :export-filters="appliedFilters || {}"
      :export-enabled="Boolean(appliedFilters)"
      @apply="loadReport"
      @reset="resetFilters"
      @restore="restoreFilters"
    />

    <section class="rounded-xl border border-outline-gray-2 bg-surface-white p-4" :aria-label="__('Marketing filters')">
      <div class="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <label class="block min-w-0">
          <span class="mb-1.5 block text-xs font-medium text-ink-gray-6">{{ __('Campaign') }}</span>
          <select
            v-model="filters.campaign"
            class="dt-filter-select h-9 w-full rounded border border-outline-gray-2 bg-white text-sm text-ink-gray-9"
            style="background-color: #ffffff"
            :disabled="loading"
            @change="loadReport"
          >
            <option value="">{{ __('All campaigns') }}</option>
            <option v-for="item in campaignOptions" :key="item.value" :value="item.value">
              {{ item.label }}
            </option>
          </select>
        </label>

        <label class="block min-w-0">
          <span class="mb-1.5 block text-xs font-medium text-ink-gray-6">{{ __('Lead Source') }}</span>
          <select
            v-model="filters.source"
            class="dt-filter-select h-9 w-full rounded border border-outline-gray-2 bg-white text-sm text-ink-gray-9"
            style="background-color: #ffffff"
            :disabled="loading"
            @change="loadReport"
          >
            <option value="">{{ __('All sources') }}</option>
            <option v-for="item in sourceOptions" :key="item.value" :value="item.value">
              {{ item.label }}
            </option>
          </select>
        </label>

        <label class="block min-w-0">
          <span class="mb-1.5 block text-xs font-medium text-ink-gray-6">{{ __('UTM Source') }}</span>
          <select
            v-model="filters.utmSource"
            class="dt-filter-select h-9 w-full rounded border border-outline-gray-2 bg-white text-sm text-ink-gray-9"
            style="background-color: #ffffff"
            :disabled="loading"
            @change="loadReport"
          >
            <option value="">{{ __('All UTM sources') }}</option>
            <option v-for="item in UTM_SOURCE_SUGGESTIONS" :key="item" :value="item">
              {{ item }}
            </option>
          </select>
        </label>

        <label class="block min-w-0">
          <span class="mb-1.5 block text-xs font-medium text-ink-gray-6">{{ __('Group attribution by') }}</span>
          <select
            v-model="filters.groupBy"
            class="dt-filter-select h-9 w-full rounded border border-outline-gray-2 bg-white text-sm text-ink-gray-9"
            style="background-color: #ffffff"
            :disabled="loading"
            @change="loadReport"
          >
            <option value="source_medium">{{ __('UTM Source / Medium') }}</option>
            <option value="utm_source">{{ __('UTM Source') }}</option>
            <option value="utm_medium">{{ __('UTM Medium') }}</option>
            <option value="source">{{ __('Lead Source') }}</option>
          </select>
        </label>
      </div>
    </section>

    <div v-if="permissionDenied" class="rounded-xl border border-outline-gray-2 bg-surface-gray-1 p-6 text-center" role="alert">
      <h2 class="font-semibold text-ink-gray-9">{{ __('Permission required') }}</h2>
      <p class="mt-1 text-sm text-ink-gray-5">{{ __('You do not have permission to view marketing ROI and customer journey reports.') }}</p>
    </div>

    <div v-else-if="errorMessage" class="rounded-xl border border-outline-gray-2 bg-surface-gray-1 p-6 text-center" role="alert">
      <h2 class="font-semibold text-ink-gray-9">{{ __('Unable to load marketing report') }}</h2>
      <p class="mt-1 text-sm text-ink-gray-5">{{ errorMessage }}</p>
      <Button class="mt-4" :label="__('Try again')" :loading="loading" @click="loadReport" />
    </div>

    <template v-else-if="data">
      <!-- KPI Summary Cards -->
      <section class="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4" :aria-label="__('Marketing ROI summary')">
        <article class="min-w-0 rounded-xl border border-outline-gray-2 bg-surface-white p-4">
          <p class="text-sm text-ink-gray-5">{{ __('Total Cost') }}</p>
          <p class="mt-2 truncate text-2xl font-semibold tabular-nums text-ink-gray-9">
            {{ formatMoney(roiSummary.total_effective_cost) }}
          </p>
          <p class="mt-1 text-xs tabular-nums text-ink-gray-5">
            {{ __('Actual') }}: {{ formatMoney(roiSummary.total_actual_cost) }} &middot; {{ __('Budget') }}: {{ formatMoney(roiSummary.total_budget) }}
          </p>
        </article>

        <article class="min-w-0 rounded-xl border border-outline-gray-2 bg-surface-white p-4">
          <p class="text-sm text-ink-gray-5">{{ __('Campaign Revenue') }}</p>
          <p class="mt-2 truncate text-2xl font-semibold tabular-nums text-ink-gray-9">
            {{ formatMoney(roiSummary.total_revenue) }}
          </p>
          <p class="mt-1 text-xs tabular-nums text-ink-gray-5">
            {{ formatInt(roiSummary.total_orders) }} {{ __('orders') }} &middot; {{ formatInt(roiSummary.total_deals) }} {{ __('deals') }} &middot; {{ formatInt(roiSummary.total_leads) }} {{ __('leads') }}
          </p>
        </article>

        <article class="min-w-0 rounded-xl border border-outline-gray-2 bg-surface-white p-4">
          <p class="text-sm text-ink-gray-5">{{ __('ROAS') }}</p>
          <p class="mt-2 text-2xl font-semibold tabular-nums text-ink-gray-9">
            {{ formatRoasSafe(roiSummary.overall_roas) }}
          </p>
          <p class="mt-1 text-xs text-ink-gray-5">
            {{ __('Revenue divided by effective cost') }}
          </p>
        </article>

        <article class="min-w-0 rounded-xl border border-outline-gray-2 bg-surface-white p-4">
          <p class="text-sm text-ink-gray-5">{{ __('ROI (%)') }}</p>
          <p
            class="mt-2 text-2xl font-semibold tabular-nums"
            :class="roiValueClass(roiSummary.overall_roi_percent)"
          >
            {{ formatRoiSafe(roiSummary.overall_roi_percent) }}
          </p>
          <p class="mt-1 text-xs tabular-nums text-ink-gray-5">
            {{ __('CPL') }}: {{ formatMoneyOrNA(roiSummary.overall_cpl) }} &middot; {{ __('CAC') }}: {{ formatMoneyOrNA(roiSummary.overall_cac) }}
          </p>
        </article>
      </section>

      <!-- Revenue vs Cost Chart by Campaign -->
      <section class="min-w-0 rounded-xl border border-outline-gray-2 bg-surface-white p-4 sm:p-5">
        <div class="flex flex-wrap items-start justify-between gap-3">
          <div class="min-w-0">
            <h2 class="font-semibold text-ink-gray-9">{{ __('Revenue vs Cost by Campaign') }}</h2>
            <p class="mt-1 text-sm text-ink-gray-5">
              {{ __('Booked revenue (Confirmed/Completed orders) compared against actual cost or budget fallback.') }}
            </p>
          </div>
          <div class="flex flex-wrap items-center gap-4 text-xs text-ink-gray-6">
            <span class="inline-flex items-center gap-1.5">
              <span class="inline-block size-2.5 rounded-sm bg-blue-600" aria-hidden="true" />
              {{ __('Revenue') }}
            </span>
            <span class="inline-flex items-center gap-1.5">
              <span class="inline-block size-2.5 rounded-sm bg-amber-500" aria-hidden="true" />
              {{ __('Cost') }}
            </span>
          </div>
        </div>

        <div v-if="roiRows.length" class="mt-5 space-y-4">
          <div v-for="row in roiRows" :key="row.campaign" class="min-w-0 space-y-1.5">
            <div class="flex flex-wrap items-baseline justify-between gap-2 text-sm">
              <span class="min-w-0 truncate font-medium text-ink-gray-9" :title="row.campaign_name">
                {{ row.campaign_name }}
              </span>
              <span class="shrink-0 text-xs tabular-nums text-ink-gray-5">
                {{ __('ROAS') }}: <strong class="text-ink-gray-8">{{ formatRoasSafe(row.roas) }}</strong>
                &middot;
                {{ __('ROI') }}: <strong :class="roiValueClass(row.roi_percent)">{{ formatRoiSafe(row.roi_percent) }}</strong>
              </span>
            </div>
            <div class="space-y-1">
              <div class="flex items-center gap-2">
                <div class="h-3 min-w-0 flex-1 overflow-hidden rounded bg-surface-gray-1">
                  <div
                    class="h-full rounded bg-blue-600 transition-all"
                    :style="{ width: barPct(row.revenue, maxCampaignValue) }"
                    :title="`${__('Revenue')}: ${formatMoney(row.revenue)}`"
                  />
                </div>
                <span class="w-28 shrink-0 text-right text-xs font-medium tabular-nums text-ink-gray-8">
                  {{ formatMoney(row.revenue) }}
                </span>
              </div>
              <div class="flex items-center gap-2">
                <div class="h-3 min-w-0 flex-1 overflow-hidden rounded bg-surface-gray-1">
                  <div
                    class="h-full rounded bg-amber-500 transition-all"
                    :style="{ width: barPct(row.effective_cost, maxCampaignValue) }"
                    :title="`${__('Cost')}: ${formatMoney(row.effective_cost)}`"
                  />
                </div>
                <span class="w-28 shrink-0 text-right text-xs tabular-nums text-ink-gray-6">
                  {{ formatMoney(row.effective_cost) }}
                </span>
              </div>
            </div>
          </div>
        </div>
        <p v-else class="mt-4 rounded-lg bg-surface-gray-1 px-4 py-6 text-center text-sm text-ink-gray-5">
          {{ __('No campaigns matched the selected filters.') }}
        </p>
      </section>

      <!-- Campaign ROI Detail Table -->
      <section class="min-w-0 overflow-hidden rounded-xl border border-outline-gray-2 bg-surface-white">
        <div class="p-4 sm:p-5">
          <h2 class="font-semibold text-ink-gray-9">{{ __('Campaign ROI Breakdown') }}</h2>
          <p class="mt-1 text-sm text-ink-gray-5">
            {{ __('When cost is 0, ROAS and ROI display N/A instead of dividing by zero.') }}
          </p>
        </div>
        <div v-if="roiRows.length" class="overflow-x-auto">
          <table class="min-w-full text-left text-sm">
            <thead class="border-y border-outline-gray-2 bg-surface-gray-1 text-ink-gray-5">
              <tr>
                <th class="whitespace-nowrap px-4 py-3">{{ __('Campaign') }}</th>
                <th class="whitespace-nowrap px-4 py-3">{{ __('Status') }}</th>
                <th class="whitespace-nowrap px-4 py-3">{{ __('Cost source') }}</th>
                <th class="whitespace-nowrap px-4 py-3 text-right">{{ __('Cost') }}</th>
                <th class="whitespace-nowrap px-4 py-3 text-right">{{ __('Leads') }}</th>
                <th class="whitespace-nowrap px-4 py-3 text-right">{{ __('Deals Won') }}</th>
                <th class="whitespace-nowrap px-4 py-3 text-right">{{ __('Orders') }}</th>
                <th class="whitespace-nowrap px-4 py-3 text-right">{{ __('Revenue') }}</th>
                <th class="whitespace-nowrap px-4 py-3 text-right">{{ __('ROAS') }}</th>
                <th class="whitespace-nowrap px-4 py-3 text-right">{{ __('ROI (%)') }}</th>
              </tr>
            </thead>
            <tbody class="text-ink-gray-7">
              <tr v-for="row in roiRows" :key="row.campaign" class="border-t border-outline-gray-1">
                <td class="max-w-xs truncate px-4 py-3 font-medium text-ink-gray-9" :title="row.campaign_name">
                  {{ row.campaign_name }}
                </td>
                <td class="whitespace-nowrap px-4 py-3">
                  <span class="inline-block rounded-full border border-outline-gray-2 bg-surface-gray-1 px-2 py-0.5 text-xs font-medium text-ink-gray-7">
                    {{ row.status ? __(row.status) : '—' }}
                  </span>
                </td>
                <td class="whitespace-nowrap px-4 py-3 text-xs text-ink-gray-6">
                  {{ costSourceLabel(row.cost_source) }}
                </td>
                <td class="whitespace-nowrap px-4 py-3 text-right tabular-nums">{{ formatMoney(row.effective_cost) }}</td>
                <td class="whitespace-nowrap px-4 py-3 text-right tabular-nums">{{ formatInt(row.lead_count) }}</td>
                <td class="whitespace-nowrap px-4 py-3 text-right tabular-nums">{{ formatInt(row.won_deal_count) }}</td>
                <td class="whitespace-nowrap px-4 py-3 text-right tabular-nums">{{ formatInt(row.order_count) }}</td>
                <td class="whitespace-nowrap px-4 py-3 text-right font-medium tabular-nums text-ink-gray-9">{{ formatMoney(row.revenue) }}</td>
                <td class="whitespace-nowrap px-4 py-3 text-right tabular-nums">{{ formatRoasSafe(row.roas) }}</td>
                <td class="whitespace-nowrap px-4 py-3 text-right font-medium tabular-nums" :class="roiValueClass(row.roi_percent)">
                  {{ formatRoiSafe(row.roi_percent) }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-else class="border-t border-outline-gray-1 px-4 py-6 text-center text-sm text-ink-gray-5">
          {{ __('No campaign records found for the selected period.') }}
        </p>
      </section>

      <!-- Customer Journey: Acquisition / Retention / Development -->
      <section class="min-w-0 space-y-4 rounded-xl border border-outline-gray-2 bg-surface-white p-4 sm:p-5">
        <div class="flex flex-wrap items-start justify-between gap-2">
          <div class="min-w-0">
            <h2 class="font-semibold text-ink-gray-9">{{ __('Customer Journey Lifecycle') }}</h2>
            <p class="mt-1 text-sm text-ink-gray-5">
              {{ __('All booked orders in period grouped by Acquisition, Retention, and Development.') }}
            </p>
          </div>
          <div class="text-left text-xs tabular-nums text-ink-gray-6 sm:text-right">
            <p>{{ __('Total booked revenue') }}: <strong class="text-ink-gray-9">{{ formatMoney(journeySummary.total_revenue) }}</strong></p>
            <p>{{ __('Repeat order rate') }}: <strong class="text-ink-gray-9">{{ formatPercentSafe(journeySummary.repeat_order_rate) }}</strong></p>
          </div>
        </div>

        <div class="grid grid-cols-1 gap-3 md:grid-cols-3">
          <article
            v-for="stage in journeyStages"
            :key="stage.journey_stage"
            class="min-w-0 rounded-xl border border-outline-gray-2 bg-surface-white p-4"
          >
            <div class="flex items-center justify-between gap-2">
              <span
                class="inline-block rounded-full border px-2.5 py-0.5 text-xs font-medium"
                :class="journeyStageBadgeClass(stage.journey_stage)"
              >
                {{ __(stage.journey_stage) }}
              </span>
              <span class="text-xs font-medium tabular-nums text-ink-gray-5">
                {{ formatPercentSafe(stage.revenue_share_percent) }} {{ __('revenue') }}
              </span>
            </div>
            <p class="mt-3 text-xl font-semibold tabular-nums text-ink-gray-9">{{ formatMoney(stage.revenue) }}</p>
            <div class="mt-2 h-2 w-full overflow-hidden rounded-full bg-surface-gray-1">
              <div
                class="h-full rounded-full transition-all"
                :class="stageBarClass(stage.journey_stage)"
                :style="{ width: barPct(stage.revenue_share_percent, 100) }"
              />
            </div>
            <p class="mt-2 text-xs tabular-nums text-ink-gray-5">
              {{ formatInt(stage.order_count) }} {{ __('orders') }} ({{ formatPercentSafe(stage.order_share_percent) }})
              &middot; {{ formatInt(stage.unique_customers) }} {{ __('customers') }}
            </p>
            <p class="mt-1 text-xs tabular-nums text-ink-gray-5">
              {{ __('Avg Order Value') }}: {{ formatMoneyOrNA(stage.avg_order_value) }}
            </p>
          </article>
        </div>

        <!-- Stacked Revenue Share Bar -->
        <div v-if="Number(journeySummary.total_revenue) > 0" class="space-y-1.5">
          <p class="text-xs font-medium text-ink-gray-6">{{ __('Revenue share across lifecycle stages') }}</p>
          <div class="flex h-4 w-full overflow-hidden rounded-full bg-surface-gray-1" role="img" :aria-label="__('Customer journey revenue share')">
            <div
              v-for="stage in journeyStages"
              :key="`bar-${stage.journey_stage}`"
              :class="stageBarClass(stage.journey_stage)"
              :style="{ width: `${Math.max(0, Number(stage.revenue_share_percent) || 0)}%` }"
              :title="`${__(stage.journey_stage)}: ${formatPercentSafe(stage.revenue_share_percent)}`"
            />
          </div>
        </div>

        <!-- Segment Breakdown -->
        <div class="overflow-x-auto rounded-lg border border-outline-gray-2">
          <table class="min-w-full text-left text-sm">
            <thead class="bg-surface-gray-1 text-ink-gray-5">
              <tr>
                <th class="whitespace-nowrap px-4 py-2.5">{{ __('Customer Segment') }}</th>
                <th class="whitespace-nowrap px-4 py-2.5 text-right">{{ __('Orders') }}</th>
                <th class="whitespace-nowrap px-4 py-2.5 text-right">{{ __('Acquisition') }}</th>
                <th class="whitespace-nowrap px-4 py-2.5 text-right">{{ __('Retention') }}</th>
                <th class="whitespace-nowrap px-4 py-2.5 text-right">{{ __('Development') }}</th>
                <th class="whitespace-nowrap px-4 py-2.5 text-right">{{ __('Revenue') }}</th>
              </tr>
            </thead>
            <tbody class="text-ink-gray-7">
              <tr v-for="seg in journeySegments" :key="seg.customer_segment" class="border-t border-outline-gray-1">
                <td class="whitespace-nowrap px-4 py-2.5">
                  <span
                    class="inline-block rounded-full border px-2 py-0.5 text-xs font-medium"
                    :class="customerSegmentBadgeClass(seg.customer_segment)"
                  >
                    {{ __(seg.customer_segment) }}
                  </span>
                </td>
                <td class="whitespace-nowrap px-4 py-2.5 text-right tabular-nums">{{ formatInt(seg.order_count) }}</td>
                <td class="whitespace-nowrap px-4 py-2.5 text-right tabular-nums">{{ formatInt(seg.acquisition_orders) }}</td>
                <td class="whitespace-nowrap px-4 py-2.5 text-right tabular-nums">{{ formatInt(seg.retention_orders) }}</td>
                <td class="whitespace-nowrap px-4 py-2.5 text-right tabular-nums">{{ formatInt(seg.development_orders) }}</td>
                <td class="whitespace-nowrap px-4 py-2.5 text-right font-medium tabular-nums text-ink-gray-9">{{ formatMoney(seg.revenue) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <!-- Source & UTM Attribution Table -->
      <section class="min-w-0 overflow-hidden rounded-xl border border-outline-gray-2 bg-surface-white">
        <div class="p-4 sm:p-5">
          <h2 class="font-semibold text-ink-gray-9">{{ __('UTM & Channel Attribution Funnel') }}</h2>
          <p class="mt-1 text-sm text-ink-gray-5">
            {{ __('Funnel performance grouped by the selected attribution dimension.') }}
          </p>
        </div>
        <div v-if="utmRows.length" class="overflow-x-auto">
          <table class="min-w-full text-left text-sm">
            <thead class="border-y border-outline-gray-2 bg-surface-gray-1 text-ink-gray-5">
              <tr>
                <th class="whitespace-nowrap px-4 py-3">{{ __('Channel / Source') }}</th>
                <th class="whitespace-nowrap px-4 py-3 text-right">{{ __('Leads') }}</th>
                <th class="whitespace-nowrap px-4 py-3 text-right">{{ __('Deals') }}</th>
                <th class="whitespace-nowrap px-4 py-3 text-right">{{ __('Orders') }}</th>
                <th class="whitespace-nowrap px-4 py-3 text-right">{{ __('Revenue') }}</th>
                <th class="whitespace-nowrap px-4 py-3 text-right">{{ __('Revenue Share') }}</th>
                <th class="whitespace-nowrap px-4 py-3 text-right">{{ __('Lead to Deal') }}</th>
                <th class="whitespace-nowrap px-4 py-3 text-right">{{ __('Deal to Order') }}</th>
                <th class="whitespace-nowrap px-4 py-3 text-right">{{ __('Avg Order Value') }}</th>
              </tr>
            </thead>
            <tbody class="text-ink-gray-7">
              <tr v-for="row in utmRows" :key="row.key" class="border-t border-outline-gray-1">
                <td class="whitespace-nowrap px-4 py-3 font-medium text-ink-gray-9">{{ row.key }}</td>
                <td class="whitespace-nowrap px-4 py-3 text-right tabular-nums">{{ formatInt(row.lead_count) }}</td>
                <td class="whitespace-nowrap px-4 py-3 text-right tabular-nums">{{ formatInt(row.deal_count) }}</td>
                <td class="whitespace-nowrap px-4 py-3 text-right tabular-nums">{{ formatInt(row.order_count) }}</td>
                <td class="whitespace-nowrap px-4 py-3 text-right font-medium tabular-nums text-ink-gray-9">{{ formatMoney(row.revenue) }}</td>
                <td class="whitespace-nowrap px-4 py-3 text-right tabular-nums">{{ formatPercentSafe(row.revenue_share_percent) }}</td>
                <td class="whitespace-nowrap px-4 py-3 text-right tabular-nums">{{ formatPercentSafe(row.lead_to_deal_rate) }}</td>
                <td class="whitespace-nowrap px-4 py-3 text-right tabular-nums">{{ formatPercentSafe(row.deal_to_order_rate) }}</td>
                <td class="whitespace-nowrap px-4 py-3 text-right tabular-nums">{{ formatMoneyOrNA(row.avg_order_value) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-else class="border-t border-outline-gray-1 px-4 py-6 text-center text-sm text-ink-gray-5">
          {{ __('No attribution data matched the selected filters.') }}
        </p>
      </section>

      <!-- Source Origin Distribution (source / utm_source / utm_medium) -->
      <section class="grid grid-cols-1 gap-4 lg:grid-cols-3" :aria-label="__('Customer origin distribution')">
        <article
          v-for="dist in distributionCards"
          :key="dist.key"
          class="min-w-0 rounded-xl border border-outline-gray-2 bg-surface-white p-4"
        >
          <h3 class="text-sm font-semibold text-ink-gray-9">{{ __(dist.title) }}</h3>
          <div v-if="dist.rows.length" class="mt-3 space-y-2.5">
            <div v-for="item in dist.rows" :key="`${dist.key}-${item.key}`" class="space-y-1 text-xs">
              <div class="flex items-center justify-between gap-2">
                <span class="min-w-0 truncate font-medium text-ink-gray-8" :title="item.key">{{ item.key }}</span>
                <span class="shrink-0 tabular-nums text-ink-gray-6">
                  {{ formatInt(item.lead_count) }}L / {{ formatInt(item.order_count) }}O &middot; {{ formatPercentSafe(item.revenue_share_percent) }}
                </span>
              </div>
              <div class="h-1.5 w-full overflow-hidden rounded-full bg-surface-gray-1">
                <div
                  class="h-full rounded-full bg-surface-gray-7"
                  :style="{ width: barPct(item.revenue > 0 ? item.revenue_share_percent : item.lead_share_percent, 100) }"
                />
              </div>
            </div>
          </div>
          <p v-else class="mt-3 text-xs text-ink-gray-5">{{ __('No data in selected period.') }}</p>
        </article>
      </section>
    </template>

    <div v-else class="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4" aria-live="polite">
      <div v-for="index in 4" :key="index" class="h-28 animate-pulse rounded-xl bg-surface-gray-2" />
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { Button, call } from 'frappe-ui'

import ReportsFilters from '@/components/Reports/ReportsFilters.vue'
import {
  customerSegmentBadgeClass,
  journeyStageBadgeClass,
  UTM_SOURCE_SUGGESTIONS,
} from '@/utils/marketingAttribution'
import { isPermissionError, reportDatePreset } from '@/utils/reportFilters'
import { message, money } from '@/utils/quotation'

const initialRange = reportDatePreset('30-days')
const filters = reactive({
  startDate: initialRange.startDate,
  endDate: initialRange.endDate,
  owner: '',
  campaign: '',
  source: '',
  utmSource: '',
  groupBy: 'source_medium',
})

const data = ref(null)
const loading = ref(false)
const errorMessage = ref('')
const permissionDenied = ref(false)
const appliedFilters = ref(null)

const roiSummary = computed(() => data.value?.campaign_roi?.summary || {})
const roiRows = computed(() => data.value?.campaign_roi?.rows || [])
const utmRows = computed(() => data.value?.utm_attribution?.rows || [])
const journeySummary = computed(() => data.value?.customer_journey?.summary || {})
const journeyStages = computed(() => data.value?.customer_journey?.stages || [])
const journeySegments = computed(() => data.value?.customer_journey?.by_segment || [])
const salespeople = computed(() => data.value?.salespeople || [])
const campaignOptions = computed(() => data.value?.campaigns || [])
const sourceOptions = computed(() => data.value?.sources || [])
const canFilterOwner = computed(() => Boolean(data.value?.can_filter_owner))

const maxCampaignValue = computed(() => {
  const vals = roiRows.value.flatMap((row) => [Number(row.revenue) || 0, Number(row.effective_cost) || 0])
  return Math.max(...vals, 1)
})

const distributionCards = computed(() => {
  const dist = data.value?.source_distributions || {}
  return [
    { key: 'source', title: 'Distribution by Lead Source', rows: (dist.source || []).slice(0, 6) },
    { key: 'utm_source', title: 'Distribution by UTM Source', rows: (dist.utm_source || []).slice(0, 6) },
    { key: 'utm_medium', title: 'Distribution by UTM Medium', rows: (dist.utm_medium || []).slice(0, 6) },
  ]
})

function formatInt(value) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return '0'
  return new Intl.NumberFormat('en-US', { maximumFractionDigits: 0 }).format(Number(value))
}

function formatMoney(value) {
  const num = Number(value)
  if (!Number.isFinite(num)) return money(0, data.value?.currency)
  return money(num, data.value?.currency)
}

function formatMoneyOrNA(value) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return 'N/A'
  return money(Number(value), data.value?.currency)
}

function formatRoasSafe(value) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return 'N/A'
  return `${Number(value).toFixed(2)}x`
}

function formatRoiSafe(value) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return 'N/A'
  const num = Number(value)
  return `${num > 0 ? '+' : ''}${num.toFixed(1)}%`
}

function formatPercentSafe(value) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return 'N/A'
  return `${Number(value).toFixed(1)}%`
}

function roiValueClass(value) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return 'text-ink-gray-5'
  return Number(value) >= 0 ? 'text-emerald-700' : 'text-red-600'
}

function costSourceLabel(source) {
  if (source === 'actual_cost') return __('Actual cost')
  if (source === 'budget') return __('Budget fallback')
  return __('No cost')
}

function stageBarClass(stage) {
  if (stage === 'Acquisition') return 'bg-blue-500'
  if (stage === 'Retention') return 'bg-emerald-500'
  if (stage === 'Development') return 'bg-violet-500'
  return 'bg-gray-400'
}

function barPct(value, max) {
  const num = Number(value)
  const denom = Number(max)
  if (!Number.isFinite(num) || !Number.isFinite(denom) || denom <= 0 || num <= 0) return '0%'
  return `${Math.min(100, Math.max(2, (num / denom) * 100)).toFixed(1)}%`
}

async function loadReport() {
  loading.value = true
  errorMessage.value = ''
  permissionDenied.value = false
  try {
    const request = {
      start_date: filters.startDate,
      end_date: filters.endDate,
      owner: filters.owner || null,
      campaign: filters.campaign || null,
      source: filters.source || null,
      utm_source: filters.utmSource || null,
      group_by: filters.groupBy || 'source_medium',
    }
    data.value = await call('doublet_crm.reports.get_marketing_roi_journey', request)
    appliedFilters.value = request
  } catch (error) {
    data.value = null
    permissionDenied.value = isPermissionError(error)
    if (!permissionDenied.value) errorMessage.value = message(error)
  } finally {
    loading.value = false
  }
}

function resetFilters() {
  Object.assign(filters, reportDatePreset('30-days'), {
    owner: '',
    campaign: '',
    source: '',
    utmSource: '',
    groupBy: 'source_medium',
  })
  loadReport()
}

function restoreFilters(saved) {
  Object.assign(filters, {
    startDate: saved.start_date || saved.from_date || filters.startDate,
    endDate: saved.end_date || saved.to_date || filters.endDate,
    owner: saved.owner || saved.salesperson || '',
    campaign: saved.campaign || '',
    source: saved.source || '',
    utmSource: saved.utm_source || '',
    groupBy: saved.group_by || 'source_medium',
  })
  loadReport()
}

onMounted(loadReport)
</script>
