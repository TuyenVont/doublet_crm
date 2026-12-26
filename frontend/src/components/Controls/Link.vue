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
      :max-options="paged ? Math.max(26, pagedOptions.length) : 20"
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
          <div v-if="displayDescription(option)" class="flex min-w-0 flex-col gap-0.5">
            <div class="truncate text-sm font-medium text-ink-gray-9" :title="option.label">
              {{ option.label }}
            </div>
            <div class="min-w-0 truncate text-xs text-ink-gray-5" :title="displayDescription(option)">
              {{ displayDescription(option) }}
            </div>
          </div>
          <div v-else class="min-w-0 flex-1 truncate text-sm text-ink-gray-8" :title="option.label">
            {{ option.label }}
          </div>
        </slot>
      </template>

      <template #footer="{ value: v, close }">
        <p v-if="pagedError" role="alert" class="px-2 py-1 text-xs text-red-700">{{ pagedError }}</p>
        <Button v-if="paged && (pagedHasMore || pagedError)" variant="ghost" class="w-full" :label="pagedError ? __('Retry') : __('Load more')" :loading="pagedLoading" @click="loadPaged(true)" />
        <div v-if="attrs.onCreate" class="border-t border-outline-gray-1 pt-1">
          <Button
            variant="ghost"
            class="w-full !justify-start"
            :label="__('Create New')"
            iconLeft="plus"
            @click="() => attrs.onCreate(v, close)"
          />
        </div>
        <div class="mt-1 border-t border-outline-gray-1 pt-1">
          <Button
            variant="ghost"
            class="w-full !justify-start"
            :label="__('Clear Selection')"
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
import { createPagedLookupController, lookupOption } from '@/utils/pagedLookup'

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
const pagedController = createPagedLookupController({
  fetchPage: (request) => call('frappe.desk.search.search_widget', request),
  onChange: (snap) => {
    pagedRows.value = snap.rows
    pagedHasMore.value = snap.hasMore
    pagedLoading.value = snap.loading
    pagedError.value = snap.error
  },
})
let selectedVersion = 0
const pagedOptions = computed(() => selectedOption.value && !pagedRows.value.some(row => row.value === selectedOption.value.value)
  ? [selectedOption.value, ...pagedRows.value] : pagedRows.value)
watch(() => [props.paged, props.doctype, props.filters, autocomplete.value?.query], () => { pagedController.reset() }, { deep: true })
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
  if (!props.paged || !props.doctype) return
  await pagedController.load({ doctype: props.doctype, txt: text.value, filters: props.filters, append })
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
  if (!description) return ''
  const parts = description
    .split(/[,·]/)
    .map((s) => s.trim())
    .filter((s) => s && s !== option?.value && s !== option?.label && !/^(?:[a-z0-9]{10}|ID:\s*\S+)$/i.test(s))
    .slice(0, 2)
  return parts.join(' · ')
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
