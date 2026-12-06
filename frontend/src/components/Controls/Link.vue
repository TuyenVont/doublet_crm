<template>
  <div class="space-y-1.5 p-[2px] -m-[2px]">
    <label v-if="attrs.label" class="block" :class="labelClasses">
      {{ __(attrs.label) }}
    </label>
    <Autocomplete
      ref="autocomplete"
      v-model="value"
      :options="paged ? pagedOptions : options.data"
      :size="attrs.size || 'sm'"
      :variant="attrs.variant"
      :placeholder="attrs.placeholder"
      :disabled="attrs.disabled"
      :placement="attrs.placement"
      :filterable="false"
      :max-options="paged ? 26 : 20"
    >
      <template #target="{ open, togglePopover }">
        <slot name="target" v-bind="{ open, togglePopover }" />
      </template>

      <template #prefix>
        <slot name="prefix" />
      </template>

      <template #item-prefix="{ active, selected, option }">
        <slot name="item-prefix" v-bind="{ active, selected, option }" />
      </template>

      <template #item-label="{ active, selected, option }">
        <slot name="item-label" v-bind="{ active, selected, option }">
          <div v-if="displayDescription(option)" class="flex flex-col gap-1">
            <div class="flex-1 font-semibold truncate text-ink-gray-7">
              {{ option.label }}
            </div>
            <div class="flex-1 text-sm truncate text-ink-gray-5">
              {{ displayDescription(option) }}
            </div>
          </div>
          <div v-else class="flex-1 truncate text-ink-gray-7">
            {{ option.label }}
          </div>
        </slot>
      </template>

      <template #footer="{ value: v, close }">
        <p v-if="pagedError" role="alert" class="px-2 text-xs text-red-700">{{ pagedError }}</p>
        <Button v-if="paged && (pagedHasMore || pagedError)" variant="ghost" class="w-full" :label="pagedError ? __('Retry') : __('Load more')" :loading="pagedLoading" @click="loadPaged(true)" />
        <div v-if="attrs.onCreate">
          <Button
            variant="ghost"
            class="w-full !justify-start"
            :label="__('Create New')"
            iconLeft="plus"
            @click="() => attrs.onCreate(v, close)"
          />
        </div>
        <div>
          <Button
            variant="ghost"
            class="w-full !justify-start"
            :label="__('Clear')"
            iconLeft="x"
            @click="() => clearValue(close)"
          />
        </div>
      </template>
    </Autocomplete>
  </div>
</template>

<script setup>
import Autocomplete from '@/components/frappe-ui/Autocomplete.vue'
import { isTranslatable } from '@/utils'
import { watchDebounced } from '@vueuse/core'
import { createResource, call } from 'frappe-ui'
import { useAttrs, computed, ref, watch } from 'vue'
import { LOOKUP_PAGE_SIZE, lookupOption, lookupRequest } from '@/utils/pagedLookup'

