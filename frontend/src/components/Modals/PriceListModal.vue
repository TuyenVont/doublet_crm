<template>
  <Dialog v-model:open="show" :size="'4xl'">
    <template #body>
      <div class="max-h-[calc(100vh-6rem)] overflow-y-auto bg-surface-elevation-1 px-4 pb-6 pt-5 sm:px-6">
        <div class="mb-5 flex items-center justify-between">
          <h3 class="text-xl font-semibold text-ink-gray-9">
            {{ isEditMode ? __('Edit Price List') : __('New Price List') }}
          </h3>
          <Button variant="ghost" class="w-7" icon="lucide-x" @click="show = false" />
        </div>

        <div class="grid gap-4 sm:grid-cols-2">
          <label class="block space-y-1">
            <span class="block text-sm font-medium text-ink-gray-7">{{ __('Price List Name') }} *</span>
            <TextInput v-model="form.price_list_name" :disabled="isEditMode" :placeholder="__('For example, Retail')" />
            <span v-if="isEditMode" class="block text-xs text-ink-gray-5">{{ __('Price List Name cannot be changed after creation.') }}</span>
            <span v-if="fieldErrors.price_list_name" class="block text-xs text-red-600">{{ fieldErrors.price_list_name }}</span>
          </label>
          <label class="block space-y-1">
            <span class="block text-sm font-medium text-ink-gray-7">{{ __('Currency') }} *</span>
            <select v-model="form.currency" class="dt-filter-select block h-9 w-full rounded-lg border border-outline-gray-2 bg-surface-white text-sm leading-normal">
              <option v-for="code in supportedCurrencies" :key="code" :value="code">{{ code }}</option>
            </select>
          </label>
          <label class="flex items-center gap-2 text-sm text-ink-gray-7">
            <input v-model="form.is_active" type="checkbox" class="rounded border-outline-gray-3" />
            {{ __('Active') }}
          </label>
          <label class="flex items-center gap-2 text-sm text-ink-gray-7">
            <input v-model="form.is_default" type="checkbox" class="rounded border-outline-gray-3" />
            {{ __('Default Price List') }}
          </label>
        </div>

        <div class="mt-6 overflow-hidden rounded-xl border border-outline-gray-2 bg-surface-white">
          <div class="border-b border-outline-gray-2 bg-surface-gray-1 px-4 py-3">
            <h4 class="font-medium text-ink-gray-8">{{ __('Product Prices') }}</h4>
            <p class="mt-0.5 text-xs text-ink-gray-5">{{ __('Add Standard Products or Variants. Templates are not available.') }}</p>
          </div>

          <div v-if="form.items.length" class="text-sm">
            <div class="hidden grid-cols-[minmax(0,1fr)_13rem_3rem] bg-surface-gray-1/70 text-left text-xs font-semibold text-ink-gray-6 sm:grid">
              <div class="px-4 py-2.5">{{ __('Product / Variant') }}</div>
              <div class="px-4 py-2.5 text-right">{{ __('Price') }} ({{ form.currency }})</div>
              <div class="px-3 py-2.5"><span class="sr-only">{{ __('Remove') }}</span></div>
            </div>
            <div
              v-for="(item, index) in form.items"
              :key="item.key"
              class="grid gap-3 border-t border-outline-gray-2 p-4 sm:grid-cols-[minmax(0,1fr)_13rem_3rem] sm:items-start sm:gap-0 sm:p-0"
            >
              <div class="min-w-0 space-y-1 sm:px-4 sm:py-2.5">
                <span class="block text-xs font-medium text-ink-gray-6 sm:hidden">{{ __('Product / Variant') }}</span>
                <Autocomplete
                  :model-value="productOptionFor(item.product)"
                  :options="productOptions"
                  size="sm"
                  :placeholder="__('Search by name or SKU...')"
                  :max-options="100"
                  @update:model-value="val => onSelectProduct(item, val)"
                >
                  <template #item-label="{ option }">
                    <div class="flex min-w-0 flex-col gap-0.5">
                      <div class="truncate text-sm font-medium text-ink-gray-9" :title="option.label">
                        {{ option.label }}
                      </div>
                      <div class="min-w-0 truncate text-xs text-ink-gray-5" :title="option.description">
                        {{ option.description }}
                      </div>
                    </div>
                  </template>
                </Autocomplete>
                <p v-if="item.product && productsByName[item.product]" class="truncate text-xs text-ink-gray-5">
                  <span v-if="productsByName[item.product].sku">SKU: {{ productsByName[item.product].sku }} · </span>
                  <span>{{ __('Base price: {0}', [formatBasePrice(productsByName[item.product])]) }}</span>
                </p>
                <span v-if="itemErrors[index]?.product" class="block text-xs text-red-600">{{ itemErrors[index].product }}</span>
              </div>
              <label class="block space-y-1 sm:px-4 sm:py-2.5">
                <span class="block text-xs font-medium text-ink-gray-6 sm:hidden">{{ __('Price') }} ({{ form.currency }})</span>
                <input
                  :value="displayedPrice(item)"
                  type="text"
                  inputmode="decimal"
                  :placeholder="pricePlaceholder"
                  class="form-input dt-currency-input h-9 w-full rounded-lg border border-outline-gray-2 bg-surface-white px-3 text-right text-sm tabular-nums text-ink-gray-9 focus:border-[var(--dt-royal)] focus:outline-none focus:ring-1 focus:ring-[var(--dt-royal)]"
                  @focus="editingKey = item.key"
                  @blur="onPriceBlur(item, $event)"
                  @input="onPriceInput(item, $event)"
                />
                <span v-if="itemErrors[index]?.price" class="block text-xs text-red-600">{{ itemErrors[index].price }}</span>
              </label>
              <div class="text-right sm:px-2 sm:py-2.5">
                <Button variant="subtle" icon="trash-2" :aria-label="__('Remove product price')" @click="removeItem(index)" />
              </div>
            </div>
          </div>
          <div v-else class="px-4 py-8 text-center text-sm text-ink-gray-5">
            {{ __('No Product prices yet. Product default prices will be used until you add one.') }}
          </div>

          <div class="flex flex-wrap items-center justify-between gap-2 border-t border-outline-gray-2 bg-surface-gray-1 px-4 py-2.5">
            <span class="text-xs text-ink-gray-5 tabular-nums">{{ __('Showing {0} products', [form.items.length]) }}</span>
            <Button variant="subtle" size="sm" :label="__('Add Product')" iconLeft="plus" @click="addItem" />
          </div>
        </div>

        <ErrorMessage v-if="error" class="mt-4" :message="error" />
        <div class="sticky bottom-0 -mx-4 mt-5 flex justify-end gap-2 border-t border-outline-gray-2 bg-surface-elevation-1 px-4 pb-1 pt-4 sm:-mx-6 sm:px-6">
          <Button variant="subtle" :label="__('Cancel')" @click="show = false" />
          <Button variant="solid" :label="isEditMode ? __('Save') : __('Create')" :loading="submitting" @click="save" />
        </div>
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { Button, Dialog, ErrorMessage, TextInput, call } from 'frappe-ui'

