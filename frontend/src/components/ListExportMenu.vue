<template>
  <div v-if="canExport" class="relative inline-flex">
    <Button
      variant="subtle"
      iconLeft="download"
      :label="__('Export')"
      @click="dropdownOpen = !dropdownOpen"
    />

    <div
      v-if="dropdownOpen"
      class="fixed inset-0 z-40"
      @click="dropdownOpen = false"
    />
    <div
      v-if="dropdownOpen"
      class="absolute right-0 top-full z-50 mt-1 w-44 rounded-lg border border-outline-gray-2 bg-white p-1 shadow-lg"
      style="background-color: #ffffff;"
    >
      <button
        type="button"
        class="flex w-full items-center gap-2 rounded px-3 py-1.5 text-left text-sm text-ink-gray-8 hover:bg-surface-gray-1"
        @click="triggerExport('csv')"
      >
        <FeatherIcon name="file-text" class="size-3.5 text-ink-gray-5" />
        <span>{{ __('Export CSV') }}</span>
      </button>
      <button
        type="button"
        class="flex w-full items-center gap-2 rounded px-3 py-1.5 text-left text-sm text-ink-gray-8 hover:bg-surface-gray-1"
        @click="triggerExport('xlsx')"
      >
        <FeatherIcon name="grid" class="size-3.5 text-ink-gray-5" />
        <span>{{ __('Export Excel (.xlsx)') }}</span>
      </button>
    </div>
  </div>
</template>

<script setup>
import { Button, FeatherIcon, call } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import { buildExportUrl } from '@/utils/dataTransfer'

const props = defineProps({
  doctype: { type: String, required: true },
  filters: { type: Object, default: () => ({}) },
  search: { type: String, default: '' },
  tag: { type: String, default: '' },
})

const dropdownOpen = ref(false)
const canExport = ref(false)

onMounted(async () => {
  try {
    const res = await call('frappe.client.has_permission', {
      doctype: props.doctype,
      docname: '',
      perm_type: 'export',
    })
    canExport.value = Boolean(res && typeof res === 'object' ? res.has_permission : res)
  } catch {
    canExport.value = false
  }
})

function triggerExport(fileFormat) {
  dropdownOpen.value = false
  const url = buildExportUrl({
    doctype: props.doctype,
    fileFormat,
    filters: props.filters,
    search: props.search,
    tag: props.tag,
  })
  window.open(url, '_blank', 'noopener,noreferrer')
}
</script>
