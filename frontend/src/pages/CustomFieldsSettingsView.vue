<template>
  <div class="flex h-full flex-col overflow-hidden bg-surface-white">
    <LayoutHeader>
      <template #left-header>
        <h1 class="text-lg-medium text-ink-gray-9">{{ __('Custom Fields') }}</h1>
      </template>

      <template #right-header>
        <div class="flex items-center gap-2">
          <Button
            v-if="canManage"
            variant="solid"
            icon-left="plus"
            :label="__('New Custom Field')"
            @click="openCreate"
          />
          <Button variant="subtle" icon="refresh-cw" :loading="loading" @click="loadFields" />
        </div>
      </template>
    </LayoutHeader>

    <div class="min-h-0 flex-1 overflow-y-auto bg-gray-50/70 p-4 sm:p-6">
      <div class="mx-auto max-w-5xl space-y-4">
        <div class="flex flex-wrap items-center gap-2 rounded-xl border border-outline-gray-2 bg-white p-3">
          <button
            v-for="dt in doctypes"
            :key="dt"
            type="button"
            class="rounded-lg px-3 py-1.5 text-sm font-medium transition-colors"
            :class="selectedDoctype === dt ? 'bg-surface-gray-9 text-white' : 'text-ink-gray-7 hover:bg-surface-gray-1'"
            @click="selectDoctype(dt)"
          >
            {{ __(dt) }}
          </button>
        </div>

        <div v-if="errorMessage" role="alert" class="rounded-xl border border-red-200 bg-white p-6 text-center">
          <h2 class="font-semibold text-ink-gray-9">{{ __('Unable to load Custom Fields') }}</h2>
          <p class="mt-1 text-sm text-ink-gray-6">{{ errorMessage }}</p>
        </div>

        <div v-else-if="!canManage && !loading" class="rounded-xl border border-outline-gray-2 bg-white p-6 text-center">
          <h2 class="font-semibold text-ink-gray-9">{{ __('Permission required') }}</h2>
          <p class="mt-1 text-sm text-ink-gray-5">{{ __('Only System Manager can configure Custom Fields.') }}</p>
        </div>

        <div v-else-if="loading" class="rounded-xl border border-outline-gray-2 bg-white p-10 text-center text-sm text-ink-gray-5">
          {{ __('Loading Custom Fields...') }}
        </div>

        <div v-else-if="!fields.length" class="rounded-xl border border-dashed border-outline-gray-3 bg-white px-5 py-12 text-center">
          <h2 class="font-semibold text-ink-gray-9">{{ __('No Custom Fields configured') }}</h2>
          <p class="mt-1 text-sm text-ink-gray-5">{{ __('Add custom business fields for this DocType without modifying core.') }}</p>
          <Button class="mt-4" variant="solid" icon-left="plus" :label="__('New Custom Field')" @click="openCreate" />
        </div>

        <section v-else class="overflow-hidden rounded-xl border border-outline-gray-2 bg-white">
          <div class="overflow-x-auto">
            <table class="min-w-full divide-y divide-outline-gray-1 text-sm">
              <thead class="bg-surface-gray-1 text-left text-xs font-medium text-ink-gray-6">
                <tr>
                  <th class="px-4 py-3">{{ __('Label') }}</th>
                  <th class="px-4 py-3">{{ __('Fieldname') }}</th>
                  <th class="px-4 py-3">{{ __('Type') }}</th>
                  <th class="px-4 py-3">{{ __('Perm Level') }}</th>
                  <th class="px-4 py-3">{{ __('Flags') }}</th>
                  <th class="px-4 py-3 text-right">{{ __('Actions') }}</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-outline-gray-1">
                <tr v-for="field in fields" :key="field.name" class="hover:bg-surface-gray-1/60">
                  <td class="px-4 py-3 font-medium text-ink-gray-9">{{ field.label }}</td>
                  <td class="px-4 py-3 font-mono text-xs text-ink-gray-6">{{ field.fieldname }}</td>
                  <td class="px-4 py-3 text-ink-gray-7">{{ field.fieldtype }}</td>
                  <td class="px-4 py-3 tabular-nums text-ink-gray-7">{{ field.permlevel }}</td>
                  <td class="px-4 py-3 text-xs text-ink-gray-6">
                    <span v-if="field.reqd" class="mr-2 rounded bg-amber-50 px-1.5 py-0.5 text-amber-800">{{ __('Mandatory') }}</span>
                    <span v-if="field.read_only" class="rounded bg-surface-gray-1 px-1.5 py-0.5 text-ink-gray-6">{{ __('Read Only') }}</span>
                  </td>
                  <td class="px-4 py-3 text-right">
                    <div class="inline-flex items-center gap-1.5">
                      <Button size="sm" variant="subtle" icon="edit-2" :aria-label="__('Edit')" @click="openEdit(field)" />
                      <Button size="sm" variant="subtle" theme="red" icon="trash-2" :aria-label="__('Delete')" @click="confirmDelete(field)" />
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </div>

    <CustomFieldModal
      v-model="modalOpen"
      :field="editingField"
      :default-doctype="selectedDoctype"
      @saved="loadFields"
    />

    <Dialog v-model="deleteOpen" :options="{ size: 'sm' }">
      <template #body-title>
        <h3 class="text-base font-semibold text-ink-gray-9">{{ __('Delete Custom Field') }}</h3>
      </template>
      <template #body-content>
        <p class="text-sm text-ink-gray-7">
          {{ __('Are you sure you want to delete this Custom Field?') }}
        </p>
      </template>
      <template #actions>
        <div class="flex w-full justify-end gap-2">
          <Button variant="subtle" :label="__('Cancel')" :disabled="deleting" @click="deleteOpen = false" />
          <Button variant="solid" theme="red" :label="__('Delete')" :loading="deleting" @click="executeDelete" />
        </div>
      </template>
    </Dialog>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { Button, Dialog, call } from 'frappe-ui'
