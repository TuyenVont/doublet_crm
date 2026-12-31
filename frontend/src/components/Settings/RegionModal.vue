<template>
  <Dialog v-model="open" :options="{ size: 'md' }">
    <template #body-title>
      <h3 class="text-base font-semibold text-ink-gray-9">
        {{ region?.name ? __('Edit Region') : __('New Region') }}
      </h3>
    </template>

    <template #body-content>
      <div class="space-y-4 bg-white">
        <div v-if="errorMsg" class="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700" role="alert">
          {{ errorMsg }}
        </div>

        <label class="block space-y-1">
          <span class="block text-xs font-medium text-ink-gray-7">
            {{ __('Region Name') }} <span class="text-red-500">*</span>
          </span>
          <input
            v-model="form.region_name"
            type="text"
            :disabled="Boolean(form.name)"
            class="form-input h-9 w-full rounded-lg border border-outline-gray-2 bg-surface-white px-3 text-sm disabled:bg-surface-gray-1"
            :placeholder="__('e.g. North Vietnam')"
          />
        </label>

        <div class="space-y-1">
          <span class="block text-xs font-medium text-ink-gray-7">{{ __('Parent Region') }}</span>
          <Autocomplete
            :model-value="selectedParentOption"
            :options="parentOptions"
            size="sm"
            :placeholder="__('None')"
            :max-options="100"
            @update:model-value="val => { form.parent_region = val?.value || '' }"
          />
        </div>

        <label class="flex items-center gap-2 text-sm text-ink-gray-8">
          <input v-model="form.enabled" type="checkbox" class="h-4 w-4 rounded border-outline-gray-3" />
          <span>{{ __('Enabled') }}</span>
        </label>

        <label class="block space-y-1">
          <span class="block text-xs font-medium text-ink-gray-7">{{ __('Description') }}</span>
          <textarea
            v-model="form.description"
            rows="2"
            class="form-textarea w-full rounded-lg border border-outline-gray-2 bg-surface-white px-3 py-2 text-sm"
          />
        </label>
      </div>
    </template>

    <template #actions>
      <div class="flex w-full items-center justify-end gap-2">
        <Button variant="subtle" :label="__('Cancel')" @click="open = false" />
        <Button variant="solid" :loading="saving" :label="__('Save Region')" @click="save" />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { Button, Dialog, call } from 'frappe-ui'
import Autocomplete from '@/components/frappe-ui/Autocomplete.vue'
import { normalizeRegionPayload } from '@/utils/teamScope'
import { message } from '@/utils/quotation'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  region: { type: Object, default: null },
  allRegions: { type: Array, default: () => [] },
})

const emit = defineEmits(['update:modelValue', 'saved'])

const open = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

const form = reactive({
  name: '',
  region_name: '',
  parent_region: '',
  enabled: true,
  description: '',
})
const saving = ref(false)
const errorMsg = ref('')

const parentOptions = computed(() => {
  const seen = new Set()
  const opts = [{ value: '', label: __('None') }]
  for (const r of props.allRegions || []) {
    if (!r?.name || r.name === form.name) continue
    const label = String(r.region_name || r.name).trim()
    if (!label || label.toLowerCase() === 'none' || label.toLowerCase() === 'không') continue
    if (seen.has(r.name)) continue
    seen.add(r.name)
    opts.push({ value: r.name, label })
  }
  return opts
})

const selectedParentOption = computed(() => {
  if (!form.parent_region) return null
  return parentOptions.value.find((o) => o.value === form.parent_region) || {
    value: form.parent_region,
    label: form.parent_region,
  }
})

watch(
  () => [props.modelValue, props.region],
  ([isOpen]) => {
    if (!isOpen) return
    errorMsg.value = ''
    const r = props.region || {}
    form.name = r.name || ''
    form.region_name = r.region_name || ''
    form.parent_region = r.parent_region || ''
    form.enabled = r.enabled === undefined ? true : Boolean(Number(r.enabled))
    form.description = r.description || ''
  },
  { immediate: true },
)

async function save() {
  errorMsg.value = ''
  if (!String(form.region_name || '').trim()) {
    errorMsg.value = __('Region Name is required.')
    return
  }
  saving.value = true
  try {
    await call('doublet_crm.api.team_scope.save_region', {
      payload: normalizeRegionPayload(form),
    })
    emit('saved')
    open.value = false
  } catch (err) {
    errorMsg.value = message(err)
  } finally {
    saving.value = false
  }
}
</script>