const props = defineProps({
  doctype: { type: String, required: true },
  filters: { type: [Array, Object, String], default: () => [] },
  modelValue: { type: String, default: '' },
  hideMe: { type: Boolean, default: false },
  query: { type: String, default: '' },
  paged: { type: Boolean, default: false },
  selectedLabel: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue', 'change'])

const attrs = useAttrs()

const valuePropPassed = computed(() => 'value' in attrs)

const value = computed({
  get: () => {
    let v = valuePropPassed.value ? attrs.value : props.modelValue

    if (isTranslatable(props.doctype)) return __(v)
    return v
  },
  set: (val) => {
    return (
      val?.value &&
      emit(valuePropPassed.value ? 'change' : 'update:modelValue', val?.value)
    )
  },
})

const autocomplete = ref(null)
const text = ref('')
const pagedRows = ref([])
const selectedOption = ref(null)
const pagedLoading = ref(false)
const pagedError = ref('')
const pagedHasMore = ref(false)
let pagedVersion = 0
let selectedVersion = 0
const pagedOptions = computed(() => selectedOption.value && !pagedRows.value.some(row => row.value === selectedOption.value.value)
  ? [selectedOption.value, ...pagedRows.value] : pagedRows.value)
watch(() => [props.paged, props.doctype, props.filters, autocomplete.value?.query], () => { pagedVersion += 1; pagedRows.value = []; pagedHasMore.value = false }, { deep: true })
watch(() => [props.paged, props.doctype, props.selectedLabel, value.value], async ([paged, doctype, label, selected]) => {
  const version = ++selectedVersion
  if (!paged || !selected) { selectedOption.value = null; return }
  if (label) { selectedOption.value = { value: selected, label }; return }
  selectedOption.value = { value: selected, label: __('Selected record') }
  try {
    const row = await call('frappe.client.get', { doctype, name: selected })
    if (version === selectedVersion && value.value === selected) selectedOption.value = lookupOption(doctype, row)
  } catch { if (version === selectedVersion) selectedOption.value = { value: selected, label: __('Unavailable record') } }
}, { immediate: true })

async function loadPaged(append = false) {
  if (!props.paged || !props.doctype || (append && pagedLoading.value)) return
  const version = ++pagedVersion
  const start = append ? pagedRows.value.length : 0
  if (!append) pagedRows.value = []
  pagedLoading.value = true
  pagedError.value = ''
  try {
    const rows = await call('frappe.desk.search.search_widget', lookupRequest(props.doctype, text.value, props.filters, start))
    if (version !== pagedVersion) return
    const page = (rows || []).map(row => lookupOption(props.doctype, row))
    pagedRows.value = append ? [...pagedRows.value, ...page] : page
    pagedHasMore.value = page.length === LOOKUP_PAGE_SIZE
  } catch (error) {
    if (version === pagedVersion) pagedError.value = error?.messages?.[0] || error?.message || __('Unable to load options.')
  } finally {
    if (version === pagedVersion) pagedLoading.value = false
  }
}

watchDebounced(
  () => autocomplete.value?.query,
  (val) => {
    val = val || ''
    if (text.value === val) return
    text.value = val
    if (props.paged) loadPaged()
    else reload(val)
  },
  { debounce: 300, immediate: true },
)

watchDebounced(
  () => props.doctype,
  () => props.paged ? loadPaged() : reload(''),
  { debounce: 300, immediate: true },
)

watchDebounced(
  () => props.filters,
  () => {
    if (props.paged) loadPaged()
    else reload('', true)
  },
  { debounce: 300, immediate: true },
)

const options = createResource({
  url: 'frappe.desk.search.search_link',
  cache: [props.doctype, text.value, props.hideMe, props.filters, props.query],
  method: 'POST',
  params: {
    txt: text.value,
    doctype: props.doctype,
    query: props.query || undefined,
    filters: props.filters,
  },
  transform: (data) => {
    let allData = data.map((option) => {
      return {
        label: option.label || option.value,
        value: option.value,
        description: stripHtml(option.description),
      }
    })
    if (!props.hideMe && props.doctype == 'User') {
      allData.unshift({
        label: '@me',
        value: '@me',
      })
    }
    return allData
  },
})

function stripHtml(html) {
  if (!html) return ''
  return html
    .replace(/<[^>]*>/g, ' ')
    .replace(/&nbsp;/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
}

function displayDescription(option) {
  const description = option?.description?.trim() || ''
  if (!['DoubleT Contact', 'DoubleT Company', 'DoubleT Lead'].includes(props.doctype)) return description
  return description === option?.value || /^ID:\s*\S+$/i.test(description) ? '' : description
}

function reload(val, force = false) {
  if (!props.doctype) return
  if (
    !force &&
    options.data?.length &&
    val === options.params?.txt &&
    props.doctype === options.params?.doctype
  )
    return

  options.update({
    params: {
      txt: val,
      doctype: props.doctype,
      query: props.query || undefined,
      filters: props.filters,
    },
  })
  options.reload()
}

function clearValue(close) {
  emit(valuePropPassed.value ? 'change' : 'update:modelValue', '')
  close()
}

const labelClasses = computed(() => {
  return [
    {
      sm: 'text-xs',
      md: 'text-base',
    }[attrs.size || 'sm'],
    'text-ink-gray-5',
  ]
})

defineExpose({ reload })
</script>
