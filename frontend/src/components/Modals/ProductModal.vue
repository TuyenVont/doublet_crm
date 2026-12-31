<template>
  <Dialog v-model:open="show" :size="'4xl'">
    <template #body>
      <div class="max-h-[82vh] overflow-y-auto bg-surface-elevation-1 px-5 pb-6 pt-5 sm:px-7">
        <div class="mb-5 flex items-center justify-between">
          <h3 class="text-xl font-semibold text-ink-gray-9">
            {{ isEditMode ? __('Edit Product') : __('New Product') }}
          </h3>
          <Button variant="ghost" class="w-7" icon="lucide-x" @click="show = false" />
        </div>

        <div class="grid gap-4 sm:grid-cols-2">
          <div class="sm:col-span-2">
            <span class="mb-2 block text-sm text-ink-gray-7">{{ __('Product Image') }}</span>
            <div class="flex flex-col gap-3 rounded-xl border border-outline-gray-2 p-3 sm:flex-row sm:items-center">
              <ProductThumbnail
                class="h-28 w-full sm:w-36"
                :src="displayImage.url"
                :alt="form.product_name || __('Product image preview')"
              />
              <div class="min-w-0 flex-1 space-y-2">
                <p class="text-sm text-ink-gray-6">
                  {{ imageSourceDescription }}
                </p>
                <div class="flex flex-wrap gap-2">
                  <Button
                    variant="subtle"
                    :label="form.image ? __('Replace Image') : __('Add Image')"
                    :disabled="!props.canEditImage"
                    @click="showImageUploader = true"
                  />
                  <Button
                    v-if="form.image"
                    variant="subtle"
                    :label="__('Remove Image')"
                    :disabled="!props.canEditImage"
                    @click="form.image = ''"
                  />
                </div>
                <p v-if="!props.canEditImage" class="text-xs text-ink-gray-5">{{ __('You need write permission to change this image.') }}</p>
              </div>
            </div>
          </div>
          <label class="block space-y-1 sm:col-span-2">
            <span class="block text-sm font-medium text-ink-gray-7">{{ __('Product Name') }} *</span>
            <TextInput v-model="form.product_name" :placeholder="__('Product Name')" />
            <span v-if="fieldErrors.product_name" class="block text-xs text-red-600">{{ fieldErrors.product_name }}</span>
          </label>
          <label class="block space-y-1">
            <span class="block text-sm font-medium text-ink-gray-7">{{ __('SKU') }} *</span>
            <TextInput v-model="form.sku" :placeholder="__('SKU')" :disabled="isEditMode" />
            <span class="block text-xs text-ink-gray-5">
              {{ isEditMode ? __('SKU cannot be changed after creation.') : __('A SKU is suggested automatically. You may replace it or leave it blank to generate one when saving.') }}
            </span>
          </label>
          <label class="block space-y-1">
            <span class="block text-sm font-medium text-ink-gray-7">{{ __('Product Kind') }} *</span>
            <select v-model="form.product_kind" :disabled="isExistingVariant" class="dt-filter-select block h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white text-sm leading-normal" @change="handleKindChange">
              <option value="Standard">{{ __('Standard') }}</option>
              <option value="Template">{{ __('Template') }}</option>
              <option value="Variant">{{ __('Variant') }}</option>
            </select>
            <span v-if="form.product_kind === 'Template'" class="block text-xs text-amber-700">{{ __('Templates organize variants and cannot be sold directly.') }}</span>
          </label>
          <div class="space-y-3 rounded-xl border border-outline-gray-2 bg-surface-white p-4 sm:col-span-2">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h4 class="text-sm font-semibold text-ink-gray-9">{{ __('Categories') }}</h4>
                <p class="mt-0.5 text-xs text-ink-gray-5">{{ __('The primary category is always included. Choose any additional categories below.') }}</p>
              </div>
              <Button v-if="canCreateCategory && !creatingCategory" size="sm" variant="subtle" icon-left="plus" :label="__('Create Category')" @click="creatingCategory = true" />
            </div>

            <div v-if="creatingCategory" class="space-y-2 rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-3">
              <label class="block space-y-1 text-sm text-ink-gray-7">
                <span>{{ __('Category Name') }} *</span>
                <TextInput v-model="newCategoryName" :disabled="savingCategory" />
              </label>
              <p v-if="categoryError" role="alert" class="text-xs text-red-700">{{ categoryError }}</p>
              <div class="flex flex-wrap justify-end gap-2">
                <Button size="sm" variant="subtle" :label="__('Cancel')" :disabled="savingCategory" @click="creatingCategory = false" />
                <Button size="sm" variant="solid" :label="__('Create Category')" :loading="savingCategory" @click="createCategory" />
              </div>
            </div>

            <div class="grid gap-3 sm:grid-cols-2">
              <label class="space-y-1">
                <span class="block text-sm font-medium text-ink-gray-7">{{ __('Primary Category') }} ({{ __('optional') }})</span>
                <Link paged size="control" :value="form.category" doctype="DoubleT Product Category" :placeholder="__('No category')" @change="value => { form.category = value || ''; ensurePrimaryCategory() }" />
                <span v-if="fieldErrors.category" class="block text-xs text-red-600">{{ fieldErrors.category }}</span>
              </label>
              <div class="space-y-1">
                <span class="block text-sm font-medium text-ink-gray-7">{{ __('Additional Categories') }}</span>
                <Link paged size="control" doctype="DoubleT Product Category" :placeholder="__('Add another Category')" @change="addCategory" />
              </div>
            </div>

            <div v-if="selectedCategories.length" class="flex flex-wrap gap-1.5 pt-1">
              <span v-for="category in selectedCategories" :key="category.name" class="inline-flex items-center gap-1 rounded-full bg-surface-gray-2 px-2.5 py-1 text-xs font-medium text-ink-gray-8">
                {{ category.label }}
                <span v-if="category.name === form.category" class="text-[10px] font-semibold text-[var(--dt-royal)]">({{ __('Primary') }})</span>
                <button
                  v-else
                  type="button"
                  class="ml-0.5 rounded text-ink-gray-5 hover:text-ink-gray-9 focus:outline-none focus-visible:ring-2 focus-visible:ring-outline-gray-3"
                  :aria-label="__('Remove {0}', [category.label])"
                  @click="removeCategory(category.name)"
                >
                  ×
                </button>
              </span>
            </div>
          </div>
          <label class="block space-y-1">
            <span class="block text-sm font-medium text-ink-gray-7">{{ __('Currency') }} *</span>
            <select v-model="form.currency" class="dt-filter-select block h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white text-sm leading-normal">
              <option v-for="code in supportedCurrencies" :key="code" :value="code">{{ code }}</option>
            </select>
          </label>
          <label class="block space-y-1">
            <span class="block text-sm font-medium text-ink-gray-7">{{ __('Price') }} ({{ form.currency }}) *</span>
            <TextInput v-model="form.price" type="number" min="0" :step="priceStep" :placeholder="pricePlaceholder" />
            <span v-if="fieldErrors.price" class="block text-xs text-red-600">{{ fieldErrors.price }}</span>
          </label>
          <label class="flex items-center gap-2 self-end pb-1 text-sm text-ink-gray-7">
            <input v-model="form.is_active" type="checkbox" class="rounded border-outline-gray-3" />
            {{ __('Active') }}
          </label>
          <div v-if="form.product_kind === 'Variant'" class="space-y-4 sm:col-span-2">
            <label class="block space-y-1">
              <span class="text-sm text-ink-gray-7">{{ __('Template') }} *</span>
              <Link paged size="control" :value="form.variant_of" doctype="DoubleT Product" :filters="{ product_kind: 'Template' }" :disabled="isExistingVariant" :placeholder="__('Select a template')" @change="value => (form.variant_of = value || '')" />
              <span v-if="fieldErrors.variant_of" class="block text-xs text-red-600">{{ fieldErrors.variant_of }}</span>
            </label>
            <div class="space-y-2">
              <div class="flex items-center justify-between">
                <span class="text-sm text-ink-gray-7">{{ __('Variant Attributes') }} *</span>
                <Button v-if="!isExistingVariant" variant="subtle" size="sm" :label="__('Add Attribute')" iconLeft="plus" @click="addVariantAttribute" />
              </div>
              <div v-for="(attribute, index) in form.variant_attributes" :key="index" class="grid gap-2 sm:grid-cols-[1fr_1fr_auto]">
                <TextInput v-model="attribute.attribute_name" :disabled="isExistingVariant" :placeholder="__('Attribute (for example, Color)')" />
                <TextInput v-model="attribute.attribute_value" :disabled="isExistingVariant" :placeholder="__('Value (for example, Red)')" />
                <Button v-if="!isExistingVariant" variant="subtle" icon="trash-2" :aria-label="__('Remove attribute')" @click="removeVariantAttribute(index)" />
              </div>
              <span v-if="fieldErrors.variant_attributes" class="block text-xs text-red-600">{{ fieldErrors.variant_attributes }}</span>
              <span v-if="isExistingVariant" class="block text-xs text-ink-gray-5">{{ __('Variant template and attributes cannot be changed after creation.') }}</span>
            </div>
          </div>
          <label class="block space-y-1 sm:col-span-2">
            <span class="block text-sm font-medium text-ink-gray-7">{{ __('Description') }}</span>
            <textarea v-model="form.description" rows="3" class="w-full rounded border border-outline-gray-2 bg-surface-white px-3 py-2 text-sm" />
          </label>
        </div>

        <ErrorMessage v-if="error" class="mt-4" :message="error" />
        <Button v-if="needsReload" class="mt-3" variant="subtle" :label="__('Reload latest Product')" @click="reloadLatest" />
      </div>
      <div class="flex justify-end gap-2 px-4 pb-6 pt-4 sm:px-6">
        <Button variant="subtle" :label="__('Cancel')" @click="show = false" />
        <Button variant="solid" :label="isEditMode ? __('Save') : __('Create')" :loading="submitting" @click="saveProduct" />
      </div>
    </template>
  </Dialog>
  <FilesUploader
    v-if="showImageUploader"
    v-model="showImageUploader"
    doctype=""
    docname=""
    :options="imageUploadOptions"
    @after="applyUploadedImage"
  />
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { Button, Dialog, TextInput, call } from 'frappe-ui'
import FilesUploader from '@/components/FilesUploader/FilesUploader.vue'
import ProductThumbnail from '@/components/ProductThumbnail.vue'
import Link from '@/components/Controls/Link.vue'
import { resolveProductImage } from '@/utils/productCatalog'
import { getBaseCurrency, getCurrencyPrecision, getCurrencyStep, getSupportedCurrencies } from '@/utils/currency'

