<template>
  <div
    v-if="modelValue"
    class="fixed inset-0 z-[100] flex items-center justify-center bg-black/35 px-4 py-6"
    role="dialog"
    aria-modal="true"
    @click.self="handleCancel"
  >
    <div
      class="flex max-h-[90vh] w-full max-w-[560px] flex-col overflow-hidden rounded-2xl bg-white shadow-2xl"
      style="background-color: #ffffff;"
    >
      <!-- Header -->
      <div class="flex items-start justify-between gap-3 border-b border-outline-gray-2 px-6 py-5">
        <div class="flex items-center gap-3">
          <div class="flex size-10 shrink-0 items-center justify-center rounded-xl bg-amber-50">
            <FeatherIcon name="alert-triangle" class="size-5 text-amber-600" />
          </div>
          <div>
            <h2 class="text-base font-semibold text-ink-gray-9">
              {{ __('Complete Required Fields') }}
            </h2>
            <p class="mt-0.5 text-xs text-ink-gray-5">
              {{ __('Before moving to stage') }}:
              <span class="font-medium text-ink-gray-8">{{ targetStageName }}</span>
            </p>
          </div>
        </div>
        <Button variant="ghost" icon="x" size="sm" :disabled="saving" @click="handleCancel" />
      </div>

      <!-- Body -->
      <div class="min-h-0 flex-1 space-y-4 overflow-y-auto px-6 py-5">
        <p
          v-if="errorText"
          role="alert"
          class="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700"
        >
          {{ errorText }}
        </p>

        <div
          v-for="field in missingFields"
          :key="field.fieldname"
          class="space-y-1.5 rounded-xl border border-outline-gray-2 bg-gray-50/70 p-3.5"
        >
          <div class="flex items-center justify-between gap-2">
            <label class="text-xs font-medium text-ink-gray-8">
              {{ __(field.label) }} <span class="text-red-500">*</span>
            </label>
            <span v-if="field.can_edit === false" class="text-[11px] font-medium text-red-600">
              {{ __('No write permission') }}
            </span>
          </div>

          <p v-if="field.error_message" class="text-xs text-ink-gray-5">
            {{ field.error_message }}
          </p>

          <div
            v-if="isTableField(field)"
            class="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800"
          >
            <span>{{ __('This is a table field. Open the Deal detail page to add rows.') }}</span>
            <Button
              v-if="showOpenDealButton"
              variant="subtle"
              size="sm"
              @click="emit('open-deal', dealName)"
            >
              {{ __('Open Deal') }}
            </Button>
          </div>

          <div
            v-else-if="field.can_edit === false"
            class="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700"
          >
            {{ __('You do not have permission to edit this field. Ask a manager to update it.') }}
          </div>

          <input
            v-else-if="field.fieldname === 'amount'"
            v-model="formValues[field.fieldname]"
            type="number"
            min="0.01"
            step="0.01"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-white px-3 text-sm tabular-nums"
          />

          <input
            v-else-if="field.fieldname === 'probability'"
            v-model="formValues[field.fieldname]"
            type="number"
            min="0"
            max="100"
            step="0.01"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-white px-3 text-sm tabular-nums"
          />

          <input
            v-else-if="field.fieldtype === 'Date'"
            v-model="formValues[field.fieldname]"
            type="date"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-white px-3 text-sm"
          />

          <textarea
            v-else-if="field.fieldtype === 'Small Text'"
            v-model="formValues[field.fieldname]"
            rows="3"
            maxlength="500"
            class="w-full resize-y rounded-md border border-outline-gray-2 bg-white px-3 py-2 text-sm"
          />

          <Link
            v-else-if="field.fieldtype === 'Link' && field.options"
            :value="formValues[field.fieldname]"
            :doctype="field.options"
            size="control"
            :placeholder="__('Select')"
            @change="(val) => (formValues[field.fieldname] = val || '')"
          />

          <input
            v-else
            v-model="formValues[field.fieldname]"
            type="text"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-white px-3 text-sm"
          />
        </div>
      </div>

      <!-- Footer -->
      <div class="flex items-center justify-end gap-3 border-t border-outline-gray-2 bg-surface-gray-1 px-6 py-4">
        <Button :label="__('Cancel')" variant="subtle" :disabled="saving" @click="handleCancel" />
        <Button
          :label="__('Save & Move Stage')"
          variant="solid"
          :loading="saving"
          :disabled="saving || !canSubmit"
          @click="handleSubmit"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { Button, FeatherIcon, call } from 'frappe-ui'
import Link from '@/components/Controls/Link.vue'
import { recordErrorText } from '@/utils/recordErrors'
import {
  buildStageFieldPayload,
  canSubmitStageModal,
  isTableRequiredField,
} from '@/utils/stageRules'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  dealName: { type: String, default: '' },
  targetStage: { type: String, default: '' },
  targetStageName: { type: String, default: '' },
  missingFields: { type: Array, default: () => [] },
  showOpenDealButton: { type: Boolean, default: false },
})

const emit = defineEmits(['update:modelValue', 'saved', 'cancel', 'open-deal'])

const saving = ref(false)
const errorText = ref('')
const formValues = reactive({})

watch(
  () => [props.modelValue, props.dealName, props.targetStage, props.missingFields],
  ([open]) => {
    if (!open) return
    errorText.value = ''
    for (const key of Object.keys(formValues)) {
      delete formValues[key]
    }
    for (const field of props.missingFields || []) {
      formValues[field.fieldname] = ''
    }
  },
  { immediate: true },
)

const canSubmit = computed(() => canSubmitStageModal(props.missingFields, formValues))

function isTableField(field) {
  return isTableRequiredField(field)
}

function handleCancel() {
  if (saving.value) return
  emit('update:modelValue', false)
  emit('cancel')
}

async function handleSubmit() {
  if (saving.value || !canSubmit.value) return
  saving.value = true
  errorText.value = ''
  try {
    const fieldValues = buildStageFieldPayload(props.missingFields, formValues)
    const result = await call('doublet_crm.api.stage_rules.update_deal_stage_with_fields', {
      deal_name: props.dealName,
      stage: props.targetStage,
      field_values: fieldValues,
      lost_reason: fieldValues.lost_reason ?? null,
    })
    emit('update:modelValue', false)
    emit('saved', result)
  } catch (e) {
    errorText.value = recordErrorText(e) || __('Unable to update Deal stage.')
  } finally {
    saving.value = false
  }
}
</script>
