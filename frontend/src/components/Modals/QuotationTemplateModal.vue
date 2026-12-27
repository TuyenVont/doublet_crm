<template>
  <Dialog
    v-model:open="open"
    :title="isEdit ? __('Edit Quotation Template') : __('Create Quotation Template')"
    size="4xl"
    :dismissible="!saving"
    :showCloseButton="!saving"
  >
    <form class="flex max-h-[82vh] min-h-0 flex-col" @submit.prevent="save">
      <div class="min-h-0 flex-1 space-y-4 overflow-y-auto px-1 pb-4">
        <ErrorMessage v-if="error" :message="error" />

        <div class="grid gap-4 sm:grid-cols-2">
          <label class="field">
            <span class="font-medium text-ink-gray-8">{{ __('Template Name') }} *</span>
            <TextInput
              v-model="form.template_name"
              required
              :placeholder="__('VD: Báo giá gói phòng họp tiêu chuẩn')"
              :disabled="saving || isEdit"
            />
          </label>
          <label class="field">
            <span class="font-medium text-ink-gray-8">{{ __('Product / Service Group') }}</span>
            <select v-model="form.product_category" :disabled="saving" class="dt-filter-select w-full">
              <option value="">{{ __('All / Unspecified') }}</option>
              <option v-for="cat in categories" :key="cat.name" :value="cat.name">
                {{ cat.category_name || cat.name }}
              </option>
            </select>
          </label>
          <label class="field sm:col-span-2">
            <span class="font-medium text-ink-gray-8">{{ __('Description') }}</span>
            <textarea
              v-model="form.description"
              rows="2"
              :placeholder="__('Mô tả ngắn gọn mục đích hoặc đối tượng khách hàng phù hợp cho mẫu báo giá này...')"
              :disabled="saving"
              class="form-textarea rounded-lg border border-outline-gray-2 bg-surface-white px-3 py-2 text-sm text-ink-gray-9"
            />
          </label>
          <div class="field sm:col-span-2">
            <label class="block space-y-1">
              <span class="block font-medium text-ink-gray-8">{{ __('Terms & Conditions') }}</span>
              <textarea
                v-model="form.terms"
                rows="3"
                :placeholder="__('Gõ ý ngắn (VD: 14 ngày, 50/50, giao hàng, bảo hành) hoặc chọn nút chèn nhanh bên dưới...')"
                :disabled="saving"
                class="form-textarea rounded-lg border border-outline-gray-2 bg-surface-white px-3 py-2 text-sm text-ink-gray-9"
              />
            </label>
            <SmartTermsAssistant v-model="form.terms" />
          </div>
          <label class="flex items-center gap-2 text-sm text-ink-gray-8 sm:col-span-2">
            <input v-model="form.is_active" type="checkbox" class="h-4 w-4 rounded border-outline-gray-3" :disabled="saving" />
            <span>{{ __('Active (available for Quotation Drafts)') }}</span>
          </label>
        </div>

        <div class="overflow-hidden rounded-xl border border-outline-gray-2 bg-surface-white">
          <div class="border-b border-outline-gray-2 bg-surface-gray-1 px-4 py-3">
            <p class="text-sm font-semibold text-ink-gray-9">{{ __('Template Products & Default Quantities') }}</p>
            <p class="mt-0.5 text-xs text-ink-gray-5">
              {{ __('Unit prices are not stored on templates; Quotation Drafts resolve current customer prices automatically.') }}
            </p>
          </div>
          <div class="overflow-x-auto">
            <table class="w-full min-w-[560px] text-left text-sm">
              <thead class="bg-surface-gray-1/60 text-xs font-semibold text-ink-gray-6">
                <tr>
                  <th class="p-3">{{ __('Product') }}</th>
                  <th class="w-36 p-3">{{ __('Default Quantity') }}</th>
                  <th class="w-14 p-3" />
                </tr>
              </thead>
              <tbody>
                <tr v-for="(row, index) in form.items" :key="index" class="border-t border-outline-gray-2">
                  <td class="p-3">
                    <Autocomplete
                      :model-value="productOptionFor(row)"
                      :options="productOptionsForRow(row)"
                      size="sm"
                      :placeholder="__('Select sellable product')"
                      :disabled="saving"
                      :max-options="100"
                      @update:model-value="val => selectProduct(row, val)"
                    >
                      <template #item-label="{ option }">
                        <div class="flex min-w-0 flex-col gap-0.5">
                          <div class="truncate text-sm font-medium text-ink-gray-9" :title="option.label">
                            {{ option.label }}
                          </div>
                          <div v-if="option.description" class="min-w-0 truncate text-xs text-ink-gray-5" :title="option.description">
                            {{ option.description }}
                          </div>
                        </div>
                      </template>
                    </Autocomplete>
                  </td>
                  <td class="p-3">
                    <TextInput v-model="row.default_quantity" type="number" min="0.01" step="any" :disabled="saving" />
                  </td>
                  <td class="p-3 text-right">
                    <Button type="button" icon="trash-2" variant="ghost" :disabled="saving" @click="form.items.splice(index, 1)" />
                  </td>
                </tr>
                <tr v-if="!form.items.length">
                  <td colspan="3" class="p-5 text-center text-ink-gray-5">{{ __('Add at least one product.') }}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <div class="flex flex-wrap items-center justify-between gap-2 border-t border-outline-gray-2 bg-surface-gray-1 px-4 py-2.5">
            <span class="text-xs text-ink-gray-5 tabular-nums">{{ __('Showing {0} products', [form.items.length]) }}</span>
            <Button type="button" variant="subtle" size="sm" :label="__('Add Product')" iconLeft="plus" :disabled="saving" @click="addRow" />
          </div>
        </div>
      </div>

      <div class="flex shrink-0 justify-end gap-2 border-t border-outline-gray-2 bg-surface-white pt-3">
        <Button type="button" :label="__('Cancel')" :disabled="saving" @click="open = false" />
        <Button type="submit" variant="solid" :label="isEdit ? __('Save') : __('Create')" :loading="saving" />
      </div>
    </form>
  </Dialog>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { Button, Dialog, ErrorMessage, TextInput, call } from 'frappe-ui'
