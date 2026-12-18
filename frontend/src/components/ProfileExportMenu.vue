<template>
  <div ref="containerRef" class="relative inline-block">
    <button
      type="button"
      class="inline-flex h-8 items-center gap-1.5 rounded-lg border border-gray-300 bg-white px-3 text-sm font-medium text-gray-800 transition-colors hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-60"
      style="background-color: #ffffff;"
      :disabled="Boolean(exportingFormat) || !docname"
      :aria-expanded="menuOpen"
      aria-haspopup="menu"
      data-testid="export-profile-trigger"
      @click="menuOpen = !menuOpen"
    >
      <FeatherIcon
        :name="exportingFormat ? 'loader' : 'download'"
        class="size-4 shrink-0"
        :class="exportingFormat ? 'animate-spin' : ''"
      />
      <span>{{ exportingFormat ? __('Exporting...') : __('Export Profile') }}</span>
      <FeatherIcon :name="menuOpen ? 'chevron-up' : 'chevron-down'" class="size-3.5 shrink-0 text-gray-500" />
    </button>

    <div
      v-if="menuOpen"
      role="menu"
      class="absolute right-0 z-50 mt-1.5 w-52 overflow-hidden rounded-xl border border-gray-200 bg-white py-1 shadow-xl"
      style="background-color: #ffffff;"
      data-testid="export-profile-menu"
    >
      <button
        type="button"
        role="menuitem"
        class="flex w-full items-center gap-2 px-3.5 py-2 text-left text-sm text-gray-800 hover:bg-gray-100 disabled:opacity-50"
        :disabled="Boolean(exportingFormat)"
        data-testid="export-profile-xlsx"
        @click="download('xlsx')"
      >
        <FeatherIcon name="file-text" class="size-4 shrink-0 text-emerald-700" />
        <span>{{ __('Export Excel (.xlsx)') }}</span>
      </button>
      <button
        type="button"
        role="menuitem"
        class="flex w-full items-center gap-2 px-3.5 py-2 text-left text-sm text-gray-800 hover:bg-gray-100 disabled:opacity-50"
        :disabled="Boolean(exportingFormat)"
        data-testid="export-profile-pdf"
        @click="download('pdf')"
      >
        <FeatherIcon name="file" class="size-4 shrink-0 text-red-600" />
        <span>{{ __('Export PDF (.pdf)') }}</span>
      </button>
    </div>
  </div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { FeatherIcon, toast } from 'frappe-ui'
import {
  buildProfileExportFilename,
  buildProfileExportUrl,
} from '@/utils/profileExport'

const props = defineProps({
  doctype: { type: String, required: true },
  docname: { type: String, required: true },
})

const menuOpen = ref(false)
const exportingFormat = ref('')
const containerRef = ref(null)

function onClickOutside(event) {
  if (containerRef.value && !containerRef.value.contains(event.target)) {
    menuOpen.value = false
  }
}

onMounted(() => {
  document.addEventListener('click', onClickOutside)
})

onBeforeUnmount(() => {
  document.removeEventListener('click', onClickOutside)
})

async function download(format) {
  if (exportingFormat.value || !props.docname) return
  menuOpen.value = false
  exportingFormat.value = format
  try {
    const url = buildProfileExportUrl(props.doctype, props.docname, format)
    const response = await fetch(url, {
      credentials: 'same-origin',
      headers: {
        Accept:
          format === 'pdf'
            ? 'application/pdf'
            : 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      },
    })
    if (!response.ok) {
      throw new Error(
        response.status === 403
          ? __('You do not have permission to export this profile.')
          : __('Unable to export profile. Please try again.'),
      )
    }
    const contentType = response.headers.get('content-type') || ''
    if (contentType.includes('text/html') || contentType.includes('application/json')) {
      throw new Error(__('Unable to export profile. Please sign in and try again.'))
    }
    const blob = await response.blob()
    const blobUrl = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = blobUrl
    link.download = buildProfileExportFilename(props.doctype, props.docname, format)
    link.click()
    setTimeout(() => URL.revokeObjectURL(blobUrl), 1000)
  } catch (err) {
    toast.error(err?.message || __('Unable to export profile. Please try again.'))
  } finally {
    exportingFormat.value = ''
  }
}
</script>
