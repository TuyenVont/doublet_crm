<template>
  <details open class="border-b">
    <summary
      class="flex cursor-pointer items-center justify-between px-5 py-4 text-sm font-semibold text-ink-gray-9"
    >
      <div class="flex items-center gap-2">
        <span>{{ __('Contact Roles') }}</span>
        <span
          v-if="!loading && !loadError"
          class="inline-flex items-center rounded-full bg-surface-gray-2 px-2 py-0.5 text-[11px] font-medium tabular-nums text-ink-gray-7"
        >
          {{ contacts.length }}
        </span>
      </div>

      <button
        v-if="canWrite && !loadError"
        type="button"
        class="rounded-md px-2 py-1 text-xs font-normal text-ink-gray-6 hover:bg-surface-gray-2 hover:text-ink-gray-9"
        @click.prevent.stop="startEdit"
      >
        {{ editing ? __('Editing') : __('Edit') }}
      </button>
    </summary>

    <!-- LOADING -->
    <div v-if="loading" class="space-y-2 px-5 pb-5">
      <div class="h-12 animate-pulse rounded-lg bg-surface-gray-2" />
      <div class="h-12 animate-pulse rounded-lg bg-surface-gray-2" />
    </div>

    <!-- LOAD ERROR -->
    <div v-else-if="loadError" class="space-y-2 px-5 pb-5">
      <div class="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
        {{ loadError }}
      </div>
      <Button
        v-if="!isPermissionError"
        variant="subtle"
        size="sm"
        @click="fetchDealContacts"
      >
        {{ __('Retry') }}
      </Button>
    </div>

    <!-- VIEW -->
    <div v-else-if="!editing" class="space-y-2.5 px-5 pb-5">
      <div v-if="!contacts.length" class="text-xs text-ink-gray-5">
        {{ __('No contact roles assigned yet.') }}
      </div>

      <div
        v-for="(row, idx) in contacts"
        :key="row.name || `${row.contact}-${row.role}-${idx}`"
        class="min-w-0 space-y-1.5 rounded-lg border border-outline-gray-1 bg-gray-50/70 p-3"
      >
        <div class="flex flex-wrap items-start justify-between gap-2">
          <button
            v-if="!row.restricted"
            type="button"
            class="min-w-0 truncate text-left text-sm font-medium text-ink-gray-9 hover:text-blue-700 hover:underline"
            :title="row.contact_name || row.contact"
            @click="openContact(row.contact)"
          >
            {{ row.contact_name || row.contact }}
          </button>
          <span v-else class="text-xs italic text-ink-gray-5">
            {{ __('Restricted Contact') }}
          </span>

          <div class="flex flex-wrap items-center gap-1">
            <span
              class="inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-medium"
              :class="roleBadgeClass(row.role)"
            >
              {{ __(row.role) }}
            </span>
            <span
              v-if="row.is_primary"
              class="inline-flex items-center rounded-full border border-blue-200 bg-blue-50 px-2 py-0.5 text-[11px] font-medium text-blue-700"
            >
              {{ __('Primary') }}
            </span>
          </div>
        </div>

        <div
          v-if="!row.restricted && (row.job_title || row.phone || row.email)"
          class="flex flex-wrap items-center gap-x-2 gap-y-0.5 text-xs text-ink-gray-6"
        >
          <span v-if="row.job_title">{{ row.job_title }}</span>
          <span v-if="row.phone" class="tabular-nums">{{ row.phone }}</span>
          <span v-if="row.email" class="truncate">{{ row.email }}</span>
        </div>

        <p v-if="row.notes" class="break-words text-xs text-ink-gray-6">
          {{ row.notes }}
        </p>
      </div>
    </div>

    <!-- EDIT -->
    <div v-else class="space-y-3 px-5 pb-5">
      <div
        v-for="(row, idx) in draftRows"
        :key="row._key"
        class="space-y-2.5 rounded-lg border border-outline-gray-2 bg-gray-50/50 p-3"
      >
        <div class="flex items-center justify-between gap-2">
          <span class="text-xs font-medium text-ink-gray-6">
            {{ __('Contact') }} #{{ idx + 1 }}
          </span>
          <button
            type="button"
            class="rounded p-1 text-ink-gray-5 hover:bg-red-50 hover:text-red-600"
            :aria-label="__('Remove contact role')"
            :title="__('Remove contact role')"
            @click="removeRow(idx)"
          >
            <FeatherIcon name="trash-2" class="size-3.5" />
          </button>
        </div>

        <div class="space-y-1">
          <span class="block text-xs text-ink-gray-5">{{ __('Contact') }} *</span>
          <Link
            paged
            size="control"
            :value="row.contact"
            doctype="DoubleT Contact"
            :filters="contactFilters"
            :selected-label="row.contact_name"
            :placeholder="__('Select Contact')"
            @change="(val) => onRowContactChange(idx, val)"
          />
        </div>

        <div class="grid grid-cols-1 gap-2 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-end">
          <label class="block space-y-1">
            <span class="block text-xs text-ink-gray-5">{{ __('Role') }} *</span>
            <select
              v-model="row.role"
              class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white text-sm text-ink-gray-9 focus:border-outline-gray-4 focus:outline-none"
            >
              <option value="" disabled>{{ __('Select Role') }}</option>
              <option v-for="r in roleOptions" :key="r" :value="r">
                {{ __(r) }}
              </option>
            </select>
          </label>

          <label class="inline-flex h-9 cursor-pointer items-center gap-2 rounded-md border border-outline-gray-2 bg-surface-white px-3 text-xs text-ink-gray-8">
            <input
              type="checkbox"
              :checked="Boolean(row.is_primary)"
              class="size-3.5 rounded border-gray-300 text-gray-900 focus:ring-0"
              @change="togglePrimary(idx)"
            />
            <span>{{ __('Primary') }}</span>
          </label>
        </div>

        <label class="block space-y-1">
          <span class="block text-xs text-ink-gray-5">{{ __('Notes') }}</span>
          <input
            v-model="row.notes"
            type="text"
            maxlength="240"
            :placeholder="__('Optional role notes')"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm focus:border-outline-gray-4 focus:outline-none"
          />
        </label>
      </div>

      <Button variant="subtle" size="sm" icon-left="plus" @click="addRow">
        {{ __('Add Contact Role') }}
      </Button>

      <p v-if="saveError" class="rounded-md bg-red-50 px-3 py-2 text-xs text-red-600">
        {{ saveError }}
      </p>

      <div class="flex justify-end gap-2 pt-1">
        <Button variant="outline" size="sm" :disabled="saving" @click="cancelEdit">
          {{ __('Cancel') }}
        </Button>
        <Button variant="solid" size="sm" :loading="saving" :disabled="saving" @click="saveContacts">
          {{ saving ? __('Saving...') : __('Save') }}
        </Button>
      </div>
    </div>
  </details>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Button, FeatherIcon, call, toast } from 'frappe-ui'