import LayoutHeader from '@/components/LayoutHeader.vue'
import CustomFieldModal from '@/components/Settings/CustomFieldModal.vue'
import { CUSTOM_FIELD_DOCTYPES } from '@/utils/customFields'

const doctypes = CUSTOM_FIELD_DOCTYPES
const selectedDoctype = ref(doctypes[0])
const fields = ref([])
const canManage = ref(false)
const loading = ref(false)
const errorMessage = ref('')

const modalOpen = ref(false)
const editingField = ref(null)
const deleteOpen = ref(false)
const deletingField = ref(null)
const deleting = ref(false)

function selectDoctype(dt) {
  selectedDoctype.value = dt
  loadFields()
}

async function loadFields() {
  loading.value = true
  errorMessage.value = ''
  try {
    const res = await call('doublet_crm.api.custom_fields.get_custom_fields_schema', {
      doctype: selectedDoctype.value,
      include_restricted: 1,
    })
    fields.value = res?.fields || []
    canManage.value = Boolean(res?.can_manage_schema)
  } catch (err) {
    errorMessage.value = err?.messages?.[0] || err?.message || __('Unable to load Custom Fields.')
  } finally {
    loading.value = false
  }
}

function openCreate() {
  editingField.value = null
  modalOpen.value = true
}

function openEdit(field) {
  editingField.value = field
  modalOpen.value = true
}

function confirmDelete(field) {
  deletingField.value = field
  deleteOpen.value = true
}

async function executeDelete() {
  if (!deletingField.value) return
  deleting.value = true
  try {
    await call('doublet_crm.api.custom_fields.delete_custom_field', {
      name: deletingField.value.name,
    })
    deleteOpen.value = false
    deletingField.value = null
    await loadFields()
  } catch (err) {
    errorMessage.value = err?.messages?.[0] || err?.message || __('Unable to delete Custom Field.')
  } finally {
    deleting.value = false
  }
}

onMounted(loadFields)
</script>
