<template>
  <select
    :value="modelValue"
    class="h-9 rounded-md border border-outline-gray-2 bg-white px-3 text-sm text-ink-gray-8"
    :aria-label="__('Filter by Tag')"
    @change="onChange"
  >
    <option value="">{{ __('All Tags') }}</option>
    <option v-for="item in tags" :key="item.tag" :value="item.tag">
      {{ item.tag }} ({{ item.count }})
    </option>
  </select>
</template>

<script setup>
import { onMounted, ref, watch } from 'vue'
import { call } from 'frappe-ui'

const props = defineProps({
  doctype: { type: String, required: true },
  modelValue: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue', 'docnames-resolved'])
const tags = ref([])
const lastResolvedTag = ref(null)

async function resolveTagDocnames(rawVal) {
  const val = rawVal || ''
  if (lastResolvedTag.value === val) return
  lastResolvedTag.value = val
  if (!val) {
    emit('docnames-resolved', null)
    return
  }
  try {
    const res = await call('doublet_crm.api.tags.get_tagged_docnames', {
      doctype: props.doctype,
      tag: val,
    })
    if (lastResolvedTag.value === val) {
      emit('docnames-resolved', res?.docnames || [])
    }
  } catch {
    if (lastResolvedTag.value === val) {
      emit('docnames-resolved', [])
    }
  }
}

async function loadTags() {
  try {
    const res = await call('doublet_crm.api.tags.list_available_tags', {
      doctype: props.doctype,
    })
    tags.value = res?.tags || []
  } catch {
    tags.value = []
  }
}

async function onChange(event) {
  const val = event.target.value || ''
  emit('update:modelValue', val)
  await resolveTagDocnames(val)
}

watch(
  () => props.modelValue,
  async (val) => {
    await resolveTagDocnames(val)
  },
  { immediate: true },
)

onMounted(loadTags)
</script>
