<template>
  <details v-if="fields.length || loading" open class="border-b">
    <summary class="flex cursor-pointer items-center justify-between px-5 py-4 text-sm font-semibold text-ink-gray-9">
      <span>{{ __('Custom Fields') }}</span>

      <button
        v-if="hasWritableFields"
        type="button"
        class="rounded-md px-2 py-1 text-xs font-normal text-ink-gray-6 hover:bg-surface-gray-2 hover:text-ink-gray-9"
        @click.prevent.stop="toggleEdit"
      >
        {{ editing ? __('Cancel') : __('Edit') }}
      </button>
    </summary>

    <div class="space-y-3 px-5 pb-5">
      <div v-if="loading" class="text-xs text-ink-gray-5">{{ __('Loading Custom Fields...') }}</div>
      <div v-else-if="error" class="text-xs text-red-700">{{ error }}</div>

      <template v-else-if="!editing">
        <div v-for="f in fields" :key="f.fieldname" class="flex items-start justify-between gap-3 text-sm">
          <span class="text-xs text-ink-gray-5">{{ f.label }}</span>
          <span class="break-words text-right text-ink-gray-9">
            {{ formatValue(f, values[f.fieldname]) }}
          </span>
        </div>
      </template>

      <form v-else class="space-y-3" @submit.prevent="save">
        <div v-for="f in fields" :key="f.fieldname" class="space-y-1">
          <span class="block text-xs font-medium text-ink-gray-6">
            {{ f.label }}<span v-if="f.reqd"> *</span>
          </span>

          <input
            v-if="f.fieldtype === 'Check'"
            v-model="draft[f.fieldname]"
            type="checkbox"
            :disabled="!f.can_write"
            class="size-4 rounded border-outline-gray-3"
          />

          <select
            v-else-if="f.fieldtype === 'Select'"
            v-model="draft[f.fieldname]"
            :disabled="!f.can_write"
            class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm disabled:bg-surface-gray-1"
          >
            <option value="">{{ __('Select') }}</option>
            <option v-for="opt in parseSelectOptions(f.options)" :key="opt" :value="opt">{{ __(opt) }}</option>
          </select>

          <textarea
            v-else-if="f.fieldtype === 'Small Text'"
            v-model="draft[f.fieldname]"
            :disabled="!f.can_write"
            rows="2"
            class="w-full rounded-md border border-outline-gray-2 p-2 text-sm disabled:bg-surface-gray-1"
          />

          <input
            v-else
            v-model="draft[f.fieldname]"
            :type="inputType(f.fieldtype)"
            :step="f.fieldtype === 'Int' ? '1' : 'any'"
            :disabled="!f.can_write"
            class="h-9 w-full rounded-md border border-outline-gray-2 px-2.5 text-sm disabled:bg-surface-gray-1"
          />
        </div>

        <div class="flex justify-end gap-2 pt-1">
          <Button size="sm" variant="subtle" :label="__('Cancel')" :disabled="saving" @click="editing = false" />
          <Button size="sm" variant="solid" :label="__('Save')" :loading="saving" @click="save" />
        </div>
      </form>
    </div>
  </details>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { Button, call } from 'frappe-ui'
import { parseSelectOptions } from '@/utils/customFields'

const props = defineProps({
  doctype: { type: String, required: true },
  docname: { type: String, required: true },
})

const fields = ref([])
const values = ref({})
const draft = reactive({})
const loading = ref(false)
const saving = ref(false)
const editing = ref(false)
const error = ref('')

const hasWritableFields = computed(() => fields.value.some((f) => f.can_write))

function inputType(ft) {
  if (ft === 'Int' || ft === 'Float' || ft === 'Currency') return 'number'
  if (ft === 'Date') return 'date'
  if (ft === 'Datetime') return 'datetime-local'
  return 'text'
}

function formatValue(f, val) {
  if (f.fieldtype === 'Check') return val ? __('Yes') : __('No')
  if (val === null || val === undefined || val === '') return '-'
  return String(val)
}

async function load() {
  if (!props.doctype || !props.docname) return
  loading.value = true
  error.value = ''
  try {
    const res = await call('doublet_crm.api.custom_fields.get_record_custom_fields', {
      doctype: props.doctype,
      docname: props.docname,
    })
    fields.value = res?.fields || []
    values.value = res?.values || {}
  } catch (err) {
    error.value = err?.messages?.[0] || err?.message || __('Unable to load Custom Fields.')
  } finally {
    loading.value = false
  }
}

watch(
  () => [props.doctype, props.docname],
  () => {
    editing.value = false
    load()
  },
  { immediate: true }
)

function toggleEdit() {
  if (editing.value) {
    editing.value = false
    return
  }
  for (const f of fields.value) {
    const val = values.value[f.fieldname]
    draft[f.fieldname] = f.fieldtype === 'Check' ? Boolean(val) : (val ?? '')
  }
  error.value = ''
  editing.value = true
}

async function save() {
  saving.value = true
  error.value = ''
  try {
    const payload = {}
    for (const f of fields.value) {
      if (f.can_write) {
        payload[f.fieldname] = f.fieldtype === 'Check' ? (draft[f.fieldname] ? 1 : 0) : draft[f.fieldname]
      }
    }
    const res = await call('doublet_crm.api.custom_fields.save_record_custom_fields', {
      doctype: props.doctype,
      docname: props.docname,
      values: payload,
    })
    fields.value = res?.fields || []
    values.value = res?.values || {}
    editing.value = false
  } catch (err) {
    error.value = err?.messages?.[0] || err?.message || __('Unable to save Custom Fields.')
  } finally {
    saving.value = false
  }
}
</script>