import Link from '@/components/Controls/Link.vue'
import {
  DEAL_CONTACT_ROLES,
  ROLE_BADGE_CLASSES,
  formatDealContactPayload,
  normalizeDealContactRows,
  setSinglePrimary,
  validateDealContactRows,
} from '@/utils/dealContacts'
import { isRecordPermissionError, recordErrorState, recordErrorText } from '@/utils/recordErrors'

const props = defineProps({
  deal: {
    type: Object,
    required: true,
  },
})

const emit = defineEmits(['saved'])
const router = useRouter()

const loading = ref(false)
const loadError = ref('')
const isPermissionError = ref(false)
const canWrite = ref(false)
const contacts = ref([])
const roleOptions = ref([...DEAL_CONTACT_ROLES])

const editing = ref(false)
const saving = ref(false)
const saveError = ref('')
const draftRows = ref([])

let rowKeySeq = 0
function nextRowKey() {
  rowKeySeq += 1
  return `dc-${rowKeySeq}`
}

const contactFilters = computed(() => {
  if (props.deal?.deal_type === 'COMPANY' && props.deal?.company) {
    return { company: props.deal.company }
  }
  return {}
})

function roleBadgeClass(role) {
  return ROLE_BADGE_CLASSES[role] || ROLE_BADGE_CLASSES.Other
}

function openContact(contactId) {
  if (!contactId) return
  router.push({ name: 'ContactDetail', params: { contactId } })
}

async function fetchDealContacts() {
  if (!props.deal?.name) return
  loading.value = true
  loadError.value = ''
  isPermissionError.value = false
  try {
    const res = await call('doublet_crm.api.deal_contacts.get_deal_contacts', {
      deal: props.deal.name,
    })
    contacts.value = normalizeDealContactRows(res?.contacts || [])
    canWrite.value = Boolean(res?.can_write)
    if (Array.isArray(res?.roles) && res.roles.length) {
      roleOptions.value = res.roles
    }
  } catch (err) {
    const formatted = recordErrorState(err, __('Contact Roles'))
    loadError.value = formatted.message
    isPermissionError.value = formatted.permission
  } finally {
    loading.value = false
  }
}

function startEdit() {
  if (!canWrite.value) return
  saveError.value = ''
  draftRows.value = contacts.value.map((row) => ({
    ...row,
    _key: nextRowKey(),
  }))
  if (!draftRows.value.length) {
    addRow()
  }
  editing.value = true
}

function cancelEdit() {
  editing.value = false
  saveError.value = ''
  draftRows.value = []
}

function addRow() {
  draftRows.value.push({
    _key: nextRowKey(),
    contact: '',
    contact_name: '',
    role: 'Decision Maker',
    is_primary: 0,
    notes: '',
  })
}

function removeRow(idx) {
  draftRows.value.splice(idx, 1)
}

function togglePrimary(idx) {
  draftRows.value = setSinglePrimary(draftRows.value, idx).map((row, i) => ({
    ...row,
    _key: draftRows.value[i]._key,
  }))
}

function onRowContactChange(idx, val) {
  const row = draftRows.value[idx]
  if (!row) return
  row.contact = val || ''
  row.contact_name = ''
}

async function saveContacts() {
  saveError.value = ''
  const check = validateDealContactRows(draftRows.value, {
    roles: roleOptions.value,
    t: (msg) => __(msg),
  })
  if (!check.valid) {
    saveError.value = check.error
    return
  }

  saving.value = true
  try {
    const payload = formatDealContactPayload(draftRows.value)
    const res = await call('doublet_crm.api.deal_contacts.save_deal_contacts', {
      deal: props.deal.name,
      contacts: payload,
    })
    contacts.value = normalizeDealContactRows(res?.contacts || [])
    canWrite.value = Boolean(res?.can_write)
    editing.value = false
    toast.success(__('Contact roles updated'))
    emit('saved', res)
  } catch (err) {
    saveError.value = isRecordPermissionError(err)
      ? __('You do not have permission to access Deal Contacts.')
      : recordErrorText(err) || __('Failed to save contact roles.')
  } finally {
    saving.value = false
  }
}

watch(
  () => [props.deal?.name, props.deal?.company, props.deal?.deal_type],
  () => {
    editing.value = false
    fetchDealContacts()
  }
)

onMounted(fetchDealContacts)
</script>
