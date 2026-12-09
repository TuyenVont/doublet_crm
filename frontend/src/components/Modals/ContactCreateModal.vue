<template>
  <Dialog v-model:open="show" :title="__('Create Contact')" size="2xl">
    <template #default>
      <div class="grid grid-cols-1 gap-4 md:grid-cols-2">
        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('First Name') }} *</span>
          <input
            v-model="form.first_name"
            type="text"
            maxlength="140"
            :placeholder="__('First Name')"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Last Name') }}</span>
          <input
            v-model="form.last_name"
            type="text"
            maxlength="140"
            :placeholder="__('Last Name')"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Email') }}</span>
          <input
            v-model="form.email"
            type="email"
            :placeholder="__('Email')"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none"
            @input="duplicates = []"
          />
        </label>

        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Phone') }}</span>
          <input
            v-model="form.phone"
            type="text"
            :placeholder="__('Phone')"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none"
            @input="duplicates = []"
          />
        </label>

        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Birthday') }}</span>
          <input
            v-model="form.birthday"
            type="date"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm tabular-nums leading-normal focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Job Title') }}</span>
          <input
            v-model="form.job_title"
            type="text"
            maxlength="140"
            :placeholder="__('Job Title')"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <div class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Company') }}</span>
          <Link
            paged
            size="control"
            :value="form.company"
            doctype="DoubleT Company"
            :placeholder="__('Select Company')"
            @change="value => (form.company = value || '')"
          />
        </div>

        <div class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Source') }}</span>
          <Link
            size="control"
            :value="form.source"
            doctype="DoubleT Lead Source"
            :placeholder="__('Select Source')"
            @change="value => (form.source = value || '')"
          />
        </div>

        <div class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Primary Owner') }}</span>
          <Link
            paged
            size="control"
            :value="form.contact_owner"
            doctype="User"
            query="doublet_crm.api.contact_owner_query"
            :hide-me="true"
            :placeholder="__('Select Primary Owner')"
            @change="value => (form.contact_owner = value || '')"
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
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Notes') }}</span>
          <textarea
            v-model="form.notes"
            rows="3"
            :placeholder="__('Add internal notes about this contact...')"
            class="w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 py-2 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <div
          v-if="duplicates.length"
          class="md:col-span-2 rounded-xl border border-orange-200 bg-orange-50 p-4"
        >
          <div class="font-medium text-orange-900">{{ __('Possible duplicate contact found') }}</div>
          <div class="mt-1 text-sm text-orange-800">
            {{ __('A contact with the same email or phone already exists. Review it before creating another record.') }}
          </div>
          <div class="mt-3 space-y-2">
            <div
              v-for="item in duplicates"
              :key="item.name"
              class="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-orange-200 bg-white px-3 py-2"
            >
              <div class="min-w-0">
                <div class="font-medium text-ink-gray-9">{{ [item.first_name, item.last_name].filter(Boolean).join(' ') || item.name }}</div>
                <div class="text-xs text-ink-gray-5">{{ [item.email, item.phone].filter(Boolean).join(' · ') || item.name }}</div>
              </div>
              <Button variant="subtle" :label="__('Open existing')" @click="openDuplicate(item.name)" />
            </div>
          </div>
        </div>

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
          v-if="duplicates.length"
          variant="solid"
          class="active:scale-[0.98] transition-transform duration-150"
          :label="__('Create Anyway')"
          :loading="saving"
          @click="save(true)"
        />
        <Button
          v-else
          variant="solid"
          class="active:scale-[0.98] transition-transform duration-150"
          :label="__('Create Contact')"
          :loading="saving"
          @click="save(false)"
        />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Button, Dialog, ErrorMessage, call, toast } from 'frappe-ui'
import Link from '@/components/Controls/Link.vue'

const show = defineModel({ type: Boolean, default: false })
const emit = defineEmits(['created'])
const router = useRouter()

const saving = ref(false)
const error = ref('')
const duplicates = ref([])

const fields = ['first_name', 'last_name', 'email', 'phone', 'birthday', 'job_title', 'source', 'contact_owner', 'company', 'price_list', 'notes']
const form = reactive(Object.fromEntries(fields.map(field => [field, ''])))

function resetForm() {
  for (const field of fields) form[field] = ''
  error.value = ''
  duplicates.value = []
}

function apiError(e) {
  return e?.messages?.join?.('; ') || e?.message || __('Unable to save Contact.')
}

function openDuplicate(name) {
  show.value = false
  router.push({ name: 'ContactDetail', params: { contactId: name } })
}

async function checkDuplicates() {
  const clauses = []
  if (form.email?.trim()) clauses.push(['email', '=', form.email.trim()])
  if (form.phone?.trim()) clauses.push(['phone', '=', form.phone.trim()])
  if (!clauses.length) return []

  const found = []
  for (const clause of clauses) {
    try {
      const rows = await call('frappe.client.get_list', {
        doctype: 'DoubleT Contact',
        filters: [clause],
        fields: ['name', 'first_name', 'last_name', 'email', 'phone', 'company'],
        limit_page_length: 20,
      })
      for (const row of rows || []) {
        if (!found.some(item => item.name === row.name)) found.push(row)
      }
    } catch { /* Duplicate probe failure should not block validated creation. */ }
  }
  return found
}

async function save(force = false) {
  if (saving.value) return
  if (!form.first_name?.trim()) {
    error.value = __('First Name is required.')
    return
  }
  error.value = ''
  saving.value = true
  try {
    if (!force) {
      const matches = await checkDuplicates()
      if (matches.length) {
        duplicates.value = matches
        saving.value = false
        return
      }
    }
    const payload = { doctype: 'DoubleT Contact' }
    for (const field of fields) payload[field] = form[field] ? String(form[field]).trim() : null
    const doc = await call('frappe.client.insert', { doc: payload })
    toast.success(__('Contact created'))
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
