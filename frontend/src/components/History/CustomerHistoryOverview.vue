<template>
  <section class="min-w-0 flex-1 overflow-y-auto px-3 py-4 sm:px-6 sm:py-5" :aria-label="__('Customer 360 Overview')">
    <!-- Header -->
    <div class="mb-4 flex flex-wrap items-center justify-between gap-2">
      <div class="min-w-0">
        <h2 class="text-base font-semibold text-ink-gray-9">
          {{ doctype === 'DoubleT Deal' ? __('Deal History & Linked Records') : __('Customer 360° History') }}
        </h2>
        <p class="mt-0.5 text-xs text-ink-gray-5">
          {{
            doctype === 'DoubleT Deal'
              ? __('Source Lead, Quotations and Orders scoped strictly to this Deal.')
              : __('Live projection of Source Leads, Deals, Quotations and Orders within your permissions.')
          }}
        </p>
      </div>
      <div class="flex shrink-0 items-center gap-2">
        <Button variant="subtle" icon="refresh-cw" :label="__('Refresh')" :loading="loading" @click="load" />
      </div>
    </div>

    <!-- Loading Skeleton (prevents layout shift) -->
    <div v-if="loading && !history" class="space-y-4">
      <div class="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div v-for="n in 4" :key="n" class="h-20 animate-pulse rounded-xl border border-outline-gray-2 bg-surface-gray-1" />
      </div>
      <div class="h-44 animate-pulse rounded-xl border border-outline-gray-2 bg-surface-gray-1" />
    </div>

    <!-- Error state -->
    <div v-else-if="error" role="alert" class="rounded-xl border border-red-200 bg-red-50/70 p-4 text-sm text-red-700">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <span>{{ error }}</span>
        <Button variant="subtle" :label="__('Retry')" @click="load" />
      </div>
    </div>

    <!-- Content -->
    <div v-else-if="history" class="space-y-5">
      <!-- Permission completeness notice (unknown != 0) -->
      <div
        v-if="!history.complete"
        role="status"
        class="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50/70 px-3.5 py-2.5 text-xs text-amber-900"
      >
        <FeatherIcon name="shield" class="mt-0.5 size-4 shrink-0 text-amber-700" aria-hidden="true" />
        <span>{{ __('Some linked records are hidden or unavailable based on your current permissions.') }}</span>
      </div>

      <!-- KPI Summary Cards -->
      <div class="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div
          v-for="card in summaryCards"
          :key="card.key"
          class="min-w-0 rounded-xl border border-outline-gray-2 bg-surface-white p-3.5 transition-colors duration-150 hover:border-outline-gray-3"
        >
          <div class="flex items-center justify-between gap-2">
            <span class="truncate text-xs font-medium text-ink-gray-5">{{ __(card.label) }}</span>
            <FeatherIcon :name="card.icon" class="size-4 shrink-0 text-ink-gray-4" aria-hidden="true" />
          </div>
          <div class="mt-1.5 text-xl font-semibold tabular-nums text-ink-gray-9">
            {{ card.value }}
          </div>
          <div v-if="card.sub" class="mt-0.5 truncate text-xs tabular-nums text-ink-gray-5">
            {{ card.sub }}
          </div>
        </div>
      </div>

      <!-- Deal: Linked Customer & Source Lead Context -->
      <div v-if="doctype === 'DoubleT Deal'" class="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <div class="min-w-0 rounded-xl border border-outline-gray-2 bg-surface-white p-3.5">
          <div class="text-xs font-medium text-ink-gray-5">{{ __('Source Lead') }}</div>
          <div class="mt-1.5 min-w-0">
            <RouterLink
              v-if="history.linked_source_lead && !history.linked_source_lead.restricted"
              :to="{ name: 'LeadDetail', params: { leadId: history.linked_source_lead.name } }"
              class="block truncate text-sm font-medium text-blue-600 hover:underline"
            >
              {{ history.linked_source_lead.label }}
            </RouterLink>
            <span
              v-else-if="history.linked_source_lead?.restricted"
              class="inline-flex items-center gap-1 rounded-full bg-surface-gray-2 px-2 py-0.5 text-xs text-ink-gray-6"
            >
              <FeatherIcon name="lock" class="size-3" aria-hidden="true" />
              {{ __('Restricted') }}
            </span>
            <span v-else class="text-sm text-ink-gray-5">—</span>
          </div>
        </div>

        <div class="min-w-0 rounded-xl border border-outline-gray-2 bg-surface-white p-3.5">
          <div class="text-xs font-medium text-ink-gray-5">{{ __('Contact') }}</div>
          <div class="mt-1.5 min-w-0">
            <RouterLink
              v-if="history.linked_contact && !history.linked_contact.restricted"
              :to="{ name: 'ContactDetail', params: { contactId: history.linked_contact.name } }"
              class="block truncate text-sm font-medium text-blue-600 hover:underline"
            >
              {{ history.linked_contact.label }}
            </RouterLink>
            <span v-else-if="history.linked_contact?.restricted" class="text-xs text-ink-gray-6">{{ __('Restricted') }}</span>
            <span v-else class="text-sm text-ink-gray-5">—</span>
          </div>
        </div>

        <div class="min-w-0 rounded-xl border border-outline-gray-2 bg-surface-white p-3.5">
          <div class="text-xs font-medium text-ink-gray-5">{{ __('Company') }}</div>
          <div class="mt-1.5 min-w-0">
            <RouterLink
              v-if="history.linked_company && !history.linked_company.restricted"
              :to="{ name: 'CompanyDetail', params: { companyId: history.linked_company.name } }"
              class="block truncate text-sm font-medium text-blue-600 hover:underline"
            >
              {{ history.linked_company.label }}
            </RouterLink>
            <span v-else-if="history.linked_company?.restricted" class="text-xs text-ink-gray-6">{{ __('Restricted') }}</span>
            <span v-else class="text-sm text-ink-gray-5">—</span>
          </div>
        </div>
      </div>

      <!-- Source Leads (Contact / Company) -->
      <div v-if="doctype !== 'DoubleT Deal'" class="rounded-xl border border-outline-gray-2 bg-surface-white">
        <div class="flex items-center justify-between gap-2 border-b border-outline-gray-2 px-4 py-3">
          <h3 class="text-sm font-semibold text-ink-gray-9">{{ __('Source Leads') }}</h3>
          <span class="rounded-full bg-surface-gray-2 px-2 py-0.5 text-xs font-medium tabular-nums text-ink-gray-7">
            {{ formatCountDisplay(history.counts.source_leads) }}
          </span>
        </div>
        <div v-if="!history.permissions.leads" class="p-4 text-xs text-ink-gray-5">
          {{ __('You do not have permission to view Leads.') }}
        </div>
        <div v-else-if="!history.source_leads.length" class="p-4 text-xs text-ink-gray-5">
          {{ __('No converted source Leads linked.') }}
        </div>
        <ul v-else class="divide-y divide-outline-gray-1">
          <li v-for="lead in history.source_leads" :key="lead.name" class="flex flex-wrap items-center justify-between gap-2 px-4 py-3">
            <div class="min-w-0 flex-1">
              <RouterLink
                :to="{ name: 'LeadDetail', params: { leadId: lead.name } }"
                class="block truncate text-sm font-medium text-ink-gray-9 hover:text-blue-600 hover:underline"
              >
                {{ lead.label }}
              </RouterLink>
              <div class="mt-0.5 flex flex-wrap items-center gap-2 text-xs text-ink-gray-5">
                <span v-if="lead.source">{{ lead.source }}</span>
                <span v-if="lead.converted_on">{{ __('Converted') }}: {{ lead.converted_on }}</span>
              </div>
            </div>
            <Badge :label="__(lead.status || 'Lead')" variant="subtle" theme="blue" />
          </li>
        </ul>
      </div>

      <!-- Contacts (Company only) -->
      <div v-if="doctype === 'DoubleT Company'" class="rounded-xl border border-outline-gray-2 bg-surface-white">
        <div class="flex items-center justify-between gap-2 border-b border-outline-gray-2 px-4 py-3">
          <h3 class="text-sm font-semibold text-ink-gray-9">{{ __('Contacts') }}</h3>
          <span class="rounded-full bg-surface-gray-2 px-2 py-0.5 text-xs font-medium tabular-nums text-ink-gray-7">
            {{ formatCountDisplay(history.counts.contacts) }}
          </span>
        </div>
        <div v-if="!history.permissions.contacts" class="p-4 text-xs text-ink-gray-5">
          {{ __('You do not have permission to view Contacts.') }}
        </div>
        <div v-else-if="!history.contacts.length" class="p-4 text-xs text-ink-gray-5">
          {{ __('No Contacts linked to this Company.') }}
        </div>
        <ul v-else class="divide-y divide-outline-gray-1">
          <li v-for="c in history.contacts" :key="c.name" class="flex flex-wrap items-center justify-between gap-2 px-4 py-3">
            <div class="min-w-0 flex-1">
              <RouterLink
                :to="{ name: 'ContactDetail', params: { contactId: c.name } }"
                class="block truncate text-sm font-medium text-ink-gray-9 hover:text-blue-600 hover:underline"
              >
                {{ c.label }}
              </RouterLink>
              <div class="mt-0.5 flex flex-wrap items-center gap-2 text-xs text-ink-gray-5">
                <span v-if="c.job_title">{{ c.job_title }}</span>
                <span v-if="c.email" class="break-all">{{ c.email }}</span>
                <span v-if="c.phone">{{ c.phone }}</span>
              </div>
            </div>
          </li>
        </ul>
      </div>

      <!-- Deals (Contact / Company) -->
      <div v-if="doctype !== 'DoubleT Deal'" class="rounded-xl border border-outline-gray-2 bg-surface-white">
        <div class="flex flex-wrap items-center justify-between gap-2 border-b border-outline-gray-2 px-4 py-3">
          <div class="flex items-center gap-2">
            <h3 class="text-sm font-semibold text-ink-gray-9">{{ __('Deals') }}</h3>
            <span class="rounded-full bg-surface-gray-2 px-2 py-0.5 text-xs font-medium tabular-nums text-ink-gray-7">
              {{ formatCountDisplay(history.counts.deals) }}
            </span>
          </div>
          <Button
            v-if="canCreateDeal"
            variant="subtle"
            icon-left="plus"
            :label="__('Create Deal')"
            @click="emit('create-deal')"
          />
        </div>
        <div v-if="!history.permissions.deals" class="p-4 text-xs text-ink-gray-5">
          {{ __('You do not have permission to view Deals.') }}
        </div>
        <div v-else-if="!history.deals.length" class="p-4 text-xs text-ink-gray-5">
          {{ __('No Deals found.') }}
        </div>
        <ul v-else class="divide-y divide-outline-gray-1">
          <li v-for="deal in history.deals" :key="deal.name" class="flex flex-wrap items-center justify-between gap-2 px-4 py-3 transition-colors hover:bg-surface-gray-1/60">
            <div class="min-w-0 flex-1">
              <RouterLink
                :to="{ name: 'DealDetail', params: { dealId: deal.name } }"
                class="block truncate text-sm font-medium text-ink-gray-9 hover:text-blue-600 hover:underline"
              >
                {{ deal.label }}
              </RouterLink>
              <div class="mt-0.5 flex flex-wrap items-center gap-2 text-xs text-ink-gray-5">
                <span v-if="deal.expected_close_date">{{ __('Close') }}: {{ deal.expected_close_date }}</span>
              </div>
            </div>
            <div class="flex shrink-0 items-center gap-2">
              <span v-if="deal.amount != null" class="text-sm font-medium tabular-nums text-ink-gray-8">
                {{ formatCurrencyValue(deal.amount, deal.currency) }}
              </span>
              <Badge :label="__(deal.stage || 'Open')" variant="subtle" :theme="deal.won_on ? 'green' : deal.lost_on ? 'red' : 'blue'" />
            </div>
          </li>
        </ul>
      </div>

      <!-- Quotations & Orders Grid -->
      <div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <!-- Quotations -->
        <div class="min-w-0 rounded-xl border border-outline-gray-2 bg-surface-white">
          <div class="flex flex-wrap items-center justify-between gap-2 border-b border-outline-gray-2 px-4 py-3">
            <div class="flex items-center gap-2">
              <h3 class="text-sm font-semibold text-ink-gray-9">{{ __('Quotations') }}</h3>
              <span class="rounded-full bg-surface-gray-2 px-2 py-0.5 text-xs font-medium tabular-nums text-ink-gray-7">
                {{ formatCountDisplay(history.counts.quotations) }}
              </span>
            </div>
            <Button
              v-if="doctype === 'DoubleT Deal' && canCreateQuotation"
              variant="subtle"
              icon-left="plus"
              :label="__('Create Quotation')"
              @click="router.push({ name: 'QuotationCreate', query: { deal: docname } })"
            />
          </div>
          <div v-if="!history.permissions.quotations" class="p-4 text-xs text-ink-gray-5">
            {{ __('You do not have permission to view Quotations.') }}
          </div>
          <div v-else-if="!history.quotations.length" class="p-4 text-xs text-ink-gray-5">
            {{ __('No readable Quotations.') }}
          </div>
          <ul v-else class="divide-y divide-outline-gray-1">
            <li v-for="q in history.quotations" :key="q.name" class="flex flex-wrap items-center justify-between gap-2 px-4 py-3">
              <div class="min-w-0 flex-1">
                <RouterLink
                  :to="{ name: 'QuotationDetail', params: { quotationId: q.name } }"
                  class="block truncate text-sm font-medium text-ink-gray-9 hover:text-blue-600 hover:underline"
                >
                  {{ q.name }}
                </RouterLink>
                <div class="mt-0.5 text-xs text-ink-gray-5">
                  {{ q.quotation_date || '—' }}
                  <span v-if="q.valid_until"> · {{ __('Valid until') }} {{ q.valid_until }}</span>
                </div>
              </div>
              <div class="flex shrink-0 items-center gap-2">
                <span class="text-sm font-medium tabular-nums text-ink-gray-8">{{ formatCurrencyValue(q.grand_total, q.currency) }}</span>
                <Badge :label="__(q.status || 'Draft')" variant="subtle" :theme="q.status === 'Accepted' ? 'green' : q.status === 'Rejected' ? 'red' : 'gray'" />
              </div>
            </li>
          </ul>
        </div>

        <!-- Orders -->
        <div class="min-w-0 rounded-xl border border-outline-gray-2 bg-surface-white">
          <div class="flex items-center justify-between gap-2 border-b border-outline-gray-2 px-4 py-3">
            <h3 class="text-sm font-semibold text-ink-gray-9">{{ __('Orders') }}</h3>
            <span class="rounded-full bg-surface-gray-2 px-2 py-0.5 text-xs font-medium tabular-nums text-ink-gray-7">
              {{ formatCountDisplay(history.counts.orders) }}
            </span>
          </div>
          <div v-if="!history.permissions.orders" class="p-4 text-xs text-ink-gray-5">
            {{ __('You do not have permission to view Orders.') }}
          </div>
          <div v-else-if="!history.orders.length" class="p-4 text-xs text-ink-gray-5">
            {{ __('No readable Orders.') }}
          </div>
          <ul v-else class="divide-y divide-outline-gray-1">
            <li v-for="o in history.orders" :key="o.name" class="flex flex-wrap items-center justify-between gap-2 px-4 py-3">
              <div class="min-w-0 flex-1">
                <RouterLink
                  :to="{ name: 'OrderDetail', params: { orderId: o.name } }"
                  class="block truncate text-sm font-medium text-ink-gray-9 hover:text-blue-600 hover:underline"
                >
                  {{ o.name }}
                  <span v-if="o.external_order_id" class="ml-1 text-xs font-normal text-ink-gray-5">#{{ o.external_order_id }}</span>
                </RouterLink>
                <div class="mt-0.5 text-xs text-ink-gray-5">
                  {{ o.order_source || __('Manual') }} · {{ o.order_date || '—' }}
                </div>
              </div>
              <div class="flex shrink-0 items-center gap-2">
                <span class="text-sm font-medium tabular-nums text-ink-gray-8">{{ formatCurrencyValue(o.total, o.currency) }}</span>
                <Badge :label="__(o.status || 'Draft')" variant="subtle" :theme="o.status === 'Completed' ? 'green' : o.status === 'Cancelled' ? 'red' : 'blue'" />
              </div>
            </li>
          </ul>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { Badge, Button, FeatherIcon, call } from 'frappe-ui'
