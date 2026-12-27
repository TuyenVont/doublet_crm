<template>
  <div class="flex h-full min-h-0 flex-col overflow-hidden bg-surface-white">
    <LayoutHeader>
      <template #left-header><ViewBreadcrumbs routeName="Quotations" /></template>
      <template #right-header>
        <div class="flex flex-wrap items-center gap-2">
          <Button v-if="canManageApproval" variant="subtle" :label="__('Discount Approval')" iconLeft="sliders" @click="showApprovalSettings = true" />
          <Button variant="subtle" :label="__('Templates')" iconLeft="layers" @click="router.push({ name: 'QuotationTemplates' })" />
          <Button v-if="canCreate" variant="solid" :label="__('Create Quotation')" iconLeft="plus" @click="router.push({ name: 'QuotationCreate' })" />
        </div>
      </template>
    </LayoutHeader>
    <div class="dt-list-toolbar flex flex-wrap items-center gap-2 border-b border-outline-gray-2 bg-surface-white px-4 py-3 sm:px-5">
      <TextInput v-model="search" size="md" type="search" class="w-full sm:w-80" :placeholder="__('Search quotation, customer or deal')" @keyup.enter="load(true)" />
      <select v-model="status" class="dt-filter-select" @change="load(true)">
        <option value="">{{ __('All statuses') }}</option><option v-for="s in statuses" :key="s" :value="s">{{ __(s) }}</option>
      </select>
      <select v-model="expiryFilter" class="dt-filter-select" @change="load(true)">
        <option value="">{{ __('All validity') }}</option>
        <option value="expired">{{ __('Expired') }}</option>
        <option value="not_expired">{{ __('Not Expired') }}</option>
      </select>
      <select v-model="approvalFilter" class="dt-filter-select" @change="load(true)">
        <option value="">{{ __('All approvals') }}</option>
        <option v-for="a in approvalStatuses" :key="a" :value="a">{{ __(a) }}</option>
      </select>
      <Button :label="__('Search')" @click="load(true)" /><Button :label="__('Refresh')" :loading="loading" @click="load(true)" />
    </div>
    <div class="min-h-0 flex-1 overflow-auto p-4 sm:p-5">
      <ErrorMessage v-if="error" :message="error" />
      <div v-if="loading && !rows.length" class="p-8 text-center text-sm text-ink-gray-5">{{ __('Loading quotations...') }}</div>
      <div v-else-if="!rows.length && !error" class="p-8 text-center text-sm text-ink-gray-5">{{ __('No quotations found.') }}</div>
      <div v-else-if="rows.length" class="overflow-x-auto rounded-xl border border-outline-gray-2 bg-surface-white shadow-sm">
        <table class="w-full min-w-[900px] border-collapse text-left text-sm">
          <thead>
            <tr class="text-xs font-semibold">
              <th class="relative px-4 py-3 whitespace-nowrap" :style="getColumnStyle('name')">{{ __('Quotation') }}<span class="dt-col-resizer" :class="{ 'is-resizing': resizingKey === 'name' }" @pointerdown="startResize('name', $event)" @dblclick="resetColumnWidth('name')" /></th>
              <th class="relative px-3 py-3" :style="getColumnStyle('customer')">{{ __('Customer') }}<span class="dt-col-resizer" :class="{ 'is-resizing': resizingKey === 'customer' }" @pointerdown="startResize('customer', $event)" @dblclick="resetColumnWidth('customer')" /></th>
              <th class="relative px-3 py-3" :style="getColumnStyle('deal')">{{ __('Deal') }}<span class="dt-col-resizer" :class="{ 'is-resizing': resizingKey === 'deal' }" @pointerdown="startResize('deal', $event)" @dblclick="resetColumnWidth('deal')" /></th>
              <th class="relative px-3 py-3 whitespace-nowrap" :style="getColumnStyle('date')">{{ __('Date') }}<span class="dt-col-resizer" :class="{ 'is-resizing': resizingKey === 'date' }" @pointerdown="startResize('date', $event)" @dblclick="resetColumnWidth('date')" /></th>
              <th class="relative px-3 py-3 whitespace-nowrap" :style="getColumnStyle('valid_until')">{{ __('Valid Until') }}<span class="dt-col-resizer" :class="{ 'is-resizing': resizingKey === 'valid_until' }" @pointerdown="startResize('valid_until', $event)" @dblclick="resetColumnWidth('valid_until')" /></th>
              <th class="relative px-3 py-3 whitespace-nowrap" :style="getColumnStyle('status')">{{ __('Status') }}<span class="dt-col-resizer" :class="{ 'is-resizing': resizingKey === 'status' }" @pointerdown="startResize('status', $event)" @dblclick="resetColumnWidth('status')" /></th>
              <th class="relative px-3 py-3 whitespace-nowrap" :style="getColumnStyle('approval')">{{ __('Approval') }}<span class="dt-col-resizer" :class="{ 'is-resizing': resizingKey === 'approval' }" @pointerdown="startResize('approval', $event)" @dblclick="resetColumnWidth('approval')" /></th>
              <th class="relative px-4 py-3 text-right whitespace-nowrap" :style="getColumnStyle('grand_total')">{{ __('Grand Total') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in rows" :key="row.name" class="cursor-pointer border-t hover:bg-surface-gray-1" @click="router.push({ name: 'QuotationDetail', params: { quotationId: row.name } })">
              <td class="px-4 py-3 whitespace-nowrap font-medium"><button class="text-[#0B1A5C] hover:text-[#2F5BFF] hover:underline">{{ row.name }}</button></td>
              <td class="px-3 py-3">{{ customerLabels[row.company || row.contact] || row.company || row.contact || '—' }}</td>
              <td class="px-3 py-3"><button v-if="dealLabels[row.deal]" class="text-left hover:text-[#2F5BFF] hover:underline" @click.stop="openDeal(row.deal)">{{ dealLabels[row.deal] }}</button><span v-else>—</span></td>
              <td class="px-3 py-3 tabular-nums whitespace-nowrap">{{ row.quotation_date ? formatDisplayDate(row.quotation_date) : '—' }}</td>
              <td class="px-3 py-3 tabular-nums whitespace-nowrap">{{ row.valid_until ? formatDisplayDate(row.valid_until) : '—' }}</td>
              <td class="px-3 py-3 whitespace-nowrap">
                <span class="inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap shrink-0" :class="statusBadgeClass(row.status)">{{ __(row.status) }}</span>
                <span v-if="isQuotationExpired(row, siteToday)" class="ml-1.5 inline-flex rounded-full border border-red-300 bg-red-100 px-2 py-0.5 text-xs font-semibold text-red-800 whitespace-nowrap shrink-0">{{ __('Expired') }}</span>
              </td>
              <td class="px-3 py-3 whitespace-nowrap">
                <span
                  v-if="row.approval_status"
                  class="inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap shrink-0"
                  :class="approvalBadgeClass(row.approval_status)"
                >
                  {{ __(row.approval_status) }}
                </span>
                <span v-else class="inline-flex rounded-full border border-slate-300 bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700 whitespace-nowrap shrink-0">{{ __('Legacy / Unknown') }}</span>
              </td>
              <td class="px-4 py-3 text-right font-semibold tabular-nums whitespace-nowrap">{{ money(row.grand_total, row.currency) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
    <div class="flex shrink-0 flex-wrap items-center justify-between gap-2 border-t border-outline-gray-2 bg-surface-white px-4 py-2.5 text-xs text-ink-gray-6 sm:px-5">
      <span class="tabular-nums">{{ __('Showing {0} quotations', [rows.length]) }}</span>
      <Button v-if="hasMore" :label="__('Load More')" :loading="loading" @click="load(false)" />
    </div>
    <DiscountApprovalSettingsModal v-model="showApprovalSettings" />
  </div>
</template>
<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Button, ErrorMessage, TextInput, call } from 'frappe-ui'
import LayoutHeader from '@/components/LayoutHeader.vue'
import ViewBreadcrumbs from '@/components/ViewBreadcrumbs.vue'
import DiscountApprovalSettingsModal from '@/components/Modals/DiscountApprovalSettingsModal.vue'
import { useResizableColumns } from '@/composables/useResizableColumns'
import { approvalBadgeClass, isQuotationExpired, message, money } from '@/utils/quotation'
import { formatDisplayDate } from '@/utils'

const { resizingKey, getColumnStyle, startResize, resetColumnWidth } = useResizableColumns(
  'quotations',
  { name: 150, customer: 200, deal: 220, date: 115, valid_until: 115, status: 135, approval: 140, grand_total: 150 },
  { name: 110, customer: 120, deal: 120, date: 96, valid_until: 96, status: 110, approval: 110, grand_total: 120 },
)

const router = useRouter()
const statuses = ['Draft', 'Sent', 'Accepted', 'Rejected']
const approvalStatuses = ['Required', 'Pending', 'Approved', 'Rejected', 'Not Required']
const search = ref(''), status = ref(''), expiryFilter = ref(''), approvalFilter = ref(''), rows = ref([]), error = ref('')
const customerLabels = ref({})
const dealLabels = ref({})
const loading = ref(false), hasMore = ref(false), canCreate = ref(false), canManageApproval = ref(false)
const siteToday = ref('')
const showApprovalSettings = ref(false)
const statusBadgeClass = value => ({
  Draft: 'bg-slate-200 text-slate-800 border border-slate-300',
  Sent: 'bg-blue-100 text-blue-800 border border-blue-300',
  Accepted: 'bg-emerald-100 text-emerald-800 border border-emerald-300',
  Rejected: 'bg-red-100 text-red-800 border border-red-300',
}[value] || 'bg-slate-100 text-slate-700 border border-slate-300')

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
async function ensureSiteToday() {
  if (siteToday.value) return siteToday.value
  try {
    const res = await call('doublet_crm.doublet_crm.doctype.doublet_quotation.doublet_quotation.get_site_today')
    if (res?.today) siteToday.value = res.today
  } catch { /* fallback handled by helper */ }
  return siteToday.value || new Date().toISOString().slice(0, 10)
}
async function load(reset) {
  if (loading.value) return
  loading.value = true
  error.value = ''
  if (reset) { rows.value = []; hasMore.value = false; dealLabels.value = {} }
  try {
    await ensureSiteToday()
    const data = await call('doublet_crm.doublet_crm.doctype.doublet_quotation.doublet_quotation.list_quotations', {
      search: search.value.trim(), status: status.value, expiry: expiryFilter.value,
      approval_status: approvalFilter.value, limit_start: rows.value.length, limit_page_length: 20,
    })
    rows.value.push(...(data || [])); hasMore.value = data?.length === 20
    await Promise.allSettled([loadCustomerLabels(data || []), loadDealLabels(data || [])])
  } catch (e) { error.value = message(e) } finally { loading.value = false }
}
onMounted(async () => {
  status.value = router.currentRoute.value.query.status || ''
  load(true)
  const [createRes, approvalRes] = await Promise.allSettled([
    call('frappe.client.has_permission', { doctype: 'DoubleT Quotation', docname: '', perm_type: 'create' }),
    call('doublet_crm.doublet_crm.doctype.doublet_quotation.doublet_quotation.get_discount_approval_settings'),
  ])
  canCreate.value = createRes.status === 'fulfilled' && Boolean(createRes.value?.has_permission)
  canManageApproval.value = approvalRes.status === 'fulfilled' && Boolean(approvalRes.value?.can_manage)
})
</script>
