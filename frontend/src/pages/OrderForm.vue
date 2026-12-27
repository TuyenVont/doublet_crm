<template>
  <div class="flex h-full flex-col overflow-hidden bg-surface-white">
    <LayoutHeader stack-on-mobile>
      <template #left-header>
        <Button variant="subtle" :label="__('Orders')" @click="router.push({ name: 'Orders' })" />
        <span class="ml-2 text-base font-semibold">{{ isNew ? __('New Order') : (doc?.name || __('Order')) }}</span>
      </template>
      <template #right-header>
        <Button v-if="doc?.quotation && !isNew && canReadQuotation" variant="subtle" :label="__('Back to Quotation')" @click="router.push({ name: 'QuotationDetail', params: { quotationId: doc.quotation } })" />
        <Button v-if="doc?.deal && !isNew && dealLabel" variant="subtle" :label="__('Back to Deal')" @click="router.push({ name: 'DealDetail', params: { dealId: doc.deal } })" />
        <Button v-if="doc && !isNew && !editing && canWrite && doc.status === 'Draft'" :label="__('Edit')" :disabled="saving" @click="startEditing" />
        <Button v-if="doc && !isNew && !editing && canDelete && doc.status === 'Draft'" variant="subtle" theme="red" :label="__('Delete')" :loading="saving" @click="pendingConfirmation = 'delete'" />
        <Button v-if="editable" variant="solid" :label="isNew ? __('Create') : __('Save')" :loading="saving" :disabled="dealLoading || pricingPending" @click="save" />
        <Button v-if="editing" :label="__('Cancel editing')" :disabled="saving" @click="loadDocument" />
      </template>
    </LayoutHeader>
    <div class="flex-1 overflow-auto p-5">
      <div v-if="loading" class="p-8 text-center">{{ __('Loading order...') }}</div>
      <template v-else>
        <ErrorMessage v-if="error" class="mb-4" :message="error" />
        <Button v-if="conflict" class="mb-4" :label="__('Reload latest Order')" @click="loadDocument" />
        <div v-if="doc" class="mx-auto max-w-5xl space-y-5">
          <div v-if="!isNew" class="flex gap-1 border-b border-outline-gray-2" role="tablist" :aria-label="__('Order sections')">
            <Button
              :label="__('Details')"
              variant="ghost"
              :class="activeTab === 'details' ? 'border-b-2 border-ink-gray-8 rounded-b-none' : ''"
              role="tab"
              :aria-selected="activeTab === 'details'"
              @click="activeTab = 'details'"
            />
            <Button
              :label="__('Audit Log')"
              variant="ghost"
              :class="activeTab === 'audit' ? 'border-b-2 border-ink-gray-8 rounded-b-none' : ''"
              role="tab"
              :aria-selected="activeTab === 'audit'"
              @click="activeTab = 'audit'"
            />
          </div>
          <template v-if="isNew || activeTab === 'details'">
          <div class="flex flex-wrap items-center gap-3">
            <span class="rounded bg-surface-gray-2 px-3 py-1 text-sm">{{ __(doc.status) }}</span>
            <span
              v-if="!isNew && doc.journey_stage"
              class="inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold"
              :class="journeyStageBadgeClass(doc.journey_stage)"
            >
              {{ __(doc.journey_stage) }}
            </span>
            <span class="text-sm text-ink-gray-6">{{ doc.currency }}</span>
            <Button v-for="action in statusActions" :key="action.status" :label="__(action.label)" :variant="action.status === 'Confirmed' ? 'solid' : 'subtle'" :theme="action.status === 'Cancelled' ? 'red' : 'gray'" :loading="saving" @click="action.status === 'Cancelled' ? pendingConfirmation = 'cancel' : changeStatus(action.status)" />
          </div>
          <div v-if="!isNew && (doc.source || doc.campaign || doc.utm_source || doc.utm_medium || doc.journey_stage)" class="flex flex-wrap items-center gap-2 rounded-lg border border-outline-gray-2 bg-surface-gray-1/50 px-3.5 py-2.5 text-xs text-ink-gray-7">
            <span class="font-semibold text-ink-gray-8">{{ __('Marketing & Journey') }}:</span>
            <span v-if="doc.source" class="rounded bg-white px-2 py-0.5 border border-outline-gray-2">{{ __('Source') }}: {{ doc.source }}</span>
            <span v-if="doc.campaign" class="rounded bg-white px-2 py-0.5 border border-outline-gray-2">{{ __('Campaign') }}: {{ campaignLabel || __('Restricted campaign') }}</span>
            <span v-if="doc.utm_source" class="rounded bg-white px-2 py-0.5 border border-outline-gray-2 font-mono">utm_source: {{ doc.utm_source }}</span>
            <span v-if="doc.utm_medium" class="rounded bg-white px-2 py-0.5 border border-outline-gray-2 font-mono">utm_medium: {{ doc.utm_medium }}</span>
            <span v-if="doc.customer_segment_snapshot" class="inline-flex items-center rounded-full border px-2 py-0.5 font-medium" :class="customerSegmentBadgeClass(doc.customer_segment_snapshot)">{{ __(doc.customer_segment_snapshot) }}</span>
          </div>
          <div v-if="doc.quotation" class="text-sm">
            {{ __('Source Quotation') }}:
            <RouterLink v-if="canReadQuotation" class="font-medium text-ink-gray-9 underline underline-offset-2 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink-gray-9" :to="{ name: 'QuotationDetail', params: { quotationId: doc.quotation } }">{{ doc.quotation }}</RouterLink><span v-else>{{ __('Restricted quotation') }}</span>
          </div>
          <section v-if="!isNew && doc.order_source === 'WooCommerce'" class="space-y-3 rounded border p-4 text-sm">
            <div class="flex flex-wrap items-center gap-2">
              <strong>WooCommerce</strong>
              <span class="rounded-full bg-surface-gray-2 px-2 py-0.5">#{{ doc.external_order_id }}</span>
              <span class="rounded-full bg-surface-gray-2 px-2 py-0.5">{{ doc.source_order_status || __('Unknown source status') }}</span>
              <span v-if="doc.source_order_updated_at" class="text-ink-gray-5">{{ doc.source_order_updated_at }}</span>
            </div>
            <div class="grid gap-4 sm:grid-cols-3">
              <div><strong class="block">{{ __('Billing') }}</strong><span>{{ doc.billing_name || '—' }}</span><span v-if="doc.billing_email" class="block">{{ doc.billing_email }}</span><span v-if="doc.billing_phone" class="block">{{ doc.billing_phone }}</span><span v-if="doc.billing_address" class="block whitespace-pre-wrap text-ink-gray-6">{{ doc.billing_address }}</span></div>
              <div><strong class="block">{{ __('Shipping') }}</strong><span>{{ doc.shipping_name || '—' }}</span><span v-if="doc.shipping_phone" class="block">{{ doc.shipping_phone }}</span><span v-if="doc.shipping_address" class="block whitespace-pre-wrap text-ink-gray-6">{{ doc.shipping_address }}</span></div>
              <div><strong class="block">{{ __('Payment') }}</strong><span>{{ doc.payment_method_title || doc.payment_method_code || '—' }}</span><span v-if="doc.payment_method_title && doc.payment_method_code" class="block text-ink-gray-5">{{ doc.payment_method_code }}</span></div>
            </div>
          </section>
          <div v-if="!editable" class="grid gap-4 rounded-xl border border-outline-gray-2 p-4 text-sm sm:grid-cols-2">
            <div>{{ __('Customer Type') }}: {{ doc.customer_type }}</div>
            <div>{{ __('Order Date') }}: <span class="tabular-nums">{{ doc.order_date }}</span></div>
            <div v-if="doc.company">{{ __('Company') }}: <RouterLink v-if="companies.some(row => row.name === doc.company)" class="hover:underline" :to="{ name: 'CompanyDetail', params: { companyId: doc.company } }">{{ companyLabel }}</RouterLink><span v-else>{{ __('Restricted company') }}</span></div>
            <div v-if="doc.contact">{{ __('Contact') }}: <RouterLink v-if="contacts.some(row => row.name === doc.contact)" class="hover:underline" :to="{ name: 'ContactDetail', params: { contactId: doc.contact } }">{{ contactLabel }}</RouterLink><span v-else>{{ __('Restricted contact') }}</span></div>
            <div v-if="doc.deal">{{ __('Deal') }}: <RouterLink v-if="dealLabel" class="font-medium text-ink-gray-9 hover:underline" :to="{ name: 'DealDetail', params: { dealId: doc.deal } }">{{ dealLabel }}</RouterLink><span v-else>{{ __('Restricted Deal') }}</span></div>
          </div>
          <fieldset v-else :disabled="saving" class="grid items-stretch gap-4 lg:grid-cols-2">
            <section class="setup-step flex flex-col gap-2">
              <h2 class="setup-step-title"><span>1</span>{{ __('Customer Type') }} *</h2>
              <label class="field"><span class="sr-only">{{ __('Customer Type') }}</span>
                <select v-model="doc.customer_type" :disabled="customerLocked" @change="customerTypeChanged" class="dt-filter-select"><option value="">{{ __('Select') }}</option><option value="PERSONAL">{{ __('Personal') }}</option><option value="COMPANY">{{ __('Company') }}</option></select>
              </label>
              <p v-if="customerLocked" class="setup-guidance">{{ __('The source Quotation determines the customer.') }}</p>
              <p v-else class="setup-guidance">{{ __('Choose Personal or Company to continue.') }}</p>
            </section>
            <section class="setup-step flex flex-col gap-2">
              <h2 class="setup-step-title"><span>2</span>{{ __('Contact / Company') }}</h2>
              <p v-if="!doc.customer_type" class="setup-placeholder">{{ __('Select a customer type first.') }}</p>
              <template v-else>
                <label v-if="doc.customer_type === 'COMPANY'" class="field">{{ __('Company') }} *
                  <Link paged size="control" :value="doc.company" doctype="DoubleT Company" :disabled="customerLocked" :placeholder="__('Select Company')" @change="value => { doc.company = value || ''; companyChanged() }" />
                </label>
                <label class="field">{{ __('Contact') }} {{ doc.customer_type === 'PERSONAL' ? '*' : `(${__('optional')})` }}
                  <Link paged size="control" :value="doc.contact" doctype="DoubleT Contact" :filters="doc.customer_type === 'COMPANY' ? { company: doc.company } : {}" :disabled="customerLocked || (doc.customer_type === 'COMPANY' && !doc.company)" :placeholder="doc.customer_type === 'COMPANY' && !doc.company ? __('Select a Company first') : __('Select Contact')" @change="value => { doc.contact = value || ''; contactChanged() }" />
                </label>
              </template>
            </section>
            <section class="setup-step flex flex-col gap-2">
              <h2 class="setup-step-title"><span>3</span>{{ __('Deal') }} <span class="font-normal text-ink-gray-5">({{ __('optional') }})</span></h2>
              <p v-if="!dealContextReady" class="setup-placeholder">{{ __('Select a customer first.') }}</p>
              <label v-else class="field"><span class="sr-only">{{ __('Deal') }}</span>
                <Link paged size="control" :value="doc.deal" doctype="DoubleT Deal" :filters="dealFilters" :selected-label="dealLabel" :disabled="!!doc.quotation || dealLoading" :placeholder="__('Select Deal')" @change="value => { doc.deal = value || ''; selectDeal() }" />
                <span v-if="dealLoading" class="setup-guidance">{{ __('Loading Deal customer...') }}</span>
                <span v-if="dealError" class="text-xs text-red-600">{{ dealError }}</span>
              </label>
            </section>
            <section class="setup-step flex flex-col gap-2">
              <h2 class="setup-step-title"><span>4</span>{{ __('Order Details') }}</h2>
              <label class="field">{{ __('Order Date') }} *<DoubleTDatePicker v-model="doc.order_date" /></label>
              <label class="field">{{ __('Price List') }}
                <Link paged size="control" :value="doc.price_list" doctype="DoubleT Price List" :filters="{ is_active: 1 }" :disabled="!editable || customerLocked" :placeholder="__('Automatic')" @change="value => { doc.price_list = value || ''; priceListManual = Boolean(value); priceListSource = value ? 'manual' : ''; if (!value) void refreshResolvedPriceList(); pricingContextChanged() }" />
                <span v-if="priceListSourceHint" class="text-xs text-ink-gray-5">{{ priceListSourceHint }}</span>
              </label>
              <label class="field">{{ __('Currency') }}
                <select v-model="doc.currency" :disabled="!editable || customerLocked" class="dt-filter-select w-full" @change="pricingContextChanged()">
                  <option v-for="code in supportedCurrencies" :key="code" :value="code">{{ code }}</option>
                </select>
              </label>
              <p v-if="doc.currency && doc.currency !== baseCurrency" class="text-xs text-ink-gray-5">
                {{ __('Rate') }}: 1 {{ doc.currency }} = {{ doc.exchange_rate || bootRateForCurrency(doc.currency) || '—' }} {{ baseCurrency }}
              </p>
              <p class="text-xs text-ink-gray-5">{{ __('Add products below, review prices, then save.') }}</p>
            </section>
          </fieldset>
          <ErrorMessage v-if="optionsError" :message="optionsError" />
          <div class="overflow-x-auto rounded-xl border border-outline-gray-2">
            <table class="w-full min-w-[760px] table-fixed text-left text-sm">
              <colgroup><col class="w-[26%]" /><col class="w-[15%]" /><col class="w-[10%]" /><col class="w-[16%]" /><col class="w-[14%]" /><col class="w-[14%]" /><col class="w-[5%]" /></colgroup>
              <thead class="bg-surface-gray-1 text-ink-gray-6"><tr><th class="p-2.5 font-medium">{{ __('Product') }}</th><th class="p-2.5 text-right font-medium">{{ __('Unit Price') }} ({{ doc.currency || baseCurrency }})</th><th class="p-2.5 text-right font-medium">{{ __('Quantity') }}</th><th class="p-2.5 font-medium">{{ __('Discount Type') }}</th><th class="p-2.5 text-right font-medium">{{ __('Discount') }}</th><th class="p-2.5 text-right font-medium">{{ __('Line Total') }} ({{ doc.currency || baseCurrency }})</th><th /></tr></thead>
              <tbody>
                <tr v-for="(item, index) in doc.items" :key="item.name || index" class="border-t border-outline-gray-2 align-top">
                  <td class="min-w-0 p-2.5">
                    <Link v-if="editable && !item.name" paged size="control" :value="item.product" doctype="DoubleT Product" :filters="[['is_active', '=', 1], ['product_kind', 'in', ['Standard', 'Variant']]]" :selected-label="item.product_name" :disabled="saving" :placeholder="__('Select product by name or SKU')" @change="value => { item.product = value || ''; selectProduct(item) }" />
                    <span v-else class="break-words">{{ item.product_name || item.product }}</span>
                    <div v-if="item.sku" class="mt-1 text-xs text-ink-gray-5">{{ item.sku }}</div>
                  </td>
                  <td class="min-w-0 p-2.5 text-right tabular-nums"><TextInput v-if="editable" v-model="item.unit_price" type="number" min="0" :step="currencyStep" :disabled="saving" @update:modelValue="markManualPrice(item)" /><span v-else>{{ money(item.unit_price, doc.currency) }}</span><div v-if="itemPricing(item).loading" class="mt-1 text-xs">{{ __('Loading price...') }}</div><div v-if="itemPricing(item).error" class="mt-1 break-words text-xs text-red-600">{{ itemPricing(item).error }}</div></td>
                  <td class="min-w-0 p-2.5 text-right tabular-nums"><TextInput v-if="editable" v-model="item.quantity" type="number" min="0" step="any" :disabled="saving" /><span v-else>{{ item.quantity }}</span></td>
                  <td class="min-w-0 p-2.5"><select v-if="editable" v-model="item.discount_type" :disabled="saving" @change="discountTypeChanged(item)" class="dt-filter-select"><option value="Percentage">{{ __('Percentage') }}</option><option value="Amount">{{ __('Amount') }}</option></select><span v-else>{{ item.discount_type === 'Amount' ? __('Amount') : __('Percentage') }}</span></td>
                  <td class="min-w-0 p-2.5 text-right tabular-nums"><TextInput v-if="editable && item.discount_type === 'Amount'" v-model="item.discount_amount" type="number" min="0" :step="currencyStep" :disabled="saving" /><TextInput v-else-if="editable" v-model="item.discount_percent" type="number" min="0" max="100" step="any" :disabled="saving" /><span v-else>{{ item.discount_type === 'Amount' ? money(item.discount_amount, doc.currency) : `${item.discount_percent || 0}%` }}</span></td>
                  <td class="p-2.5 text-right font-medium tabular-nums">{{ money(editable ? lineAmounts(item, doc.currency).total : item.subtotal, doc.currency) }}</td>
                  <td class="p-2.5"><Button v-if="editable" icon="trash-2" variant="ghost" :tooltip="__('Remove')" :disabled="saving" @click="doc.items.splice(index, 1)" /></td>
                </tr>
                <tr v-if="!doc.items.length"><td colspan="7" class="p-8 text-center text-ink-gray-5">{{ editable ? __('No products added yet. Choose Add item below to continue.') : __('No products on this Order.') }}</td></tr>
              </tbody>
            </table>
          </div>
          <Button v-if="editable" class="active:scale-[0.98] transition-transform duration-150" :label="__('Add item')" iconLeft="plus" :disabled="saving" @click="addItem" />
          <div class="ml-auto max-w-xs space-y-2 text-right text-sm tabular-nums">
            <p>{{ __('Subtotal before Discounts') }}: {{ money(editable ? totals.gross : doc.subtotal, doc.currency) }}</p>
            <p>{{ __('Total Discount') }}: {{ money(editable ? totals.discount : doc.total_discount, doc.currency) }}</p>
            <p class="font-semibold">{{ __('Total') }}: {{ money(editable ? totals.total : doc.total, doc.currency) }}</p>
            <p v-if="doc.currency && doc.currency !== baseCurrency" class="text-xs text-ink-gray-6">{{ __('Converted ({0})', [baseCurrency]) }}: {{ money(editable ? convertPreview(totals.total, doc.currency, baseCurrency, doc.exchange_rate) : doc.base_total, baseCurrency) }}</p>
            <p v-if="editable" class="text-xs text-ink-gray-5">{{ __('Preview; final amounts are calculated by the server.') }}</p>
          </div>
          <label class="field">{{ __('Notes') }}<textarea v-if="editable" v-model="doc.notes" rows="3" :placeholder="__('Ghi chú nội bộ hoặc lưu ý giao hàng cho đơn hàng này...')" :disabled="saving" /><span v-else class="whitespace-pre-wrap">{{ doc.notes || '—' }}</span></label>
          </template>
          <AuditLogPanel
            v-else
            doctype="DoubleT Order"
            :docname="doc.name"
          />
        </div>
      </template>
    </div>
    <Dialog v-model:open="showConfirmation" :title="pendingConfirmation === 'delete' ? __('Delete Draft Order') : __('Cancel Order')" size="md" :dismissible="!saving" :showCloseButton="!saving">
      <div class="space-y-4">
        <p class="text-sm text-ink-gray-7">{{ pendingConfirmation === 'delete' ? __('Delete this draft Order? This cannot be undone.') : __('Cancel this Order?') }}</p>
        <ErrorMessage v-if="error" :message="error" />
        <div class="flex flex-wrap justify-end gap-2 border-t border-outline-gray-2 pt-3">
          <Button variant="subtle" :label="__('Keep Order')" :disabled="saving" @click="pendingConfirmation = ''" />
          <Button variant="solid" theme="red" :label="pendingConfirmation === 'delete' ? __('Delete Order') : __('Cancel Order')" :loading="saving" @click="confirmOrderAction" />
        </div>
      </div>
    </Dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Button, Dialog, TextInput, call } from 'frappe-ui'
