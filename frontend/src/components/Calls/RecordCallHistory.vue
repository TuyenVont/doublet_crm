<template>
  <section class="min-w-0 flex-1 overflow-y-auto px-4 py-4 sm:px-5" :aria-label="__('Call history')">
    <div class="mb-3 flex flex-wrap items-center justify-between gap-2">
      <h2 class="text-sm font-semibold">{{ __('Call history') }}</h2>
      <Button :label="__('Refresh')" :loading="loading" @click="reload" />
    </div>
    <p v-if="error" class="mb-3 text-sm text-red-700" role="alert">{{ error }}</p>
    <p v-else-if="loading && !rows.length" role="status" class="text-sm text-ink-gray-5">
      {{ __('Loading calls…') }}
    </p>
    <p v-else-if="!rows.length" class="text-sm text-ink-gray-5">{{ __('No readable calls for this record.') }}</p>

    <ul v-if="rows.length && !error" class="divide-y divide-outline-gray-1" :aria-busy="loading">
      <li v-for="row in rows" :key="row.name" class="grid gap-2 py-3 sm:grid-cols-[minmax(0,1fr)_auto]">
        <div class="min-w-0">
          <RouterLink
            :to="{ name: 'CallDetail', params: { callId: row.name }, query: { from: 'customer' } }"
            class="inline-flex items-start gap-2 text-sm font-medium hover:underline"
          >
            <FeatherIcon name="phone" class="size-4 shrink-0" aria-hidden="true" />
            <span class="break-words">{{ __(row.call_type) }} · {{ row.customer_number || '—' }}</span>
          </RouterLink>
          <p class="mt-1 text-xs text-ink-gray-6">
            {{ __('Handled by {0}', [row.assignee_label || row.agent || __('Unassigned')]) }}
          </p>
          <RouterLink
            v-if="row.customer"
            :to="customerRoute(row.customer)"
            class="text-xs text-blue-600 underline [overflow-wrap:anywhere]"
          >
            {{ __(row.customer.doctype === 'DoubleT Lead' ? 'Lead' : 'Contact') }} · {{ row.customer.label }}
          </RouterLink>
        </div>
        <div class="flex flex-wrap items-center gap-2 self-start text-sm text-ink-gray-6 sm:justify-end">
          <Badge :label="__(row.status)" :theme="row.status === 'Missed' ? 'red' : 'gray'" />
          <time v-if="row.start_time" :datetime="row.start_time">{{ formatCallTime(row.start_time) }}</time>
        </div>
      </li>
    </ul>

    <Button
      v-if="hasMore || error"
      class="mt-3"
      :label="__(error ? 'Retry' : 'Load more')"
      :loading="loading"
      @click="error ? reload() : load()"
    />
  </section>
</template>

<script setup>
import { Badge, Button, FeatherIcon, call } from 'frappe-ui'
import { onBeforeUnmount, ref, watch } from 'vue'
import { formatCallTime } from '@/utils/contactCenterCalls'
import { isRecordPermissionError } from '@/utils/recordErrors'

const props = defineProps({
  referenceDoctype: { type: String, required: true },
  referenceName: { type: String, required: true },
})

const rows = ref([])
const loading = ref(false)
const hasMore = ref(false)
const error = ref('')
let requestId = 0
let offset = 0

function customerRoute(customer) {
  return customer.doctype === 'DoubleT Lead'
    ? { name: 'LeadDetail', params: { leadId: customer.name } }
    : { name: 'ContactDetail', params: { contactId: customer.name } }
}

async function load() {
  if (!props.referenceName || loading.value) return
  const id = ++requestId
  loading.value = true
  error.value = ''
  try {
    const result = await call('doublet_crm.contact_center_calls.get_record_calls', {
      doctype: props.referenceDoctype,
      name: props.referenceName,
      start: offset,
    })
    if (id !== requestId) return
    const merged = new Map(rows.value.map(row => [row.name, row]))
    result.rows.forEach(row => merged.set(row.name, row))
    rows.value = [...merged.values()]
    offset += result.rows.length
    hasMore.value = result.has_more
  } catch (e) {
    if (id !== requestId) return
    rows.value = []
    hasMore.value = false
    error.value = isRecordPermissionError(e)
      ? __('Call history is unavailable for this record.')
      : __('Unable to load call history.')
  } finally {
    if (id === requestId) loading.value = false
  }
}

function reload() {
  requestId++
  offset = 0
  rows.value = []
  hasMore.value = false
  loading.value = false
  error.value = ''
  load()
}

watch(() => [props.referenceDoctype, props.referenceName], reload, { immediate: true })
onBeforeUnmount(() => { requestId++ })
</script>
