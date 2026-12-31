<template>
  <div class="flex h-full min-h-0 flex-col overflow-hidden bg-surface-white">
    <LayoutHeader>
      <template #left-header><ViewBreadcrumbs routeName="Orders" /></template>
      <template #right-header><Button v-if="canCreate" variant="solid" :label="__('Create Order')" iconLeft="plus" @click="router.push({ name: 'OrderCreate' })" /></template>
    </LayoutHeader>
    <div class="dt-list-toolbar flex flex-wrap items-center gap-2 border-b border-outline-gray-2 bg-surface-white px-4 py-3 sm:px-5">
      <TextInput v-model="search" size="md" type="search" class="w-full sm:w-80" :placeholder="__('Search order, customer or deal')" @keyup.enter="load(true)" />
      <select v-model="status" class="dt-filter-select" @change="load(true)">
        <option value="">{{ __('All statuses') }}</option><option v-for="s in statuses" :key="s" :value="s">{{ __(s) }}</option>
      </select>
      <select v-model="source" class="dt-filter-select" @change="load(true)">
        <option value="">{{ __('All sources') }}</option><option value="Manual">{{ __('Manual') }}</option><option value="WooCommerce">WooCommerce</option>
      </select>
      <Button :label="__('Search')" @click="load(true)" /><Button :label="__('Refresh')" :loading="loading" @click="load(true)" />
    </div>
    <div class="min-h-0 flex-1 overflow-auto p-4 sm:p-5">
      <ErrorMessage v-if="error" :message="error" />
      <div v-if="loading && !rows.length" class="p-8 text-center text-sm text-ink-gray-5">{{ __('Loading orders...') }}</div>
      <div v-else-if="!rows.length && !error" class="p-8 text-center text-sm text-ink-gray-5">{{ __('No orders found.') }}</div>
      <div v-else-if="rows.length" class="overflow-x-auto rounded-xl border border-outline-gray-2 bg-surface-white shadow-sm">
        <table class="w-full min-w-[820px] border-collapse text-left text-sm">
          <thead>
            <tr class="text-xs font-semibold">
              <th class="relative px-4 py-3 whitespace-nowrap" :style="getColumnStyle('name')">{{ __('Order') }}<span class="dt-col-resizer" :class="{ 'is-resizing': resizingKey === 'name' }" @pointerdown="startResize('name', $event)" @dblclick="resetColumnWidth('name')" /></th>
              <th class="relative px-3 py-3" :style="getColumnStyle('customer')">{{ __('Customer') }}<span class="dt-col-resizer" :class="{ 'is-resizing': resizingKey === 'customer' }" @pointerdown="startResize('customer', $event)" @dblclick="resetColumnWidth('customer')" /></th>
              <th class="relative px-3 py-3 whitespace-nowrap" :style="getColumnStyle('source')">{{ __('Source') }}<span class="dt-col-resizer" :class="{ 'is-resizing': resizingKey === 'source' }" @pointerdown="startResize('source', $event)" @dblclick="resetColumnWidth('source')" /></th>
              <th class="relative px-3 py-3 whitespace-nowrap" :style="getColumnStyle('date')">{{ __('Date') }}<span class="dt-col-resizer" :class="{ 'is-resizing': resizingKey === 'date' }" @pointerdown="startResize('date', $event)" @dblclick="resetColumnWidth('date')" /></th>
              <th class="relative px-3 py-3 whitespace-nowrap" :style="getColumnStyle('status')">{{ __('CRM Status') }}<span class="dt-col-resizer" :class="{ 'is-resizing': resizingKey === 'status' }" @pointerdown="startResize('status', $event)" @dblclick="resetColumnWidth('status')" /></th>
              <th class="relative px-3 py-3 whitespace-nowrap" :style="getColumnStyle('source_status')">{{ __('Source Status') }}<span class="dt-col-resizer" :class="{ 'is-resizing': resizingKey === 'source_status' }" @pointerdown="startResize('source_status', $event)" @dblclick="resetColumnWidth('source_status')" /></th>
              <th class="relative px-4 py-3 text-right whitespace-nowrap" :style="getColumnStyle('total')">{{ __('Total') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in rows" :key="row.name" class="cursor-pointer border-t hover:bg-surface-gray-1" @click="router.push({ name: 'OrderDetail', params: { orderId: row.name } })">
              <td class="px-4 py-3 whitespace-nowrap font-medium"><button class="text-[#0B1A5C] hover:text-[#2F5BFF] hover:underline">{{ row.name }}</button><div v-if="row.external_order_id" class="text-xs text-ink-gray-5 tabular-nums">#{{ row.external_order_id }}</div></td>
              <td class="px-3 py-3"><RouterLink v-if="row.company || row.contact" class="hover:text-[#2F5BFF] hover:underline" :to="customerRoute(row)" @click.stop>{{ customerLabels[row.company || row.contact] || row.company || row.contact }}</RouterLink><span v-else>—</span></td>
              <td class="px-3 py-3 whitespace-nowrap"><span class="inline-flex rounded-full bg-surface-gray-2 px-2.5 py-0.5 text-xs whitespace-nowrap">{{ row.order_source || __('Manual') }}</span></td>
              <td class="px-3 py-3 tabular-nums whitespace-nowrap">{{ row.order_date ? formatDisplayDate(row.order_date) : '—' }}</td>
              <td class="px-3 py-3 whitespace-nowrap"><span class="inline-flex rounded-full px-2.5 py-0.5 text-xs font-medium whitespace-nowrap" :class="statusClass(row.status)">{{ __(row.status) }}</span></td>
              <td class="px-3 py-3 whitespace-nowrap">{{ row.source_order_status || '—' }}</td>
              <td class="px-4 py-3 text-right font-semibold tabular-nums whitespace-nowrap">{{ money(row.total, row.currency) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
    <div class="flex shrink-0 flex-wrap items-center justify-between gap-2 border-t border-outline-gray-2 bg-surface-white px-4 py-2.5 text-xs text-ink-gray-6 sm:px-5">
      <span class="tabular-nums">{{ __('Showing {0} orders', [rows.length]) }}</span>
      <Button v-if="hasMore" :label="__('Load More')" :loading="loading" @click="load(false)" />
    </div>
  </div>
</template>
<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Button, ErrorMessage, TextInput, call } from 'frappe-ui'
import LayoutHeader from '@/components/LayoutHeader.vue'
import ViewBreadcrumbs from '@/components/ViewBreadcrumbs.vue'
import { useResizableColumns } from '@/composables/useResizableColumns'
import { money, message } from '@/utils/quotation'
import { formatDisplayDate } from '@/utils'

const { resizingKey, getColumnStyle, startResize, resetColumnWidth } = useResizableColumns(
  'orders',
  { name: 160, customer: 220, source: 120, date: 115, status: 130, source_status: 130, total: 145 },
  { name: 110, customer: 120, source: 96, date: 96, status: 110, source_status: 100, total: 120 },
)

const router = useRouter()
const statuses = ['Draft', 'Confirmed', 'Completed', 'Cancelled']
const search = ref(''), status = ref(''), source = ref(''), rows = ref([]), error = ref('')
const customerLabels = ref({})
const dealLabels = ref({})
const loading = ref(false), hasMore = ref(false), canCreate = ref(false)
let requestVersion = 0
const statusClass = value => ({ Draft: 'bg-gray-100 text-gray-700', Confirmed: 'bg-yellow-100 text-yellow-700', Completed: 'bg-green-100 text-green-700', Cancelled: 'bg-red-100 text-red-700' }[value] || 'bg-surface-gray-2')
function customerRoute(row) {
  return row.company ? { name: 'CompanyDetail', params: { companyId: row.company } } : { name: 'ContactDetail', params: { contactId: row.contact } }
}
async function loadCustomerLabels(data) {
  const names = (field) => [...new Set(data.map(row => row[field]).filter(Boolean))]
  const [companies, contacts] = await Promise.allSettled([
    names('company').length ? call('frappe.client.get_list', { doctype: 'DoubleT Company', fields: ['name', 'company_name'], filters: { name: ['in', names('company')] }, limit_page_length: 20 }) : [],
    names('contact').length ? call('frappe.client.get_list', { doctype: 'DoubleT Contact', fields: ['name', 'first_name', 'last_name'], filters: { name: ['in', names('contact')] }, limit_page_length: 20 }) : [],
  ])
  if (companies.status === 'fulfilled') for (const c of companies.value) customerLabels.value[c.name] = c.company_name || c.name
  if (contacts.status === 'fulfilled') for (const c of contacts.value) customerLabels.value[c.name] = [c.first_name, c.last_name].filter(Boolean).join(' ') || c.name
}
async function loadDealLabels(data) {
  const names = [...new Set(data.map(row => row.deal).filter(Boolean))]
  if (!names.length) return
  const deals = await call('frappe.client.get_list', { doctype: 'DoubleT Deal', fields: ['name', 'deal_title'], filters: { name: ['in', names] }, limit_page_length: names.length })
  for (const deal of deals || []) dealLabels.value[deal.name] = deal.deal_title || __('Unnamed Deal')
}
function openDeal(dealId) { router.push({ name: 'DealDetail', params: { dealId } }) }
async function load(reset) {
  if (loading.value && !reset) return
  const version = ++requestVersion
  loading.value = true
  error.value = ''
  if (reset) { rows.value = []; hasMore.value = false; dealLabels.value = {} }
  try {
    const data = await call('doublet_crm.doublet_crm.doctype.doublet_order.doublet_order.list_orders', { search: search.value.trim(), status: status.value, source: source.value, limit_start: rows.value.length, limit_page_length: 20 })
    if (version !== requestVersion) return
    rows.value.push(...(data || [])); hasMore.value = data?.length === 20
    await Promise.allSettled([loadCustomerLabels(data || []), loadDealLabels(data || [])])
  } catch (e) { if (version === requestVersion) error.value = message(e) } finally { if (version === requestVersion) loading.value = false }
}
onMounted(async () => {
  status.value = router.currentRoute.value.query.status || ''
  load(true)
  try { canCreate.value = Boolean((await call('frappe.client.has_permission', { doctype: 'DoubleT Order', docname: '', perm_type: 'create' }))?.has_permission) } catch { canCreate.value = false }
})
</script>