const props = defineProps({
  product: { type: Object, default: null },
  categories: { type: Array, default: () => [] },
  templates: { type: Array, default: () => [] },
  canEditImage: { type: Boolean, default: true },
})
const emit = defineEmits(['saved', 'reload-latest', 'category-created'])
const show = defineModel({ type: Boolean })
const submitting = ref(false)
const error = ref('')
const fieldErrors = reactive({})
const needsReload = ref(false)
const showImageUploader = ref(false)
const creatingCategory = ref(false)
const canCreateCategory = ref(false)
let categoryPermissionVersion = 0
const savingCategory = ref(false)
const newCategoryName = ref('')
const categoryError = ref('')
const categoryNames = reactive({})
const selectedTemplate = ref(null)
let templateVersion = 0
const previousPrimaryCategory = ref('')
const imageUploadOptions = {
  folder: 'Home/Attachments',
  allowMultiple: false,
  restrictions: { maxNumberOfFiles: 1, allowedFileTypes: ['image/*'] },
}
const supportedCurrencies = getSupportedCurrencies()
const form = reactive({
  product_name: '',
  image: '',
  currency: getBaseCurrency(),
  sku: '',
  product_kind: 'Standard',
  category: '',
  categories: [],
  variant_of: '',
  variant_attributes: [],
  price: 0,
  description: '',
  is_active: true,
})
const priceStep = computed(() => getCurrencyStep(form.currency))
const pricePlaceholder = computed(() => getCurrencyPrecision(form.currency) === 0 ? '0' : '0.00')

