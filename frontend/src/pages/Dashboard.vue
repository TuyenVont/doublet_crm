<template>
  <div class="flex h-full flex-col overflow-auto bg-surface-white">
    <LayoutHeader>
      <template #left-header>
        <ViewBreadcrumbs routeName="Dashboard" :single="true" />
      </template>
      <template #right-header>
        <Button
          :label="__('Refresh')"
          :loading="loading"
          @click="load"
        />
      </template>
    </LayoutHeader>

    <div class="space-y-5 p-4 sm:p-5">
      <div
        v-if="error"
        class="rounded border border-red-200 bg-red-50 p-4 text-sm text-red-700"
      >
        {{ error }}
        <Button
          class="ml-2"
          :label="__('Try again')"
          @click="load"
        />
      </div>

      <div
        v-if="loading && !data"
        class="p-10 text-center text-ink-gray-5"
      >
        {{ __('Loading dashboard...') }}
      </div>

      <template v-else-if="data">
        <div class="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <button
            v-for="card in cards"
            :key="card.key"
            class="dt-kpi-card min-w-0 rounded-xl border border-outline-gray-2 bg-surface-white p-4 text-left shadow-sm transition-all duration-150 hover:border-[var(--dt-royal)] disabled:cursor-not-allowed"
            :disabled="!canAccess(card)"
            @click="open(card.route, card.query)"
          >
            <div class="text-xs font-medium text-ink-gray-5">{{ __(card.label) }}</div>
            <div
              v-if="!canAccess(card)"
              class="mt-2 text-sm text-ink-gray-5"
            >
              {{ __('You do not have access to this data.') }}
            </div>
            <div
              v-else
              class="mt-1.5 text-2xl font-bold tabular-nums whitespace-nowrap text-ink-gray-9"
            >
              {{ card.format === 'money' && data.kpis[card.key] != null ? money(data.kpis[card.key], data.currency) : (data.kpis[card.key] ?? '—') }}
            </div>
            <div class="mt-1 text-xs text-ink-gray-4">{{ __(card.scope) }}</div>
          </button>
        </div>

        <div class="grid grid-cols-1 gap-4 xl:grid-cols-2">
          <section class="min-w-0 rounded-xl border border-outline-gray-2 bg-surface-white p-4 shadow-sm sm:p-5">
            <h2 class="mb-4 text-sm font-semibold text-ink-gray-9">{{ __('Leads by source') }}</h2>
            <Restricted v-if="!data.permissions.leads" />
            <DashboardEmpty
              v-else-if="!data.lead_sources.length"
              :title="__('No leads yet')"
              :description="__('New leads from web, email, or Zalo OA will appear here.')"
            />
            <Bars
              v-else
              :items="data.lead_sources"
              @select="openLeadSource"
            />
          </section>

          <section class="min-w-0 rounded-xl border border-outline-gray-2 bg-surface-white p-4 shadow-sm sm:p-5">
            <h2 class="mb-4 text-sm font-semibold text-ink-gray-9">{{ __('Deals by current stage') }}</h2>
            <Restricted v-if="!data.permissions.deals || !data.permissions.stages" />
            <DashboardEmpty
              v-else-if="!data.deal_stages.length"
              :title="__('No deal stages configured')"
              :description="__('Active pipeline stages and deal counts will appear here.')"
            />
            <Bars
              v-else
              :items="data.deal_stages"
              @select="openDealStage"
            />
          </section>
        </div>

        <section class="rounded-xl border border-outline-gray-2 bg-surface-white p-4 shadow-sm sm:p-5" aria-labelledby="needs-attention-title">
          <div class="flex flex-wrap items-center justify-between gap-3">
            <div><h2 id="needs-attention-title" class="text-sm font-semibold text-ink-gray-9">{{ __('Needs Attention') }}</h2><p class="mt-1 text-xs text-ink-gray-5">{{ data.needs_attention?.semantics || __('Current permission-scoped alerts.') }}</p></div>
            <Button :label="__('View All')" @click="router.push({ name: 'SmartInsightsReport' })" />
          </div>
          <p v-if="data.insights_error" class="mt-3 text-sm text-ink-gray-5" role="status">{{ __('Smart Insights is temporarily unavailable. Existing Dashboard metrics are still available.') }}</p>
          <Restricted v-else-if="!data.permissions.insights" />
          <DashboardEmpty
            v-else-if="!data.needs_attention?.alerts?.length"
            class="mt-3"
            :title="__('No current alerts')"
            :description="__('All readable open deals, quotations, and tasks are currently on track.')"
          />
          <div v-else class="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
            <article
              v-for="alert in data.needs_attention.alerts"
              :key="`${alert.type}-${alert.source_id}`"
              class="min-w-0 rounded-xl border border-outline-gray-2 bg-surface-white p-3 text-left transition-colors hover:bg-surface-gray-1"
            >
              <button type="button" class="w-full text-left" @click="router.push(alert.route)">
                <div class="flex items-center justify-between gap-2">
                  <span class="min-w-0 truncate font-medium text-ink-gray-9">{{ alert.source_label }}</span>
                  <span class="shrink-0 whitespace-nowrap rounded-full px-2 py-0.5 text-xs font-medium" :class="severityClass(alert.severity)">{{ __(alert.severity) }}</span>
                </div>
                <p v-if="!(alert.reasons?.length > 1)" class="mt-2 line-clamp-2 text-xs text-ink-gray-6">{{ alert.reason }}</p>
              </button>
              <div v-if="alert.reasons?.length > 1" class="mt-2">
                <button
                  type="button"
                  class="inline-flex items-center gap-1 text-xs font-medium text-[var(--dt-royal)] hover:underline"
                  :aria-expanded="expandedAlertKey === alertKey(alert)"
                  @click.stop="toggleAlertReasons(alert)"
                >
                  <span>{{ __('{0} alert reasons', [alert.alert_count || alert.reasons.length]) }}</span>
                  <span aria-hidden="true">{{ expandedAlertKey === alertKey(alert) ? '▴' : '▾' }}</span>
                </button>
                <ul
                  v-if="expandedAlertKey === alertKey(alert)"
                  class="mt-2 space-y-1 rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-2 text-xs text-ink-gray-7"
                >
                  <li v-for="(reason, rIdx) in alert.reasons" :key="rIdx" class="flex items-start gap-1.5">
                    <span class="mt-1 size-1.5 shrink-0 rounded-full bg-[var(--dt-royal)]" aria-hidden="true" />
                    <span class="break-words">{{ reason }}</span>
                  </li>
                </ul>
              </div>
            </article>
          </div>
        </section>

        <section class="min-w-0 rounded-xl border border-outline-gray-2 bg-surface-white p-4 shadow-sm sm:p-5">
          <div class="flex flex-wrap items-center justify-between gap-3">
            <div><h2 class="text-sm font-semibold text-ink-gray-9">{{ __('Upcoming Activities') }}</h2><p class="mt-1 text-xs text-ink-gray-5">{{ __('Readable scheduled appointments and unfinished tasks, ordered by due time.') }}</p></div>
            <div class="flex flex-wrap items-center gap-2">
              <Button :label="__('Tasks')" @click="open('Tasks', {})" />
              <Button :label="__('Appointments')" @click="open('Appointments', {})" />
            </div>
          </div>
          <Restricted v-if="!data.permissions.appointments && !data.permissions.tasks" />
          <DashboardEmpty
            v-else-if="!data.upcoming_activities.length"
            class="mt-3"
            :title="__('No upcoming activities')"
            :description="__('No upcoming activities scheduled yet.')"
          />
          <div v-else class="mt-3 divide-y divide-outline-gray-1 rounded-lg border border-outline-gray-2">
            <button v-for="item in data.upcoming_activities" :key="`${item.type}-${item.name}`" class="flex w-full flex-wrap items-center justify-between gap-3 p-3 text-left transition-colors hover:bg-surface-gray-1" @click="router.push(item.route)">
              <div class="min-w-0"><div class="flex items-center gap-2"><span class="shrink-0 whitespace-nowrap rounded-full bg-surface-gray-2 px-2 py-0.5 text-xs">{{ __(item.type) }}</span><span class="truncate font-medium text-ink-gray-9">{{ item.title }}</span></div><div class="mt-1 text-xs text-ink-gray-5">{{ item.related || __('No related record') }} · {{ item.assigned_to || __('Unassigned') }}</div></div>
              <time class="shrink-0 whitespace-nowrap text-xs font-medium tabular-nums text-ink-gray-6">{{ displayDateTime(item.due_at) }}</time>
            </button>
          </div>
        </section>

        <section class="min-w-0 rounded-xl border border-outline-gray-2 bg-surface-white p-4 shadow-sm sm:p-5">
          <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 class="text-sm font-semibold text-ink-gray-9">{{ __('Quotations to follow up') }}</h2>
              <p class="mt-1 text-xs text-ink-gray-5">
                {{ __('Sent means manually marked as sent and is included only while valid.') }}
              </p>
            </div>
            <Button :label="__('Quotations')" @click="open('Quotations', {})" />
          </div>
          <Restricted v-if="!data.permissions.quotations" />
          <DashboardEmpty
            v-else-if="!data.quotations.length"
            :title="__('No quotations need follow-up')"
            :description="__('All valid sent and draft quotations are up to date.')"
          />
          <div
            v-else
            class="overflow-x-auto rounded-lg border border-outline-gray-2"
          >
            <table class="w-full min-w-[700px] border-collapse text-left text-sm">
              <thead>
                <tr class="text-xs font-semibold">
                  <th class="px-3 py-2.5 whitespace-nowrap">{{ __('Quotation') }}</th>
                  <th class="px-3 py-2.5">{{ __('Customer') }}</th>
                  <th class="px-3 py-2.5">{{ __('Deal') }}</th>
                  <th class="px-3 py-2.5 whitespace-nowrap">{{ __('Status') }}</th>
                  <th class="px-3 py-2.5 whitespace-nowrap">{{ __('Valid until') }}</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="row in data.quotations"
                  :key="row.name"
                  class="cursor-pointer border-t hover:bg-surface-gray-1"
                  @click="open('QuotationDetail', { quotationId: row.name })"
                >
                  <td class="px-3 py-2.5 font-medium whitespace-nowrap text-ink-gray-9">{{ row.name }}</td>
                  <td class="px-3 py-2.5">{{ linkedLabel(row.customer_label, row.customer_restricted) }}</td>
                  <td class="px-3 py-2.5">
                    <button
                      v-if="row.deal"
                      class="text-left hover:text-[var(--dt-royal)] hover:underline"
                      @click.stop="open('DealDetail', { dealId: row.deal })"
                    >
                      {{ row.deal_label }}
                    </button>
                    <span v-else>{{ linkedLabel(row.deal_label, row.deal_restricted) }}</span>
                  </td>
                  <td class="px-3 py-2.5 whitespace-nowrap"><span :class="quotationStatusClass(row.display_status)">{{ __(row.display_status) }}</span></td>
                  <td class="px-3 py-2.5 tabular-nums whitespace-nowrap">{{ formatDisplayDate(row.valid_until) || '—' }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </template>
    </div>
  </div>
</template>

<script setup>
import { h, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Button, call } from 'frappe-ui'

import LayoutHeader from '@/components/LayoutHeader.vue'
import ViewBreadcrumbs from '@/components/ViewBreadcrumbs.vue'
import { money } from '@/utils/quotation'
import { formatDisplayDate, formatDisplayDateTime } from '@/utils/reportFilters'

const router = useRouter()
const data = ref(null)
const loading = ref(false)
const error = ref('')

const cards = [
  { key: 'leads', label: 'Total Leads', scope: 'Current total', permissions: ['leads'], route: 'Leads', query: {} },
  { key: 'open_deals', label: 'Open Deals', scope: 'Current total', permissions: ['deals', 'stages'], route: 'Deals', query: { lifecycle: 'OPEN' } },
  { key: 'won_deals', label: 'Won Deals', scope: 'Current total', permissions: ['deals', 'stages'], route: 'Deals', query: { lifecycle: 'WON' } },
  { key: 'draft_quotations', label: 'Draft Quotations', scope: 'Current total', permissions: ['quotations'], route: 'Quotations', query: { status: 'Draft' } },
  { key: 'booked_sales', label: 'Booked Sales', scope: 'All Confirmed / Completed Orders', format: 'money', permissions: ['orders'], route: 'Orders', query: {} },
  { key: 'booked_orders', label: 'Booked Orders', scope: 'All Confirmed / Completed Orders', permissions: ['orders'], route: 'Orders', query: { booked: '1' } },
  { key: 'critical_alerts', label: 'Critical Alerts', scope: 'Current alerts', permissions: ['insights'], route: 'SmartInsightsReport', query: { severity: 'critical' } },
  { key: 'upcoming_appointments', label: 'Upcoming Appointments', scope: 'Next 7 days', permissions: ['appointments'], route: 'Appointments', query: { time: 'upcoming' } },
]
const severityClass = value => value === 'critical' ? 'bg-red-100 text-red-700' : 'bg-yellow-100 text-yellow-700'
const quotationStatusClass = value => ({ Expired: 'inline-flex whitespace-nowrap rounded-full bg-red-100 px-2.5 py-0.5 text-xs font-medium text-red-700', Sent: 'inline-flex whitespace-nowrap rounded-full bg-blue-100 px-2.5 py-0.5 text-xs font-medium text-blue-700', Draft: 'inline-flex whitespace-nowrap rounded-full bg-gray-100 px-2.5 py-0.5 text-xs font-medium text-gray-700' }[value] || '')
const displayDateTime = value => formatDisplayDateTime(value) || '—'

const expandedAlertKey = ref('')
const alertKey = (alert) => `${alert.type}-${alert.source_id}`
function toggleAlertReasons(alert) {
  const key = alertKey(alert)
  expandedAlertKey.value = expandedAlertKey.value === key ? '' : key
}

function openLeadSource(item) {
  const source = item?.source != null ? String(item.source) : ''
  router.push({ name: 'Leads', query: { source: source || '__none__' } })
}

function openDealStage(item) {
  if (!item?.name) return
  router.push({ name: 'Deals', query: { stage: item.name } })
}

const Bars = {
  props: ['items'],
  emits: ['select'],
  setup(props, { emit }) {
    return () => h(
      'div',
      { class: 'space-y-1.5' },
      props.items.map((item) => h(
        'button',
        {
          type: 'button',
          class: 'block w-full cursor-pointer rounded-lg px-2 py-1.5 text-left transition-colors hover:bg-surface-gray-1 focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--dt-royal)]',
          onClick: () => emit('select', item),
        },
        [
          h('div', { class: 'space-y-1.5' }, [
            h('div', { class: 'flex justify-between gap-3 text-xs sm:text-sm' }, [
              h('span', { class: 'truncate text-ink-gray-8' }, __(item.label || item.name)),
              h('span', { class: 'shrink-0 font-semibold tabular-nums whitespace-nowrap text-ink-gray-9' }, String(item.count)),
            ]),
            h('div', { class: 'h-2 rounded-full bg-surface-gray-2' }, [
              h('div', {
                class: 'h-2 rounded-full bg-[var(--dt-royal)] transition-all duration-300',
                style: {
                  width: `${Math.max(4, item.count / Math.max(...props.items.map((entry) => entry.count), 1) * 100)}%`,
                },
              }),
            ]),
          ]),
        ],
      )),
    )
  },
}

const DashboardEmpty = {
  props: ['title', 'description'],
  setup(props) {
    return () => h(
      'div',
      { class: 'rounded-lg border border-dashed border-outline-gray-2 bg-surface-gray-1 px-4 py-6 text-center' },
      [
        h('p', { class: 'text-sm font-medium text-ink-gray-8' }, props.title),
        props.description ? h('p', { class: 'mt-1 text-xs text-ink-gray-5' }, props.description) : null,
      ],
    )
  },
}

const Restricted = {
  setup() {
    return () => h(
      'div',
      { class: 'py-8 text-sm text-ink-gray-5' },
      __('You do not have permission to view this data.'),
    )
  },
}

function canAccess(card) {
  return card.permissions.every((permission) => data.value.permissions[permission])
}

function linkedLabel(label, restricted) {
  if (label) return label
  return restricted ? __('Restricted') : '—'
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    data.value = await call('doublet_crm.dashboard.get_overview')
  } catch (requestError) {
    error.value = requestError?.message || __('Could not load dashboard.')
  } finally {
    loading.value = false
  }
}

function open(name, query) {
  const isDetail = ['DealDetail', 'QuotationDetail'].includes(name)
  router.push({
    name,
    params: isDetail ? query : {},
    query: isDetail ? {} : query,
  })
}

onMounted(load)
</script>
