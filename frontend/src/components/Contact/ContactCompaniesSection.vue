<template>
  <details open class="border-b">
    <summary class="flex cursor-pointer items-center justify-between px-5 py-4 text-sm font-semibold text-ink-gray-9">
      <span class="flex items-center gap-2">
        <span>{{ __('Companies') }}</span>
        <span class="rounded-full bg-surface-gray-2 px-2 py-0.5 text-xs font-normal text-ink-gray-6">
          {{ rows.length }}
        </span>
      </span>

      <button
        v-if="canWrite"
        type="button"
        class="rounded-md px-2 py-1 text-xs font-normal text-blue-600 hover:bg-surface-gray-2"
        @click.prevent.stop="openAdd"
      >
        {{ __('Add Company') }}
      </button>
    </summary>

    <div class="space-y-3 px-5 pb-5">
      <div v-if="loading" class="text-xs text-ink-gray-5">{{ __('Loading companies...') }}</div>
      <div v-else-if="error" class="flex items-center justify-between gap-2 text-xs text-red-700">
        <span>{{ error }}</span>
        <button type="button" class="text-blue-600 hover:underline" @click="load">{{ __('Retry') }}</button>
      </div>
      <div v-else-if="!rows.length" class="text-sm text-ink-gray-5">{{ __('No Companies linked yet.') }}</div>

      <div v-else class="space-y-2">
        <div
          v-for="(row, idx) in rows"
          :key="row.company || idx"
          class="rounded-lg border border-outline-gray-2 bg-white p-3"
        >
          <div class="flex items-start justify-between gap-2">
            <div class="min-w-0 flex-1">
              <button
                v-if="!row.restricted"
                type="button"
                class="block max-w-full truncate text-left text-sm font-medium text-blue-600 hover:underline"
                @click="openCompany(row.company)"
              >
                {{ row.company_name || row.company }}
              </button>
              <span v-else class="block text-sm text-ink-gray-5">{{ __('Restricted Company') }}</span>

              <div class="mt-1 flex flex-wrap items-center gap-1.5">
                <span
                  v-if="row.is_primary"
                  class="inline-flex rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[11px] font-medium text-emerald-800"
                >
                  {{ __('Primary') }}
                </span>
                <span
                  v-if="!row.is_active"
                  class="inline-flex rounded-full border border-outline-gray-2 bg-surface-gray-1 px-2 py-0.5 text-[11px] font-medium text-ink-gray-6"
                >
                  {{ __('Inactive') }}
                </span>
                <span v-if="row.role_title" class="text-xs text-ink-gray-6">{{ row.role_title }}</span>
              </div>
            </div>

            <div v-if="canWrite && !row.restricted" class="flex shrink-0 items-center gap-1">
              <button
                v-if="!row.is_primary && row.is_active"
                type="button"
                class="rounded px-1.5 py-0.5 text-xs text-blue-600 hover:bg-surface-gray-1"
                @click="setPrimary(idx)"
              >
                {{ __('Set Primary') }}
              </button>
              <button
                type="button"
                class="rounded px-1.5 py-0.5 text-xs text-ink-gray-6 hover:bg-surface-gray-1"
                @click="toggleActive(idx)"
              >
                {{ row.is_active ? __('Deactivate') : __('Activate') }}
              </button>
              <button
                type="button"
                class="rounded px-1.5 py-0.5 text-xs text-red-600 hover:bg-red-50"
                :aria-label="__('Remove')"
                @click="removeRow(idx)"
              >
                ×
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <Dialog v-model="addOpen" :options="{ size: 'md' }">
      <template #body-title>
        <h3 class="text-base font-semibold text-ink-gray-9">{{ __('Add Company Link') }}</h3>
      </template>
      <template #body-content>
        <div class="space-y-4 bg-white">
          <div v-if="modalError" role="alert" class="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
            {{ modalError }}
          </div>
          <div class="space-y-1">
            <span class="text-sm font-medium text-ink-gray-8">{{ __('Company') }} *</span>
            <Link
              paged
              size="control"
              doctype="DoubleT Company"
              :value="draft.company"
              :placeholder="__('Select Company')"
              @change="(val) => (draft.company = val || '')"
            />
          </div>
          <label class="block space-y-1">
            <span class="text-sm font-medium text-ink-gray-8">{{ __('Job Title / Role') }}</span>
            <input
              v-model="draft.role_title"
              type="text"
              class="h-9 w-full rounded-md border border-outline-gray-2 px-3 text-sm"
              :placeholder="__('e.g. Director, Purchasing')"
            />
          </label>
          <label class="flex items-center gap-2">
            <input v-model="draft.is_primary" type="checkbox" class="size-4 rounded border-outline-gray-3" />
            <span class="text-sm text-ink-gray-8">{{ __('Set as Primary Company') }}</span>
          </label>
        </div>
      </template>
      <template #actions>
        <div class="flex w-full justify-end gap-2">
          <Button variant="subtle" :label="__('Cancel')" :disabled="saving" @click="addOpen = false" />
          <Button variant="solid" :label="__('Save')" :loading="saving" @click="saveNewCompany" />
        </div>
      </template>
    </Dialog>
  </details>