import LayoutHeader from '@/components/LayoutHeader.vue'
import Link from '@/components/Controls/Link.vue'
import AuditLogPanel from '@/components/AuditLogPanel.vue'
import { contactsForCustomer, dealsForCustomer, lineAmounts, message, money } from '@/utils/quotation'
import { convertPreview, getBaseCurrency, getBootExchangeRate, getCurrencyStep, getSupportedCurrencies } from '@/utils/currency'
import {
  customerSegmentBadgeClass,
  journeyStageBadgeClass,
  priceListSourceLabel,
} from '@/utils/marketingAttribution'

const baseCurrency = getBaseCurrency()
const supportedCurrencies = getSupportedCurrencies()
const bootRateForCurrency = (curr) => getBootExchangeRate(curr, baseCurrency)

const route = useRoute(), router = useRouter()
const isNew = computed(() => route.name === 'OrderCreate')
const doc = ref(null), loading = ref(true), saving = ref(false), editing = ref(false), activeTab = ref('details')
const pendingConfirmation = ref('')
const showConfirmation = computed({ get: () => Boolean(pendingConfirmation.value), set: value => { if (!value && !saving.value) pendingConfirmation.value = '' } })
const canWrite = ref(false), canDelete = ref(false), error = ref(''), conflict = ref(false)
const canReadQuotation = ref(false)
const contacts = ref([]), companies = ref([]), deals = ref([]), optionsError = ref('')
const dealLoading = ref(false), dealError = ref(''), dealLabel = ref('')
const campaignLabel = ref('')
const priceListManual = ref(false), priceListSource = ref('')
const priceListSourceHint = computed(() => {
  const key = priceListSourceLabel(priceListSource.value)
  return key ? __(key) : ''
})
const pricingStates = new WeakMap()
let loadVersion = 0, dealVersion = 0, optionsVersion = 0
const editable = computed(() => canWrite.value && !!doc.value && (isNew.value || (editing.value && doc.value.status === 'Draft')))
const customerLocked = computed(() => !!doc.value?.quotation)
const availableContacts = computed(() => contactsForCustomer(contacts.value, doc.value))
const matchingDeals = computed(() => dealsForCustomer(deals.value, doc.value))
const dealContextReady = computed(() => doc.value?.customer_type === 'PERSONAL' ? !!doc.value.contact : doc.value?.customer_type === 'COMPANY' ? !!doc.value.company : false)
const dealFilters = computed(() => {
  if (doc.value?.customer_type === 'PERSONAL') {
    return { deal_type: 'PERSONAL', contact: doc.value.contact || '' }
  }
  const filters = { deal_type: 'COMPANY', company: doc.value?.company || '' }
  if (doc.value?.contact) filters.contact = doc.value.contact
  return filters
})
const contactName = contact => [contact.first_name, contact.last_name].filter(Boolean).join(' ') || contact.name
const companyLabel = computed(() => companies.value.find(c => c.name === doc.value?.company)?.company_name || doc.value?.company)
const contactLabel = computed(() => { const contact = contacts.value.find(c => c.name === doc.value?.contact); return contact ? contactName(contact) : doc.value?.contact })
const totals = computed(() => (doc.value?.items || []).reduce((sum, item) => {
  const amount = lineAmounts(item, doc.value?.currency)
  sum.gross += amount.gross; sum.discount += amount.discount; sum.total += amount.total
  return sum
}, { gross: 0, discount: 0, total: 0 }))
const currencyStep = computed(() => getCurrencyStep(doc.value?.currency || baseCurrency))
const pricingPending = computed(() => (doc.value?.items || []).some(item => itemPricing(item).loading))
const transitions = {
  Draft: [{ status: 'Confirmed', label: 'Confirm Order' }, { status: 'Cancelled', label: 'Cancel Order' }],
  Confirmed: [{ status: 'Completed', label: 'Complete Order' }, { status: 'Cancelled', label: 'Cancel Order' }],
}
const statusActions = computed(() => !isNew.value && canWrite.value && !editing.value ? transitions[doc.value?.status] || [] : [])