import Autocomplete from '@/components/frappe-ui/Autocomplete.vue'
import SmartTermsAssistant from '@/components/Controls/SmartTermsAssistant.vue'
import { useSellableProducts } from '@/composables/useSellableProducts'
import { message, productOptionsForItem } from '@/utils/quotation'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  template: { type: Object, default: null },
})
const emit = defineEmits(['update:modelValue', 'saved'])

const open = computed({
  get: () => props.modelValue,
  set: (value) => emit('update:modelValue', value),
})
const isEdit = computed(() => Boolean(props.template?.name))
const saving = ref(false)
const error = ref('')
const categories = ref([])
const form = reactive({
  name: '',
  template_name: '',
  product_category: '',
  description: '',
  terms: '',
  is_active: true,
  items: [],
})

const { products, loadProducts } = useSellableProducts()

function formatProductMeta(p) {
  const attrs = Array.isArray(p?.variant_attributes)
    ? p.variant_attributes
        .map((a) => (a?.attribute_value ? `${a.attribute_value}` : ''))
        .filter(Boolean)
        .join(' / ')
    : ''
  return [p?.sku, attrs].filter(Boolean).join(' · ')
}

function toOption(p) {
  return {
    value: p.name,
    label: p.product_name || p.sku || p.name,
    description: formatProductMeta(p),
  }
}

function productOptionsForRow(row) {
  return productOptionsForItem(products.value, row).map(toOption)
}

function productOptionFor(row) {
  if (!row?.product) return null
  const found = products.value.find((p) => p.name === row.product)
  if (found) return toOption(found)
  return {
    value: row.product,
    label: row.product_name || row.sku || row.product,
    description: row.sku || '',
  }
}

function addRow() {
  form.items.push({ product: '', product_name: '', sku: '', default_quantity: 1 })
}

function selectProduct(row, option) {
  const value = option?.value || ''
  row.product = value
  const product = products.value.find((p) => p.name === value)
  row.product_name = product?.product_name || option?.label || ''
  row.sku = product?.sku || ''
}

function resetForm() {
  error.value = ''
  const t = props.template
  form.name = t?.name || ''
  form.template_name = t?.template_name || ''
  form.product_category = t?.product_category || ''
  form.description = t?.description || ''
  form.terms = t?.terms || ''
  form.is_active = t ? Boolean(Number(t.is_active)) : true
  form.items = (t?.items || []).map((row) => ({
    name: row.name,
    product: row.product || '',
    product_name: row.product_name || '',
    sku: row.sku || '',
    default_quantity: row.default_quantity || 1,
  }))
  if (!form.items.length) addRow()
}

async function loadCategories() {
  try {
    categories.value = await call('frappe.client.get_list', {
      doctype: 'DoubleT Product Category',
      fields: ['name', 'category_name'],
      order_by: 'category_name asc',
      limit_page_length: 200,
    })
  } catch {
    categories.value = []
  }
}

watch(open, (visible) => {
  if (!visible) return
  resetForm()
  loadCategories()
  loadProducts()
})

async function save() {
  if (saving.value) return
  error.value = ''
  const name = form.template_name.trim()
  if (!name) {
    error.value = __('Template Name is required.')
    return
  }
  if (!form.items.length || form.items.some((row) => !row.product || !(Number(row.default_quantity) > 0))) {
    error.value = __('Select a valid product and positive default quantity for every row.')
    return
  }

  saving.value = true
  try {
    const payload = {
      doctype: 'DoubleT Quotation Template',
      template_name: name,
      product_category: form.product_category || null,
      description: form.description || '',
      terms: form.terms || '',
      is_active: form.is_active ? 1 : 0,
      items: form.items.map((row) => ({
        ...(row.name ? { name: row.name } : {}),
        product: row.product,
        default_quantity: Number(row.default_quantity),
      })),
    }
    if (isEdit.value) {
      await call('frappe.client.save', { doc: { ...props.template, ...payload } })
    } else {
      await call('frappe.client.insert', { doc: payload })
    }
    emit('saved')
    open.value = false
  } catch (e) {
    error.value = message(e)
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.field { display: flex; flex-direction: column; gap: 0.35rem; font-size: 0.875rem; }
textarea { width: 100%; min-width: 0; }
</style>