</template>

<script setup>
import { reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Button, Dialog, call } from 'frappe-ui'
import Link from '@/components/Controls/Link.vue'
import { normalizeContactCompaniesPayload, validateContactCompanies } from '@/utils/contactCompanies'

const props = defineProps({
  contact: { type: Object, required: true },
})

const emit = defineEmits(['updated'])
const router = useRouter()

const rows = ref([])
const canWrite = ref(false)
const loading = ref(false)
const saving = ref(false)
const error = ref('')

const addOpen = ref(false)
const modalError = ref('')
const draft = reactive({
  company: '',
  role_title: '',
  is_primary: false,
})

async function load() {
  if (!props.contact?.name) return
  loading.value = true
  error.value = ''
  try {
    const res = await call('doublet_crm.api.contact_companies.get_contact_companies', {
      contact: props.contact.name,
    })
    rows.value = res?.companies || []
    canWrite.value = Boolean(res?.can_write)
  } catch (err) {
    error.value = err?.messages?.[0] || err?.message || __('Unable to load Companies.')
  } finally {
    loading.value = false
  }
}

watch(
  () => props.contact?.name,
  () => {
    load()
  },
  { immediate: true }
)

function openCompany(companyName) {
  if (!companyName) return
  router.push({ name: 'CompanyDetail', params: { companyId: companyName } })
}

function openAdd() {
  draft.company = ''
  draft.role_title = ''
  draft.is_primary = rows.value.length === 0
  modalError.value = ''
  addOpen.value = true
}

async function persistRows(nextRows) {
  const errMsg = validateContactCompanies(nextRows)
  if (errMsg) {
    error.value = __(errMsg)
    return false
  }
  saving.value = true
  error.value = ''
  try {
    const res = await call('doublet_crm.api.contact_companies.save_contact_companies', {
      contact: props.contact.name,
      companies: normalizeContactCompaniesPayload(nextRows),
    })
    rows.value = res?.companies || []
    canWrite.value = Boolean(res?.can_write)
    emit('updated', res)
    return true
  } catch (err) {
    const msg = err?.messages?.[0] || err?.message || __('Unable to update Companies.')
    error.value = msg
    modalError.value = msg
    return false
  } finally {
    saving.value = false
  }
}

async function saveNewCompany() {
  modalError.value = ''
  if (!draft.company) {
    modalError.value = __('Please select a Company.')
    return
  }
  const nextRows = rows.value.map((r) => ({
    ...r,
    is_primary: draft.is_primary ? 0 : r.is_primary,
  }))
  nextRows.push({
    company: draft.company,
    role_title: draft.role_title,
    is_primary: draft.is_primary ? 1 : 0,
    is_active: 1,
    notes: '',
  })
  const ok = await persistRows(nextRows)
  if (ok) {
    addOpen.value = false
  }
}

async function setPrimary(idx) {
  const nextRows = rows.value.map((r, i) => ({
    ...r,
    is_primary: i === idx ? 1 : 0,
    is_active: i === idx ? 1 : r.is_active,
  }))
  await persistRows(nextRows)
}

async function toggleActive(idx) {
  const target = rows.value[idx]
  if (!target) return
  const nextActive = target.is_active ? 0 : 1
  const nextRows = rows.value.map((r, i) => {
    if (i !== idx) return r
    return {
      ...r,
      is_active: nextActive,
      is_primary: nextActive ? r.is_primary : 0,
    }
  })
  await persistRows(nextRows)
}

async function removeRow(idx) {
  const nextRows = rows.value.filter((_, i) => i !== idx)
  await persistRows(nextRows)
}
</script>
