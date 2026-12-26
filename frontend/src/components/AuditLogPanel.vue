<template>
  <div class="flex min-h-0 min-w-0 flex-1 flex-col gap-4 overflow-y-auto p-4 sm:p-5" data-testid="audit-log-panel">
    <!-- Header & Toolbar -->
    <div class="flex flex-col gap-3 border-b border-outline-gray-2 pb-4 sm:flex-row sm:items-center sm:justify-between">
      <div class="min-w-0">
        <h3 class="text-base font-semibold text-ink-gray-9">
          {{ __('Audit Log') }}
        </h3>
        <p class="mt-0.5 text-xs text-ink-gray-5">
          {{ __('Field change history recorded automatically on save.') }}
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-2">
        <button
          type="button"
          class="inline-flex h-8 items-center gap-1.5 rounded-lg border border-gray-300 bg-white px-3 text-xs font-medium text-gray-800 transition-colors hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-60"
          style="background-color: #ffffff; color: #1f2937;"
          :disabled="loading"
          data-testid="audit-log-refresh"
          @click="refresh"
        >
          <FeatherIcon name="refresh-cw" class="size-3.5 shrink-0" :class="loading ? 'animate-spin' : ''" />
          <span>{{ __('Refresh') }}</span>
        </button>

        <button
          type="button"
          class="inline-flex h-8 items-center gap-1.5 rounded-lg border border-gray-900 bg-gray-900 px-3 text-xs font-medium text-white transition-colors hover:bg-gray-800 disabled:cursor-not-allowed disabled:opacity-60"
          style="background-color: #111827; color: #ffffff;"
          :disabled="exporting || !docname || Boolean(accessDenied)"
          data-testid="audit-log-export-xlsx"
          @click="exportExcel"
        >
          <FeatherIcon :name="exporting ? 'loader' : 'download'" class="size-3.5 shrink-0" :class="exporting ? 'animate-spin' : ''" />
          <span>{{ exporting ? __('Exporting...') : __('Export Excel (.xlsx)') }}</span>
        </button>
      </div>
    </div>

    <!-- Filters -->
    <div v-if="!accessDenied" class="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:flex lg:flex-wrap lg:items-center">
      <select
        v-model="selectedField"
        class="dt-filter-select h-9 min-w-0 rounded-lg border border-gray-300 bg-white text-sm text-gray-900 focus:border-gray-500 focus:outline-none sm:min-w-[180px]"
        style="background-color: #ffffff; color: #111827;"
        :aria-label="__('Filter by field')"
        data-testid="audit-log-field-filter"
        @change="onFilterChange"
      >
        <option value="">{{ __('All fields') }}</option>
        <option v-for="item in availableFields" :key="item.fieldname" :value="item.fieldname">
          {{ item.label }}
        </option>
      </select>

      <select
        v-model="selectedActor"
        class="dt-filter-select h-9 min-w-0 rounded-lg border border-gray-300 bg-white text-sm text-gray-900 focus:border-gray-500 focus:outline-none sm:min-w-[180px]"
        style="background-color: #ffffff; color: #111827;"
        :aria-label="__('Filter by user')"
        data-testid="audit-log-actor-filter"
        @change="onFilterChange"
      >
        <option value="">{{ __('All users') }}</option>
        <option v-for="item in availableActors" :key="item.actor" :value="item.actor">
          {{ item.actor_name }}
        </option>
      </select>

      <button
        v-if="hasActiveFilters"
        type="button"
        class="inline-flex h-9 items-center justify-center gap-1 rounded-lg border border-gray-300 bg-white px-3 text-xs font-medium text-gray-700 hover:bg-gray-50"
        style="background-color: #ffffff; color: #374151;"
        data-testid="audit-log-reset-filters"
        @click="resetFilters"
      >
        <FeatherIcon name="x" class="size-3.5 shrink-0" />
        <span>{{ __('Reset') }}</span>
      </button>

      <span v-if="!loading && !error" class="text-xs tabular-nums text-ink-gray-5 lg:ml-auto">
        {{ __('{0} changes', [total]) }}
      </span>
    </div>

    <!-- Loading -->
    <div v-if="loading && !entries.length" class="space-y-3" data-testid="audit-log-loading">
      <div v-for="n in 3" :key="n" class="animate-pulse rounded-xl border border-outline-gray-2 bg-surface-gray-1 p-4">
        <div class="h-3 w-40 rounded bg-gray-200" />
        <div class="mt-2 h-4 w-64 rounded bg-gray-200" />
      </div>
    </div>

    <!-- Permission Denied / Error -->
    <div
      v-else-if="accessDenied"
      role="alert"
      class="flex flex-col items-center justify-center gap-2 rounded-xl border border-amber-200 bg-amber-50 p-6 text-center text-sm text-amber-900"
      data-testid="audit-log-forbidden"
    >
      <FeatherIcon name="lock" class="size-6 text-amber-700" />
      <p class="font-medium">{{ __('Access denied') }}</p>
      <p class="text-xs text-amber-800">{{ error }}</p>
    </div>

    <div
      v-else-if="error"
      role="alert"
      class="flex flex-col items-start justify-between gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700 sm:flex-row sm:items-center"
      data-testid="audit-log-error"
    >
      <span class="min-w-0 break-words">{{ error }}</span>
      <button
        type="button"
        class="inline-flex h-8 shrink-0 items-center rounded-lg border border-red-300 bg-white px-3 text-xs font-medium text-red-700 hover:bg-red-50"
        style="background-color: #ffffff; color: #b91c1c;"
        @click="refresh"
      >
        {{ __('Retry') }}
      </button>
    </div>

    <!-- Empty -->
    <div
      v-else-if="!entries.length"
      class="flex flex-col items-center justify-center gap-2 rounded-xl border border-dashed border-outline-gray-2 px-5 py-10 text-center text-sm text-ink-gray-5"
      data-testid="audit-log-empty"
    >
      <FeatherIcon name="clock" class="size-7 text-ink-gray-4" aria-hidden="true" />
      <p class="font-medium text-ink-gray-7">
        {{ hasActiveFilters ? __('No matching audit log entries.') : __('No edit history yet.') }}
      </p>
      <p class="text-xs text-ink-gray-5">
        {{ hasActiveFilters ? __('Try clearing your field or user filters.') : __('Changes made to this record will appear here.') }}
      </p>
    </div>

    <!-- Timeline Entries -->
    <ol v-else class="space-y-3" data-testid="audit-log-list">
      <li
        v-for="(entry, idx) in entries"
        :key="`${entry.version_name}-${entry.fieldname}-${entry.change_type}-${idx}`"
        class="min-w-0 rounded-xl border border-outline-gray-2 bg-white p-3.5 shadow-2xs sm:p-4"
        style="background-color: #ffffff;"
      >
        <div class="flex flex-col gap-1.5 sm:flex-row sm:items-center sm:justify-between">
          <div class="flex min-w-0 flex-wrap items-center gap-2">
            <span class="truncate text-sm font-semibold text-ink-gray-9">
              {{ entry.actor_name || entry.actor }}
            </span>
            <span v-if="entry.actor && entry.actor !== entry.actor_name" class="truncate text-xs text-ink-gray-5">
              {{ entry.actor }}
            </span>
            <span
              class="inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-medium"
              :class="changeMeta(entry.change_type).badgeClass"
            >
              {{ changeMeta(entry.change_type).label }}
            </span>
          </div>

          <time class="shrink-0 text-xs tabular-nums text-ink-gray-5" :datetime="entry.timestamp">
            {{ displayTimestamp(entry) }}
          </time>
        </div>

        <div class="mt-2 flex flex-wrap items-center gap-1.5 text-xs text-ink-gray-6">
          <span class="font-medium text-ink-gray-8">{{ entry.field_label || entry.fieldname }}</span>
          <span v-if="entry.row_label" class="rounded bg-surface-gray-2 px-1.5 py-0.5 text-[11px] font-medium text-ink-gray-7">
            {{ entry.row_label }}
          </span>
        </div>

        <!-- Value Diff -->
        <div v-if="entry.change_type === 'row_added'" class="mt-2 rounded-lg border border-emerald-200 bg-emerald-50/70 px-3 py-2 text-xs text-emerald-900">
          <span class="break-words">{{ displayValue(entry.new_value).text }}</span>
        </div>

        <div v-else-if="entry.change_type === 'row_removed'" class="mt-2 rounded-lg border border-red-200 bg-red-50/70 px-3 py-2 text-xs text-red-900">
          <span class="break-words line-through">{{ displayValue(entry.old_value).text }}</span>
        </div>

        <div v-else class="mt-2 flex flex-col gap-1.5 text-xs sm:flex-row sm:items-stretch sm:gap-2">
          <div class="min-w-0 flex-1 rounded-lg border border-red-200 bg-red-50/60 px-2.5 py-1.5">
            <span class="block text-[10px] font-semibold uppercase tracking-wide text-red-700">{{ __('Old Value') }}</span>
            <span
              class="mt-0.5 block break-words"
              :class="displayValue(entry.old_value).isEmpty ? 'italic text-ink-gray-5' : 'text-red-900'"
            >
              {{ displayValue(entry.old_value).text }}
            </span>
          </div>

          <div class="hidden items-center justify-center text-ink-gray-4 sm:flex" aria-hidden="true">
            <FeatherIcon name="arrow-right" class="size-4" />
          </div>

          <div class="min-w-0 flex-1 rounded-lg border border-emerald-200 bg-emerald-50/60 px-2.5 py-1.5">
            <span class="block text-[10px] font-semibold uppercase tracking-wide text-emerald-700">{{ __('New Value') }}</span>
            <span
              class="mt-0.5 block break-words"
              :class="displayValue(entry.new_value).isEmpty ? 'italic text-ink-gray-5' : 'text-emerald-900 font-medium'"
            >
              {{ displayValue(entry.new_value).text }}
            </span>
          </div>
        </div>
      </li>
    </ol>

    <!-- Load More -->
    <div v-if="hasMore && !loading" class="flex justify-center pt-1">
      <button
        type="button"
        class="inline-flex h-8 items-center gap-1.5 rounded-lg border border-gray-300 bg-white px-4 text-xs font-medium text-gray-800 hover:bg-gray-50 disabled:opacity-60"
        style="background-color: #ffffff; color: #1f2937;"
        :disabled="loadingMore"
        data-testid="audit-log-load-more"
        @click="loadMore"
      >
        <FeatherIcon v-if="loadingMore" name="loader" class="size-3.5 animate-spin" />
        <span>{{ loadingMore ? __('Loading...') : __('Load more') }}</span>
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { FeatherIcon, call, toast } from 'frappe-ui'
import {
  buildAuditLogExportFilename,
  buildAuditLogExportUrl,
  buildAuditLogQueryParams,
  formatAuditTimestamp,
  formatAuditValue,
  getChangeTypeMeta,
} from '@/utils/auditLog'

