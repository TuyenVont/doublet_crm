<template>
  <div
    v-if="open"
    class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-3 sm:p-4"
    role="dialog"
    aria-modal="true"
    aria-labelledby="segment-price-lists-modal-title"
    @click.self="!saving && (open = false)"
  >
    <div
      class="flex max-h-[90dvh] w-full max-w-lg flex-col overflow-hidden rounded-xl border border-gray-200 bg-white shadow-2xl"
      style="background-color: #ffffff;"
    >
      <div
        class="flex shrink-0 items-center justify-between gap-3 border-b border-gray-200 bg-white px-4 py-3.5 sm:px-5"
        style="background-color: #ffffff;"
      >
        <h3 id="segment-price-lists-modal-title" class="min-w-0 truncate text-base font-semibold text-gray-900">
          {{ __('Segment Price Lists') }}
        </h3>
        <button
          type="button"
          class="shrink-0 rounded-md p-1 text-gray-500 hover:bg-gray-100 hover:text-gray-900 disabled:opacity-50"
          :disabled="saving"
          :aria-label="__('Close')"
          @click="open = false"
        >
          ✕
        </button>
      </div>

      <form class="flex min-h-0 flex-1 flex-col" @submit.prevent="save">
        <div class="min-h-0 flex-1 space-y-4 overflow-y-auto p-4 sm:p-5">
          <ErrorMessage v-if="error" :message="error" />
          <p class="text-xs text-gray-600">
            {{ __('Configure default active Price Lists applied automatically to Retail and Wholesale customers when no Company or Contact Price List is assigned.') }}
          </p>

          <div v-if="loading" class="py-6 text-center text-sm text-gray-500">
            {{ __('Loading settings...') }}
          </div>

          <template v-else>
            <label class="block space-y-1.5 text-sm">
              <span class="font-medium text-gray-800">{{ __('Default Retail Price List') }}</span>
              <Link
                paged
                size="control"
                :value="retailPriceList"
                doctype="DoubleT Price List"
                :filters="{ is_active: 1 }"
                :disabled="saving || !canWrite"
                :placeholder="__('Select Price List')"
                @change="value => (retailPriceList = value || '')"
              />
            </label>

            <label class="block space-y-1.5 text-sm">
              <span class="font-medium text-gray-800">{{ __('Default Wholesale Price List') }}</span>
              <Link
                paged
                size="control"
                :value="wholesalePriceList"
                doctype="DoubleT Price List"
                :filters="{ is_active: 1 }"
                :disabled="saving || !canWrite"
                :placeholder="__('Select Price List')"
                @change="value => (wholesalePriceList = value || '')"
              />
            </label>
          </template>
        </div>

        <div
          class="flex shrink-0 items-center justify-end gap-2 border-t border-gray-200 bg-white px-4 py-3 sm:px-5"
          style="background-color: #ffffff;"
        >
          <Button
            type="button"
            variant="subtle"
            :label="__('Close')"
            :disabled="saving"
            @click="open = false"
          />
          <Button
            v-if="canWrite"
            type="submit"
            variant="solid"
            :label="__('Save')"
            :loading="saving"
            :disabled="loading"
          />
        </div>
      </form>
    </div>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { Button, ErrorMessage, call, toast } from 'frappe-ui'
import Link from '@/components/Controls/Link.vue'

const open = defineModel({ type: Boolean, default: false })
const emit = defineEmits(['saved'])

const loading = ref(false)
const saving = ref(false)
const error = ref('')
const canWrite = ref(false)
const retailPriceList = ref('')
const wholesalePriceList = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    const res = await call('doublet_crm.pricing.get_segment_price_list_settings')
    retailPriceList.value = res?.retail_price_list || ''
    wholesalePriceList.value = res?.wholesale_price_list || ''
    canWrite.value = Boolean(res?.can_write)
  } catch (e) {
    error.value = e?.messages?.[0] || e?.message || __('Unable to load segment Price List settings.')
  } finally {
    loading.value = false
  }
}

async function save() {
  if (saving.value || !canWrite.value) return
  saving.value = true
  error.value = ''
  try {
    await call('doublet_crm.pricing.update_segment_price_list_settings', {
      retail_price_list: retailPriceList.value || '',
      wholesale_price_list: wholesalePriceList.value || '',
    })
    toast.success(__('Segment Price Lists updated'))
    emit('saved')
    open.value = false
  } catch (e) {
    error.value = e?.messages?.[0] || e?.message || __('Unable to save segment Price List settings.')
  } finally {
    saving.value = false
  }
}

watch(open, (visible) => {
  if (visible) load()
})
</script>