import { formatCountDisplay, formatCurrencyValue } from '@/utils/history'

const props = defineProps({
  doctype: { type: String, required: true },
  docname: { type: String, required: true },
  canCreateDeal: { type: Boolean, default: false },
  canCreateQuotation: { type: Boolean, default: false },
})

const emit = defineEmits(['create-deal'])
const router = useRouter()

const history = ref(null)
const loading = ref(false)
const error = ref('')
let requestId = 0

const summaryCards = computed(() => {
  if (!history.value) return []
  const c = history.value.counts || {}
  const orderTotal = (history.value.orders || []).reduce((sum, o) => sum + (Number(o.total) || 0), 0)
  const quoteTotal = (history.value.quotations || []).reduce((sum, q) => sum + (Number(q.grand_total) || 0), 0)

  if (props.doctype === 'DoubleT Deal') {
    return [
      { key: 'lead', label: 'Source Lead', value: history.value.source_leads?.length ? '1' : history.value.linked_source_lead?.restricted ? '—' : '0', icon: 'user-check' },
      { key: 'quotations', label: 'Quotations', value: formatCountDisplay(c.quotations), sub: quoteTotal ? formatCurrencyValue(quoteTotal) : '', icon: 'file-text' },
      { key: 'orders', label: 'Orders', value: formatCountDisplay(c.orders), sub: orderTotal ? formatCurrencyValue(orderTotal) : '', icon: 'shopping-bag' },
      { key: 'status', label: 'Scope', value: __('Deal Only'), sub: __('Isolated'), icon: 'shield' },
    ]
  }
  return [
    { key: 'leads', label: 'Source Leads', value: formatCountDisplay(c.source_leads), icon: 'user-check' },
    { key: 'deals', label: 'Deals', value: formatCountDisplay(c.deals), icon: 'briefcase' },
    { key: 'quotations', label: 'Quotations', value: formatCountDisplay(c.quotations), sub: quoteTotal ? formatCurrencyValue(quoteTotal) : '', icon: 'file-text' },
    { key: 'orders', label: 'Orders', value: formatCountDisplay(c.orders), sub: orderTotal ? formatCurrencyValue(orderTotal) : '', icon: 'shopping-bag' },
  ]
})

async function load() {
  if (!props.doctype || !props.docname) return
  const id = ++requestId
  loading.value = true
  error.value = ''
  try {
    const res = await call('doublet_crm.api.history.get_customer_history', {
      doctype: props.doctype,
      docname: props.docname,
    })
    if (id !== requestId) return
    history.value = res
  } catch (e) {
    if (id !== requestId) return
    error.value = e?.messages?.join?.('; ') || e?.message || __('Failed to load customer history')
  } finally {
    if (id === requestId) loading.value = false
  }
}

watch(
  () => [props.doctype, props.docname],
  () => {
    history.value = null
    load()
  },
  { immediate: true },
)

onBeforeUnmount(() => {
  requestId++
})
</script>
