<template>
  <Dialog v-model:open="show" :title="__('Create Company')" size="2xl">
    <template #default>
      <div class="grid grid-cols-1 gap-4 md:grid-cols-2">
        <label class="space-y-1 md:col-span-2">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Company Name') }} *</span>
          <input
            v-model="form.company_name"
            type="text"
            maxlength="140"
            :placeholder="__('Company Name')"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Tax ID') }}</span>
          <input
            v-model="form.tax_id"
            type="text"
            maxlength="140"
            :placeholder="__('Tax ID')"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm tabular-nums leading-normal focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Phone') }}</span>
          <input
            v-model="form.phone"
            type="text"
            :placeholder="__('Phone')"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm tabular-nums leading-normal focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Email') }}</span>
          <input
            v-model="form.email"
            type="email"
            :placeholder="__('Email')"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Website') }}</span>
          <input
            v-model="form.website"
            type="url"
            placeholder="https://"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Industry') }}</span>
          <input
            v-model="form.industry"
            type="text"
            maxlength="140"
            :placeholder="__('Industry')"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Size') }}</span>
          <input
            v-model="form.size"
            type="text"
            maxlength="140"
            :placeholder="__('Size')"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <div class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Company Owner') }}</span>
          <Link
            paged
            size="control"
            :value="form.company_owner"
            doctype="User"
            :placeholder="__('Select Company Owner')"
            @change="value => (form.company_owner = value || '')"
          />
        </div>

        <div class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Price List') }}</span>
          <Link
            paged
            size="control"
            :value="form.price_list"
            doctype="DoubleT Price List"
            :filters="{ is_active: 1 }"
            :placeholder="__('Select Price List')"
            @change="value => (form.price_list = value || '')"
          />
        </div>

        <label class="space-y-1 md:col-span-2">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Address') }}</span>
          <textarea
            v-model="form.address"
            rows="3"
            :placeholder="__('Street, city, province/state, country...')"
            class="w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 py-2 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <ErrorMessage v-if="error" class="md:col-span-2" :message="error" />
      </div>
    </template>

    <template #actions>
      <div class="flex justify-end gap-2">
        <Button
          class="active:scale-[0.98] transition-transform duration-150"
          :label="__('Cancel')"
          :disabled="saving"
          @click="show = false"
        />
        <Button
          variant="solid"
          class="active:scale-[0.98] transition-transform duration-150"
          :label="__('Create Company')"
          :loading="saving"
          @click="save"
        />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { reactive, ref, watch } from 'vue'
import { Button, Dialog, ErrorMessage, call, toast } from 'frappe-ui'
import Link from '@/components/Controls/Link.vue'

const show = defineModel({ type: Boolean, default: false })
const emit = defineEmits(['created'])

const saving = ref(false)
const error = ref('')

const fields = ['company_name', 'tax_id', 'phone', 'email', 'website', 'industry', 'size', 'company_owner', 'price_list', 'address']
const form = reactive(Object.fromEntries(fields.map(field => [field, ''])))

function resetForm() {
  for (const field of fields) form[field] = ''
  error.value = ''
}

function apiError(e) {
  return e?.messages?.join?.('; ') || e?.message || __('Unable to save Company.')
}

async function save() {
  if (saving.value) return
  if (!form.company_name?.trim()) {
    error.value = __('Company Name is required.')
    return
  }
  error.value = ''
  saving.value = true
  try {
    const payload = { doctype: 'DoubleT Company' }
    for (const field of fields) payload[field] = form[field] ? String(form[field]).trim() : null
    const doc = await call('frappe.client.insert', { doc: payload })
    toast.success(__('Company created'))
    show.value = false
    emit('created', doc)
  } catch (e) {
    error.value = apiError(e)
  } finally {
    saving.value = false
  }
}

watch(show, (open) => {
  if (open) resetForm()
})
</script>