import Autocomplete from '@/components/frappe-ui/Autocomplete.vue'
import {
  convertPreview,
  formatMoney,
  getBaseCurrency,
  getCurrencyPrecision,
  roundMoney,
  getSupportedCurrencies,
} from '@/utils/currency'

const props = defineProps({ priceList: { type: Object, default: null } })
const emit = defineEmits(['saved'])
const show = defineModel({ type: Boolean })
const submitting = ref(false)
const error = ref('')
const fieldErrors = reactive({})
const itemErrors = reactive({})
const supportedCurrencies = getSupportedCurrencies()
const form = reactive({ price_list_name: '', currency: getBaseCurrency(), is_active: true, is_default: false, items: [] })
const editingKey = ref(null)
const productsList = ref([])

const pricePrecision = computed(() => getCurrencyPrecision(form.currency))
const pricePlaceholder = computed(() => (pricePrecision.value === 0 ? '0' : '0.00'))

const isEditMode = computed(() => Boolean(props.priceList?.name))

const productsByName = computed(() => {
  const map = {}
  for (const p of productsList.value) map[p.name] = p
  return map
})

const productOptions = computed(() =>
  productsList.value.map((p) => {
    const label = p.product_name || p.sku || p.name
    const baseText = formatBasePrice(p)
    const descParts = [p.sku, baseText].filter(Boolean)
    return {
      value: p.name,
      label,
      sku: p.sku || '',
      description: descParts.join(' · '),
    }
  }),
)

function productOptionFor(productName) {
  if (!productName) return null
  const found = productOptions.value.find((o) => o.value === productName)
  if (found) return found
  return { value: productName, label: productName, description: '' }
}

function formatBasePrice(product) {
  const cur = product?.currency || getBaseCurrency()
  return formatMoney(product?.price ?? 0, cur)
}

function formatEditableNumber(value) {
  if (value === '' || value === null || value === undefined) return ''
  const num = Number(value)
  if (Number.isNaN(num)) return String(value)
  const locale = String(form.currency).toUpperCase() === 'VND' ? 'vi-VN' : 'en-US'
  return new Intl.NumberFormat(locale, {
    minimumFractionDigits: pricePrecision.value,
    maximumFractionDigits: pricePrecision.value,
  }).format(pricePrecision.value === 0 ? Math.round(num) : num)
}

function displayedPrice(item) {
  if (editingKey.value === item.key) {
    return item.price === '' || item.price === null || item.price === undefined ? '' : String(item.price)
  }
  return formatEditableNumber(item.price)
}

function parseRawNumber(str) {
  const cleaned = String(str ?? '')
    .replace(/[^\d.,-]/g, '')
    .replace(/,/g, '')
  if (cleaned === '' || cleaned === '-') return ''
  const num = Number(cleaned)
  return Number.isNaN(num) ? '' : num
}

function onPriceInput(item, event) {
  const raw = event.target.value
  // Allow user to type decimals freely while focused
  item.price = raw.replace(/[^\d.,]/g, '')
}