const props = defineProps({
  doctype: { type: String, required: true },
  docname: { type: String, required: true },
})

const entries = ref([])
const total = ref(0)
const hasMore = ref(false)
const availableFields = ref([])
const availableActors = ref([])
const selectedField = ref('')
const selectedActor = ref('')
const loading = ref(false)
const loadingMore = ref(false)
const exporting = ref(false)
const error = ref('')
const accessDenied = ref(false)

const PAGE_SIZE = 30
let requestVersion = 0

const hasActiveFilters = computed(() => Boolean(selectedField.value || selectedActor.value))

function apiErrorMessage(err) {
  return (
    err?.messages?.join?.('; ') ||
    err?._server_messages?.join?.('; ') ||
    err?.message ||
    __('Failed to load audit log.')
  )
}

function isForbiddenError(err) {
  const msg = String(err?.message || '').toLowerCase()
  return (
    err?.httpStatusCode === 403 ||
    err?.status === 403 ||
    err?.exc_type === 'PermissionError' ||
    msg.includes('not permitted') ||
    msg.includes('permission')
  )
}

function displayTimestamp(entry) {
  return formatAuditTimestamp(entry?.timestamp || entry?.timestamp_display)
}

function displayValue(val) {
  return formatAuditValue(val, __)
}

function changeMeta(changeType) {
  return getChangeTypeMeta(changeType, __)
}