async function loadOptions() {
  if (!doc.value) return
  const current = doc.value, version = loadVersion, optionsRequest = ++optionsVersion
  campaignLabel.value = ''
  const results = await Promise.allSettled([
    ['DoubleT Contact', current.contact], ['DoubleT Company', current.company], ['DoubleT Deal', current.deal], ['DoubleT Quotation', current.quotation], ['DoubleT Campaign', current.campaign],
  ].map(([doctype, name]) => name ? call('frappe.client.get', { doctype, name }) : Promise.resolve(null)))
  if (version !== loadVersion || optionsRequest !== optionsVersion || doc.value !== current) return
  ;[contacts, companies, deals].forEach((target, index) => { target.value = results[index].status === 'fulfilled' && results[index].value ? [results[index].value] : [] })
  canReadQuotation.value = Boolean(results[3].status === 'fulfilled' && results[3].value)
  campaignLabel.value = results[4].status === 'fulfilled' && results[4].value ? (results[4].value.campaign_name || '') : ''
  optionsError.value = results.slice(0, 4).some(result => result.status === 'rejected') ? __('Some linked records could not be loaded. Check your access and refresh.') : ''
}
async function loadDocument() {
  activeTab.value = 'details'
  const version = ++loadVersion
  optionsVersion += 1
  dealVersion += 1
  pendingConfirmation.value = ''
  loading.value = true; doc.value = null; error.value = ''; conflict.value = false
  canWrite.value = false; canReadQuotation.value = false; editing.value = false; dealError.value = ''; dealLoading.value = false; dealLabel.value = ''
  contacts.value = []; companies.value = []; deals.value = []; optionsError.value = ''
  try {
    if (isNew.value) {
      const permission = await call('frappe.client.has_permission', { doctype: 'DoubleT Order', docname: '', perm_type: 'create' })
      if (version !== loadVersion) return
      if (!permission?.has_permission) throw new Error(__('You do not have permission to create Orders.'))
      canWrite.value = true
      const today = new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 10)
      priceListManual.value = false
      priceListSource.value = ''
      const queryDeal = Array.isArray(route.query.deal) ? '' : String(route.query.deal || '').trim()
      if (queryDeal) {
        const prefill = await call('doublet_crm.doublet_crm.doctype.doublet_order.doublet_order.get_deal_order_prefill', { deal: queryDeal })
        if (version !== loadVersion) return
        doc.value = {
          doctype: 'DoubleT Order',
          status: 'Draft',
          order_date: today,
          currency: prefill.currency || baseCurrency,
          exchange_rate: prefill.exchange_rate || 1,
          customer_type: prefill.customer_type || '',
          contact: prefill.contact || '',
          company: prefill.company || '',
          deal: prefill.deal || '',
          quotation: '',
          price_list: prefill.price_list || '',
          source: prefill.source || null,
          campaign: prefill.campaign || null,
          utm_source: prefill.utm_source || null,
          utm_medium: prefill.utm_medium || null,
          notes: '',
          items: (prefill.items || []).map(row => ({
            product: row.product,
            product_name: row.product_name,
            sku: row.sku,
            quantity: row.quantity,
            unit_price: row.unit_price,
            discount_type: row.discount_type || 'Percentage',
            discount_percent: row.discount_percent || 0,
            discount_amount: row.discount_amount || 0,
          })),
        }
        dealLabel.value = prefill.deal_title || ''
        priceListSource.value = prefill.price_list_source || ''
        void loadOptions()
      } else {
        doc.value = { doctype: 'DoubleT Order', status: 'Draft', order_date: today, currency: baseCurrency, customer_type: '', contact: '', company: '', deal: '', quotation: '', price_list: '', notes: '', items: [] }
      }
    } else {
      const [data, access] = await Promise.all([
        call('frappe.client.get', { doctype: 'DoubleT Order', name: route.params.orderId }),
        call('frappe.client.get_doc_permissions', { doctype: 'DoubleT Order', docname: route.params.orderId }),
      ])
      if (version !== loadVersion) return
      doc.value = data
      void loadOptions()
      dealLabel.value = deals.value.find(deal => deal.name === data.deal)?.deal_title || ''
      if (data.deal && !dealLabel.value) {
        try {
          const readableDeal = await call('frappe.client.get', { doctype: 'DoubleT Deal', name: data.deal })
          if (version !== loadVersion) return
          dealLabel.value = readableDeal?.deal_title || ''
        } catch { /* A restricted Deal is not exposed from the Order. */ }
      }
      canWrite.value = Boolean(access?.permissions?.write)
      canDelete.value = Boolean(access?.permissions?.delete)
      // Saved rows, including converted Quotation rows, keep their stored prices.
      data.items.forEach(item => itemPricing(item))
    }
  } catch (e) { if (version === loadVersion) { doc.value = null; error.value = message(e) } }
  finally { if (version === loadVersion) loading.value = false }
}
function startEditing() {
  activeTab.value = 'details'
  editing.value = true
}
function clearIneligibleDeal() {
  if (doc.value?.deal && !matchingDeals.value.some(d => d.name === doc.value.deal)) {
    doc.value.deal = ''
    dealLabel.value = ''
  }
}
async function refreshResolvedPriceList() {
  if (!doc.value || !dealContextReady.value || customerLocked.value || priceListManual.value) return
  try {
    const res = await call('doublet_crm.pricing.get_resolved_price_list', {
      customer_type: doc.value.customer_type,
      contact: doc.value.contact || null,
      company: doc.value.company || null,
    })
    if (res && !priceListManual.value) {
      doc.value.price_list = res.price_list || ''
      priceListSource.value = res.resolution_source || ''
    }
  } catch { /* Non-blocking hint; server re-validates on save. */ }
}
function customerTypeChanged() {
  optionsVersion += 1
  doc.value.contact = ''; doc.value.company = ''
  priceListManual.value = false
  clearIneligibleDeal()
  void refreshResolvedPriceList()
  pricingContextChanged()
}
function companyChanged() {
  optionsVersion += 1
  if (!availableContacts.value.some(c => c.name === doc.value.contact)) doc.value.contact = ''
  priceListManual.value = false
  clearIneligibleDeal()
  void refreshResolvedPriceList()
  pricingContextChanged()
}
function contactChanged() {
  optionsVersion += 1
  priceListManual.value = false
  clearIneligibleDeal()
  void refreshResolvedPriceList()
  pricingContextChanged()
}
async function selectDeal() {
  optionsVersion += 1
  const name = doc.value.deal, version = ++dealVersion
  dealError.value = ''; dealLabel.value = ''
  if (!name) return
  dealLoading.value = true
  try {
    const deal = await call('frappe.client.get', { doctype: 'DoubleT Deal', name })
    if (version !== dealVersion || doc.value.deal !== name) return
    if (!dealsForCustomer([deal], doc.value).length) throw new Error(__('Deal does not match this customer.'))
    deals.value = [deal]
    dealLabel.value = deal.deal_title || __('Unnamed Deal')
  } catch (exception) {
    if (version === dealVersion) { doc.value.deal = ''; dealError.value = message(exception) }
  } finally { if (version === dealVersion) dealLoading.value = false }
}
async function remove() {
  if (saving.value || !canDelete.value || doc.value?.status !== 'Draft' || pendingConfirmation.value !== 'delete') return
  saving.value = true
  try {
    await call('frappe.client.delete', { doctype: 'DoubleT Order', name: doc.value.name })
    await router.push({ name: 'Orders' })
  } catch (e) { setError(e) } finally { saving.value = false }
}
function itemPricing(item) {
  if (!pricingStates.has(item)) pricingStates.set(item, reactive({ loading: false, error: '', manual: Boolean(item.name), requestId: 0 }))
  return pricingStates.get(item)
}
function addItem() {
  doc.value.items.push({ product: '', product_name: '', sku: '', quantity: 1, unit_price: '', discount_type: 'Percentage', discount_percent: 0, discount_amount: 0 })
}
function markManualPrice(item) {
  const state = itemPricing(item)
  state.requestId += 1; state.manual = true; state.loading = false; state.error = ''
}
async function selectProduct(item) {
  const state = itemPricing(item)
  const version = ++state.requestId; state.manual = false; state.loading = true; state.error = ''
  item.unit_price = ''
  const name = item.product
  item.product_name = ''; item.sku = ''
  if (!name) { state.loading = false; return }
  try {
    const product = await call('frappe.client.get', { doctype: 'DoubleT Product', name })
    if (version !== state.requestId || item.product !== name) return
    if (!product.is_active || !['Standard', 'Variant'].includes(product.product_kind)) throw new Error(__('Select an active sellable Product.'))
    item.product_name = product.product_name || ''; item.sku = product.sku || ''
    state.loading = false
    await resolveItemPrice(item)
  } catch (exception) { if (version === state.requestId) { state.loading = false; state.error = message(exception) } }
}
async function resolveItemPrice(item) {
  const state = itemPricing(item)
  if (!item.product || item.name || state.manual) return
  const requestId = ++state.requestId
  const product = item.product
  state.loading = true; state.error = ''; item.unit_price = ''
  try {
    const result = await call('doublet_crm.pricing.get_product_price', { product, customer_type: doc.value.customer_type, contact: doc.value.contact || null, company: doc.value.company || null, price_list: doc.value.price_list || null, target_currency: doc.value.currency || baseCurrency, as_of_date: doc.value.order_date || null })
    if (requestId !== state.requestId || product !== item.product || state.manual) return
    if (result?.price === undefined || result?.price === null || result?.price === '') throw new Error(__('The pricing service did not return a price.'))
    item.unit_price = result.price
  } catch (e) { if (requestId === state.requestId) state.error = message(e) }
  finally { if (requestId === state.requestId) state.loading = false }
}
function pricingContextChanged() {
  for (const item of doc.value.items) if (!item.name && !itemPricing(item).manual) void resolveItemPrice(item)
}
function discountTypeChanged(item) {
  if (item.discount_type === 'Amount') item.discount_percent = 0
  else item.discount_amount = 0
}
function validate() {
  const data = doc.value
  if (dealError.value) return dealError.value
  if (!['PERSONAL', 'COMPANY'].includes(data.customer_type) || (data.customer_type === 'PERSONAL' && (!data.contact || data.company)) || (data.customer_type === 'COMPANY' && !data.company)) return __('Select a valid customer.')
  if (!data.order_date) return __('Order Date is required.')
  if (!data.items.length) return __('Add at least one item.')
  const decimal = value => /^\d+(\.\d+)?$/.test(String(value ?? '')) && Number.isFinite(Number(value))
  if (data.items.some(item => {
    if (!item.product || !decimal(item.quantity) || Number(item.quantity) <= 0 || !decimal(item.unit_price)) return true
    if (item.discount_type === 'Amount') return !decimal(item.discount_amount ?? 0) || Number(item.discount_amount) > lineAmounts({ ...item, discount_amount: 0 }).gross
    return !decimal(item.discount_percent ?? 0) || Number(item.discount_percent) > 100
  })) return __('Check product, quantity, price and discount for each item.')
  return ''
}
function setError(e) {
  if (e?.exc_type === 'TimestampMismatchError' || /modified after/i.test(message(e))) {
    conflict.value = true
    error.value = __('This Order was changed by another user. Reload the latest version before saving.')
  } else error.value = message(e)
}
async function save() {
  if (saving.value || dealLoading.value || pricingPending.value || !editable.value) return
  error.value = validate()
  if (error.value) return
  saving.value = true
  try {
    const saved = await call(isNew.value ? 'frappe.client.insert' : 'frappe.client.save', { doc: doc.value })
    if (isNew.value) await router.replace({ name: 'OrderDetail', params: { orderId: saved.name } })
    else await loadDocument()
  } catch (e) { setError(e) } finally { saving.value = false }
}
async function changeStatus(status) {
  if (saving.value || !statusActions.value.some(action => action.status === status)) return
  if (status === 'Cancelled' && pendingConfirmation.value !== 'cancel') return
  saving.value = true; error.value = ''
  try {
    await call('frappe.client.save', { doc: { ...doc.value, status } })
    pendingConfirmation.value = ''
    await loadDocument()
  } catch (e) { setError(e) } finally { saving.value = false }
}
async function confirmOrderAction() {
  if (pendingConfirmation.value === 'delete') await remove()
  else if (pendingConfirmation.value === 'cancel') await changeStatus('Cancelled')
}
watch(() => [route.name, route.params.orderId], loadDocument, { immediate: true })
</script>

