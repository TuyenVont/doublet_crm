<template>
  <div class="flex min-h-0 flex-1 flex-col overflow-hidden p-5">
    <ErrorMessage v-if="error" class="mb-3" :message="error" />
    <div v-if="loading && !rows.length" class="p-8 text-center text-sm text-ink-gray-6">{{ __('Loading orders…') }}</div>
    <div v-else-if="!rows.length" class="p-8 text-center text-sm text-ink-gray-5">{{ __('No readable orders are linked to this Contact.') }}</div>
    <div v-else class="overflow-auto rounded border">
      <table class="w-full min-w-[720px] text-left text-sm">
        <thead class="bg-surface-gray-1"><tr><th class="p-3">{{ __('Order') }}</th><th>{{ __('Source') }}</th><th>{{ __('Date') }}</th><th>{{ __('CRM Status') }}</th><th>{{ __('Source Status') }}</th><th class="p-3 text-right">{{ __('Total') }}</th></tr></thead>
        <tbody><tr v-for="row in rows" :key="row.name" class="cursor-pointer border-t hover:bg-surface-gray-1" @click="router.push({ name: 'OrderDetail', params: { orderId: row.name } })"><td class="p-3"><button class="hover:underline">{{ row.name }}</button><div v-if="row.external_order_id" class="text-xs text-ink-gray-5">#{{ row.external_order_id }}</div></td><td>{{ row.order_source || __('Manual') }}</td><td>{{ row.order_date }}</td><td>{{ row.status }}</td><td>{{ row.source_order_status || '—' }}</td><td class="p-3 text-right">{{ money(row.total, row.currency) }}</td></tr></tbody>
      </table>
    </div>
    <div v-if="hasMore" class="p-3 text-center"><Button :label="__('Load more')" :loading="loading" @click="load(false)" /></div>
  </div>
</template>

<script setup>
import { onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Button, ErrorMessage, call } from 'frappe-ui'
import { message, money } from '@/utils/quotation'

const props = defineProps({ contact: { type: String, required: true } })
const router = useRouter()
const rows = ref([]), loading = ref(false), error = ref(''), hasMore = ref(false)
let version = 0
async function load(reset = false) {
  const request = ++version
  if (reset) rows.value = []
  loading.value = true; error.value = ''
  try {
    const data = await call('doublet_crm.doublet_crm.doctype.doublet_order.doublet_order.list_contact_orders', { contact: props.contact, limit_start: rows.value.length, limit_page_length: 20 })
    if (request !== version) return
    rows.value.push(...(data || [])); hasMore.value = data?.length === 20
  } catch (e) { if (request === version) error.value = message(e) }
  finally { if (request === version) loading.value = false }
}
watch(() => props.contact, () => load(true))
onMounted(() => load(true))
</script>