const isEditMode = computed(() => Boolean(props.product?.name))
const isExistingVariant = computed(() => isEditMode.value && props.product?.product_kind === 'Variant')
const availableTemplates = computed(() => props.templates.filter((template) => template.name !== props.product?.name))
const displayImage = computed(() => resolveProductImage({
  image: form.image,
  product_kind: form.product_kind,
  variant_of: form.variant_of,
}, selectedTemplate.value ? [selectedTemplate.value, ...props.templates] : props.templates))
watch(() => form.variant_of, async name => {
  const version = ++templateVersion
  selectedTemplate.value = null
  if (!name) return
  const cached = props.templates.find(row => row.name === name)
  if (cached) { selectedTemplate.value = cached; return }
  try {
    const row = await call('frappe.client.get', { doctype: 'DoubleT Product', name })
    if (version === templateVersion && form.variant_of === name) selectedTemplate.value = row
  } catch { /* The linked Template image is not available to this user. */ }
})
const imageSourceDescription = computed(() => {
  if (displayImage.value.source === 'product') return __('This Product uses its own image.')
  if (displayImage.value.source === 'template') return __('Previewing the linked Template image. Add an image to override it for this Variant.')
  return __('No image yet. A placeholder is used until you add one.')
})
const selectedCategories = computed(() => uniqueCategories([form.category, ...form.categories]).map((name) => {
  const category = props.categories.find((item) => item.name === name)
  return { name, label: category?.category_name || categoryNames[name] || __('Category') }
}))
async function resolveCategoryName(name) {
  if (!name || categoryNames[name] || props.categories.some(row => row.name === name)) return
  try {
    const row = await call('frappe.client.get', { doctype: 'DoubleT Product Category', name })
    if (row?.name === name) categoryNames[name] = row.category_name || __('Category')
  } catch { /* Restricted category metadata is not shown. */ }
}