<style scoped>
.field { display: flex; flex-direction: column; gap: 0.35rem; font-size: 0.875rem; color: var(--dt-ink, #1e293b); }
.setup-step {
  min-width: 0;
  border: 1px solid #c5cfe8;
  border-radius: 0.75rem;
  padding: 1rem;
  background: var(--dt-surface-white, #ffffff);
}
.setup-step-title { display: flex; align-items: center; gap: 0.45rem; margin-bottom: 0.25rem; font-size: 0.875rem; font-weight: 600; color: var(--dt-ink, #1e293b); }
.setup-step-title > span:first-child { display: inline-grid; width: 1.35rem; height: 1.35rem; place-items: center; border-radius: 9999px; background: #eef2ff; color: #0b1a5c; font-size: 0.75rem; font-weight: 700; }
.setup-placeholder {
  display: grid;
  min-height: 4.5rem;
  place-items: center;
  border: 1px dashed #94a3b8;
  border-radius: 0.5rem;
  background: #f1f5f9;
  padding: 0.75rem;
  text-align: center;
  font-size: 0.75rem;
  font-weight: 500;
  color: #475569;
}
.setup-guidance { font-size: 0.75rem; line-height: 1.25rem; color: #475569; }
select {
  width: 100%;
  height: 2.25rem;
  min-width: 0;
  border: 1px solid #c5cfe8;
  border-radius: 0.5rem;
  padding: 0 2rem 0 0.75rem;
  font-size: 0.875rem;
  line-height: 1.375rem;
  background-color: var(--dt-surface-white, #ffffff);
  color: var(--dt-ink, #0f172a);
}
textarea {
  width: 100%;
  min-width: 0;
  border: 1px solid #c5cfe8;
  border-radius: 0.5rem;
  padding: 0.5rem 0.75rem;
  font-size: 0.875rem;
  line-height: 1.375rem;
  background-color: var(--dt-surface-white, #ffffff);
  color: var(--dt-ink, #0f172a);
}
:global([data-theme="dark"]) .setup-step,
:global(.dark) .setup-step {
  border-color: rgba(148, 163, 184, 0.35);
  background: #0f172a;
}
:global([data-theme="dark"]) .setup-step-title,
:global(.dark) .setup-step-title {
  color: #f1f5f9;
}
:global([data-theme="dark"]) .setup-step-title > span:first-child,
:global(.dark) .setup-step-title > span:first-child {
  background: rgba(47, 91, 255, 0.25);
  color: #dbeafe;
}
:global([data-theme="dark"]) .setup-placeholder,
:global(.dark) .setup-placeholder {
  border-color: rgba(148, 163, 184, 0.45);
  background: rgba(30, 41, 59, 0.75);
  color: #cbd5e1;
}
:global([data-theme="dark"]) .setup-guidance,
:global(.dark) .setup-guidance {
  color: #94a3b8;
}
:global([data-theme="dark"]) select,
:global(.dark) select,
:global([data-theme="dark"]) textarea,
:global(.dark) textarea {
  border-color: rgba(148, 163, 184, 0.38);
  background-color: #0f172a;
  color: #f1f5f9;
}
fieldset:disabled { opacity: 0.8; }
</style>