function onPriceBlur(item, event) {
  editingKey.value = null
  const raw = String(event.target.value ?? '').trim()
  if (!raw) {
    item.price = ''
    return
  }
  // If VND and user typed dots as thousand separators, strip dots
  let normalized = raw
  if (pricePrecision.value === 0) {
    normalized = raw.replace(/[.,\s]/g, '')
  } else {
    normalized = raw.replace(/,/g, '')
  }
  const num = Number(normalized)
  item.price = Number.isNaN(num) ? parseRawNumber(raw) : roundMoney(num, form.currency)
}

async function loadProducts() {
  try {
    const rows = await call('frappe.client.get_list', {
      doctype: 'DoubleT Product',
      fields: ['name', 'product_name', 'sku', 'price', 'currency', 'product_kind'],
      filters: [['product_kind', 'in', ['Standard', 'Variant']]],
      order_by: 'product_name asc',
      limit_page_length: 500,
    })
    productsList.value = Array.isArray(rows) ? rows : []
  } catch {
    productsList.value = []
  }
}

function defaultPriceFor(product) {
  if (!product || product.price === null || product.price === undefined || product.price === '') return 0
  const baseCur = product.currency || getBaseCurrency()
  const targetCur = form.currency || getBaseCurrency()
  if (String(baseCur).toUpperCase() === String(targetCur).toUpperCase()) {
    return roundMoney(product.price, targetCur)
  }
  const converted = convertPreview(product.price, baseCur, targetCur)
  return converted !== null ? converted : 0
}

function onSelectProduct(item, option) {
  const productName = option?.value || ''
  item.product = productName
  if (!productName) return
  const product = productsByName.value[productName]
  if (product) {
    item.price = defaultPriceFor(product)
  }
}

watch(show, (isOpen) => {
  if (isOpen) {
    loadProducts()
    populateForm()
  }
})
watch(() => props.priceList, () => {
  if (show.value) populateForm()
})

function isChecked(value) {
  return value === 1 || value === '1' || value === true
}

function makeItem(item = {}) {
  return {
    key: item.name || `${Date.now()}-${Math.random()}`,
    name: item.name,
    product: item.product || '',
    price: item.price ?? '',
  }
}

function populateForm() {
  error.value = ''
  clearErrors()
  editingKey.value = null
  Object.assign(form, {
    price_list_name: props.priceList?.price_list_name || '',
    currency: props.priceList?.currency || getBaseCurrency(),
    is_active: props.priceList ? isChecked(props.priceList.is_active) : true,
    is_default: props.priceList ? isChecked(props.priceList.is_default) : false,
    items: (props.priceList?.items || []).map(makeItem),
  })
}

function addItem() {
  form.items.push(makeItem())
}

function removeItem(index) {
  form.items.splice(index, 1)
  delete itemErrors[index]
}

function clearErrors() {
  Object.keys(fieldErrors).forEach((key) => delete fieldErrors[key])
  Object.keys(itemErrors).forEach((key) => delete itemErrors[key])
}

function validate() {
  clearErrors()
  if (!form.price_list_name.trim()) fieldErrors.price_list_name = __('Price List Name is required.')
  const products = new Set()
  form.items.forEach((item, index) => {
    const errors = {}
    if (!item.product) errors.product = __('Select a Product or Variant.')
    else if (products.has(item.product)) errors.product = __('A Product can only appear once.')
    products.add(item.product)
    const numeric = typeof item.price === 'string' && pricePrecision.value === 0
      ? Number(item.price.replace(/[.,\s]/g, ''))
      : Number(item.price)
    if (item.price === '' || Number.isNaN(numeric) || numeric < 0) {
      errors.price = __('Price must be a nonnegative number.')
    }
    if (Object.keys(errors).length) itemErrors[index] = errors
  })
  return Object.keys(fieldErrors).length || Object.keys(itemErrors).length
}

async function save() {
  if (submitting.value || validate()) return
  error.value = ''
  submitting.value = true
  const fields = {
    price_list_name: form.price_list_name.trim(),
    currency: form.currency || getBaseCurrency(),
    is_active: form.is_active ? 1 : 0,
    is_default: form.is_default ? 1 : 0,
    items: form.items.map((item) => {
      const numeric = typeof item.price === 'string' && pricePrecision.value === 0
        ? Number(item.price.replace(/[.,\s]/g, ''))
        : Number(item.price)
      return {
        ...(item.name ? { name: item.name } : {}),
        product: item.product,
        price: numeric,
      }
    }),
  }
  const doc = isEditMode.value
    ? { ...props.priceList, ...fields, price_list_name: props.priceList.price_list_name }
    : { doctype: 'DoubleT Price List', ...fields }
  try {
    const saved = await call(isEditMode.value ? 'frappe.client.save' : 'frappe.client.insert', { doc })
    emit('saved', saved)
    show.value = false
  } catch (exception) {
    error.value = exception?.messages?.[0] || exception?.message || __('Unable to save Price List.')
  } finally {
    submitting.value = false
  }
}
</script>