watch(show, (isOpen) => {
  const version = ++categoryPermissionVersion
  if (!isOpen) return
  populateForm()
  canCreateCategory.value = false
  call('frappe.client.has_permission', { doctype: 'DoubleT Product Category', docname: '', perm_type: 'create' })
    .then(result => { if (show.value && version === categoryPermissionVersion) canCreateCategory.value = Boolean(result?.has_permission) })
    .catch(() => { if (version === categoryPermissionVersion) canCreateCategory.value = false })
})

watch(() => props.product, () => {
  if (show.value) populateForm()
})

async function createCategory() {
  if (!canCreateCategory.value) return
  const categoryName = newCategoryName.value.trim()
  if (!categoryName || savingCategory.value) {
    categoryError.value = __('Category Name is required.')
    return
  }
  savingCategory.value = true
  categoryError.value = ''
  try {
    const category = await call('frappe.client.insert', {
      doc: { doctype: 'DoubleT Product Category', category_name: categoryName },
    })
    form.category = category.name
    categoryNames[category.name] = category.category_name || categoryName
    ensurePrimaryCategory()
    emit('category-created', category)
    creatingCategory.value = false
    newCategoryName.value = ''
  } catch (exception) {
    categoryError.value = exception?.messages?.[0] || exception?.message || __('Unable to create category.')
  } finally {
    savingCategory.value = false
  }
}

function populateForm() {
  error.value = ''
  clearFieldErrors()
  creatingCategory.value = false
  newCategoryName.value = ''
  categoryError.value = ''
  previousPrimaryCategory.value = props.product?.category || ''
  needsReload.value = false
  showImageUploader.value = false
  Object.assign(form, {
    product_name: props.product?.product_name || '',
    image: props.product?.image || '',
    sku: props.product?.sku || '',
    product_kind: props.product?.product_kind || 'Standard',
    category: props.product?.category || '',
    categories: uniqueCategories([
      ...(props.product?.categories || []).map((row) => row.category),
      props.product?.category,
    ]),
    variant_of: props.product?.variant_of || '',
    variant_attributes: (props.product?.variant_attributes || []).map((row) => ({
      attribute_name: row.attribute_name || '',
      attribute_value: row.attribute_value || '',
    })),
    price: props.product?.price ?? 0,
    currency: props.product?.currency || getBaseCurrency(),
    description: props.product?.description || '',
    is_active: props.product ? isActive(props.product.is_active) : true,
  })
  uniqueCategories([form.category, ...form.categories]).forEach(resolveCategoryName)
}

function isActive(value) {
  return value === 1 || value === '1' || value === true
}