async function fetchPage({ append = false } = {}) {
  if (!props.doctype || !props.docname) return
  const reqId = ++requestVersion
  if (append) {
    loadingMore.value = true
  } else {
    loading.value = true
  }
  error.value = ''
  if (!append) accessDenied.value = false

  try {
    const params = buildAuditLogQueryParams({
      doctype: props.doctype,
      docname: props.docname,
      fieldname: selectedField.value,
      actor: selectedActor.value,
      limit: PAGE_SIZE,
      offset: append ? entries.value.length : 0,
    })
    const res = await call('doublet_crm.api.audit_log.get_record_audit_log', params)
    if (reqId !== requestVersion) return
    const nextRows = Array.isArray(res?.entries) ? res.entries : []
    entries.value = append ? [...entries.value, ...nextRows] : nextRows
    total.value = Number(res?.total || 0)
    hasMore.value = Boolean(res?.has_more)
    availableFields.value = Array.isArray(res?.available_fields) ? res.available_fields : []
    availableActors.value = Array.isArray(res?.available_actors) ? res.available_actors : []
  } catch (err) {
    if (reqId !== requestVersion) return
    if (isForbiddenError(err)) {
      accessDenied.value = true
      error.value = __('You do not have permission to view audit history for this record.')
    } else {
      error.value = apiErrorMessage(err)
    }
    if (!append) entries.value = []
  } finally {
    if (reqId === requestVersion) {
      loading.value = false
      loadingMore.value = false
    }
  }
}

function refresh() {
  void fetchPage({ append: false })
}

function onFilterChange() {
  void fetchPage({ append: false })
}

function resetFilters() {
  selectedField.value = ''
  selectedActor.value = ''
  void fetchPage({ append: false })
}

function loadMore() {
  if (loadingMore.value || !hasMore.value) return
  void fetchPage({ append: true })
}

async function exportExcel() {
  if (exporting.value || !props.doctype || !props.docname) return
  exporting.value = true
  try {
    const url = buildAuditLogExportUrl({
      doctype: props.doctype,
      docname: props.docname,
      fieldname: selectedField.value,
      actor: selectedActor.value,
    })
    const response = await fetch(url, {
      credentials: 'same-origin',
      headers: {
        Accept: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      },
    })
    if (!response.ok) {
      throw new Error(response.status === 403 ? __('Not permitted') : __('Export failed'))
    }
    const blob = await response.blob()
    const blobUrl = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = blobUrl
    link.download = buildAuditLogExportFilename(props.doctype, props.docname)
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(blobUrl)
  } catch (err) {
    toast.error(apiErrorMessage(err))
  } finally {
    exporting.value = false
  }
}

onMounted(() => {
  void fetchPage({ append: false })
})

watch(
  () => [props.doctype, props.docname],
  () => {
    selectedField.value = ''
    selectedActor.value = ''
    entries.value = []
    availableFields.value = []
    availableActors.value = []
    void fetchPage({ append: false })
  },
)
</script>
