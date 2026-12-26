<template>
  <Dialog v-model="open" :options="{ size: 'lg' }">
    <template #body-title>
      <h3 class="text-base font-semibold text-ink-gray-9">
        {{ isEdit ? __('Edit Custom Field') : __('New Custom Field') }}
      </h3>
    </template>

    <template #body-content>
      <form class="space-y-4 bg-white" @submit.prevent="submit">
        <div v-if="errorMessage" role="alert" class="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
          {{ errorMessage }}
        </div>

        <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <label class="block space-y-1">
            <span class="text-sm font-medium text-ink-gray-8">{{ __('DocType') }} *</span>
            <select
              v-model="form.dt"
              :disabled="isEdit"
              class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm disabled:bg-surface-gray-1"
            >
              <option v-for="dt in doctypes" :key="dt" :value="dt">{{ __(dt) }}</option>
            </select>
          </label>

          <label class="block space-y-1">
            <span class="text-sm font-medium text-ink-gray-8">{{ __('Field Type') }} *</span>
            <select
              v-model="form.fieldtype"
              class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm"
            >
              <option v-for="ft in fieldtypes" :key="ft" :value="ft">{{ ft }}</option>
            </select>
          </label>

          <label class="block space-y-1">
            <span class="text-sm font-medium text-ink-gray-8">{{ __('Label') }} *</span>
            <input
              v-model="form.label"
              type="text"
              class="h-9 w-full rounded-md border border-outline-gray-2 px-3 text-sm"
              @input="onLabelInput"
            />
          </label>

          <label class="block space-y-1">
            <span class="text-sm font-medium text-ink-gray-8">{{ __('Fieldname') }}</span>
            <input
              v-model="form.fieldname"
              type="text"
              :disabled="isEdit"
              class="h-9 w-full rounded-md border border-outline-gray-2 px-3 font-mono text-sm disabled:bg-surface-gray-1"
              :placeholder="__('custom_...')"
            />
          </label>

          <label class="block space-y-1">
            <span class="text-sm font-medium text-ink-gray-8">{{ __('Permission Level') }}</span>
            <select
              v-model.number="form.permlevel"
              class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm"
            >
              <option v-for="lvl in permlevels" :key="lvl" :value="lvl">{{ lvl }}</option>
            </select>
          </label>

          <label class="block space-y-1">
            <span class="text-sm font-medium text-ink-gray-8">{{ __('Default Value') }}</span>
            <input
              v-model="form.default"
              type="text"
              class="h-9 w-full rounded-md border border-outline-gray-2 px-3 text-sm"
            />
          </label>

          <label v-if="form.fieldtype === 'Select'" class="block space-y-1 sm:col-span-2">
            <span class="text-sm font-medium text-ink-gray-8">{{ __('Options (one per line)') }} *</span>
            <textarea
              v-model="form.options"
              rows="3"
              class="w-full rounded-md border border-outline-gray-2 p-2.5 text-sm"
            />
          </label>

          <div class="flex flex-wrap items-center gap-5 sm:col-span-2">
            <label class="flex items-center gap-2">
              <input v-model="form.reqd" type="checkbox" class="size-4 rounded border-outline-gray-3" />
              <span class="text-sm text-ink-gray-8">{{ __('Mandatory') }}</span>
            </label>
            <label class="flex items-center gap-2">
              <input v-model="form.read_only" type="checkbox" class="size-4 rounded border-outline-gray-3" />
              <span class="text-sm text-ink-gray-8">{{ __('Read Only') }}</span>
            </label>
          </div>
        </div>
      </form>
    </template>

    <template #actions>
      <div class="flex w-full justify-end gap-2">
        <Button variant="subtle" :label="__('Cancel')" :disabled="saving" @click="open = false" />
        <Button variant="solid" :label="isEdit ? __('Save') : __('Create Field')" :loading="saving" @click="submit" />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { Button, Dialog, call } from 'frappe-ui'
import {
  CUSTOM_FIELD_DOCTYPES,
  CUSTOM_FIELD_PERMLEVELS,
  CUSTOM_FIELD_TYPES,
  slugifyCustomFieldname,
  validateCustomFieldPayload,
} from '@/utils/customFields'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  field: { type: Object, default: null },
  defaultDoctype: { type: String, default: 'DoubleT Lead' },
})

const emit = defineEmits(['update:modelValue', 'saved'])

const open = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

const isEdit = computed(() => Boolean(props.field?.name))
const doctypes = CUSTOM_FIELD_DOCTYPES
const fieldtypes = CUSTOM_FIELD_TYPES
const permlevels = CUSTOM_FIELD_PERMLEVELS

const form = reactive({
  name: '',
  dt: 'DoubleT Lead',
  label: '',
  fieldname: '',
  fieldtype: 'Data',
  options: '',
  default: '',
  permlevel: 0,
  reqd: false,
  read_only: false,
})

const saving = ref(false)
const errorMessage = ref('')
const fieldnameTouched = ref(false)

function onLabelInput() {
  if (!isEdit.value && !fieldnameTouched.value) {
    form.fieldname = slugifyCustomFieldname(form.label)
  }
}

watch(
  () => props.modelValue,
  (visible) => {
    if (!visible) return
    errorMessage.value = ''
    fieldnameTouched.value = false
    if (props.field) {
      form.name = props.field.name || ''
      form.dt = props.field.dt || props.defaultDoctype
      form.label = props.field.label || ''
      form.fieldname = props.field.fieldname || ''
      form.fieldtype = props.field.fieldtype || 'Data'
      form.options = props.field.options || ''
      form.default = props.field.default || ''
      form.permlevel = Number(props.field.permlevel ?? 0)
      form.reqd = Boolean(props.field.reqd)
      form.read_only = Boolean(props.field.read_only)
    } else {
      form.name = ''
      form.dt = props.defaultDoctype || 'DoubleT Lead'
      form.label = ''
      form.fieldname = ''
      form.fieldtype = 'Data'
      form.options = ''
      form.default = ''
      form.permlevel = 0
      form.reqd = false
      form.read_only = false
    }
  }
)

async function submit() {
  const check = validateCustomFieldPayload(form)
  if (!check.valid) {
    errorMessage.value = __(Object.values(check.errors)[0])
    return
  }
  saving.value = true
  errorMessage.value = ''
  try {
    await call('doublet_crm.api.custom_fields.save_custom_field', {
      payload: {
        name: form.name || undefined,
        dt: form.dt,
        label: form.label,
        fieldname: form.fieldname,
        fieldtype: form.fieldtype,
        options: form.options,
        default: form.default,
        permlevel: form.permlevel,
        reqd: form.reqd ? 1 : 0,
        read_only: form.read_only ? 1 : 0,
      },
    })
    open.value = false
    emit('saved')
  } catch (err) {
    errorMessage.value = err?.messages?.[0] || err?.message || __('Unable to save Custom Field.')
  } finally {
    saving.value = false
  }
}
</script>