function validate() {
  clearFieldErrors()
  if (!form.product_name.trim()) fieldErrors.product_name = __('Product Name is required.')
  if (form.price === '' || Number.isNaN(Number(form.price)) || Number(form.price) < 0) {
    fieldErrors.price = __('Price must be a nonnegative number.')
  }
  if (form.product_kind === 'Variant') {
    if (!form.variant_of) fieldErrors.variant_of = __('Template is required for a Variant.')
    const attributes = form.variant_attributes.filter((row) => row.attribute_name.trim() || row.attribute_value.trim())
    const names = new Set()
    if (!attributes.length || attributes.some((row) => !row.attribute_name.trim() || !row.attribute_value.trim())) {
      fieldErrors.variant_attributes = __('Add at least one complete attribute and value.')
    } else if (attributes.some((row) => {
      const name = row.attribute_name.trim().toLocaleLowerCase()
      if (names.has(name)) return true
      names.add(name)
      return false
    })) {
      fieldErrors.variant_attributes = __('Each Variant Attribute can only be used once.')
    }
  }
  return Object.values(fieldErrors)[0] || ''
}

async function saveProduct() {
  if (submitting.value) return
  error.value = validate()
  if (error.value) return

  submitting.value = true
  const fields = {
    product_name: form.product_name.trim(),
    image: form.image || null,
    category: form.category,
    categories: uniqueCategories([...form.categories, form.category]).map((category) => ({ category })),
    product_kind: form.product_kind,
    variant_of: form.product_kind === 'Variant' ? form.variant_of : null,
    variant_attributes: form.product_kind === 'Variant'
      ? form.variant_attributes.map((row) => ({
          attribute_name: row.attribute_name.trim(),
          attribute_value: row.attribute_value.trim(),
        }))
      : [],
    currency: form.currency || getBaseCurrency(),
    price: Number(form.price),
    description: form.description,
    is_active: form.is_active ? 1 : 0,
  }
  const doc = isEditMode.value
    ? { ...props.product, ...fields, sku: props.product.sku }
    : { doctype: 'DoubleT Product', ...fields, sku: form.sku.trim() }

  try {
    const saved = await call(isEditMode.value ? 'frappe.client.save' : 'frappe.client.insert', { doc })
    emit('saved', saved)
    show.value = false
  } catch (exception) {
    const message = exception?.messages?.[0] || exception?.message || __('Unable to save product.')
    if (String(message).toLowerCase().includes('modified after')) {
      error.value = __('This Product was changed by someone else. Reload the latest version before saving your changes.')
      needsReload.value = true
    } else {
      error.value = message
    }
  } finally {
    submitting.value = false
  }
}

function clearFieldErrors() {
  Object.keys(fieldErrors).forEach((key) => delete fieldErrors[key])
}

function applyUploadedImage(files) {
  const image = files?.[0]?.file_url
  if (image) form.image = image
}

function uniqueCategories(categories) {
  return [...new Set(categories.filter(Boolean))]
}

function ensurePrimaryCategory() {
  form.categories = uniqueCategories([
    ...form.categories.filter(name => form.category || name !== previousPrimaryCategory.value),
    form.category,
  ])
  previousPrimaryCategory.value = form.category
}

function isCategorySelected(category) {
  return form.categories.includes(category) || form.category === category
}
function addCategory(name) {
  if (name) { form.categories = uniqueCategories([...form.categories, name]); void resolveCategoryName(name) }
}

function toggleCategory(category, selected) {
  if (category === form.category) return
  form.categories = selected
    ? uniqueCategories([...form.categories, category])
    : form.categories.filter((name) => name !== category)
}

function removeCategory(category) {
  if (category !== form.category) toggleCategory(category, false)
}

function handleKindChange() {
  clearFieldErrors()
  if (form.product_kind !== 'Variant') {
    form.variant_of = ''
    form.variant_attributes = []
  } else if (!form.variant_attributes.length) {
    addVariantAttribute()
  }
}

function addVariantAttribute() {
  form.variant_attributes.push({ attribute_name: '', attribute_value: '' })
}

function removeVariantAttribute(index) {
  form.variant_attributes.splice(index, 1)
}

function reloadLatest() {
  emit('reload-latest', props.product?.name)
}
</script>
