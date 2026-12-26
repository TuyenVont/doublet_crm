<template>
  <div
    v-if="modelValue"
    class="fixed inset-0 z-[100] flex items-center justify-center bg-black/50 p-4"
    role="dialog"
    aria-modal="true"
    :aria-label="__('Change Pipeline')"
  >
    <div
      class="flex max-h-[90vh] w-full max-w-lg flex-col overflow-hidden rounded-xl border border-outline-gray-2 bg-white shadow-xl"
      style="background-color: #ffffff;"
    >
      <div class="flex items-start justify-between gap-3 border-b border-outline-gray-2 px-5 py-4">
        <div>
          <h3 class="text-base font-semibold text-ink-gray-9">
            {{ __('Change Pipeline') }}
          </h3>
          <p class="mt-0.5 text-xs text-ink-gray-5">
            {{ __('Select a target Pipeline and Stage. Required fields will be validated before moving.') }}
          </p>
        </div>
        <button
          type="button"
          class="rounded-md p-1 text-ink-gray-5 hover:bg-surface-gray-1 hover:text-ink-gray-9"
          :disabled="saving"
          :aria-label="__('Close')"
          @click="close"
        >
          <FeatherIcon name="x" class="size-4" />
        </button>
      </div>

      <div class="min-h-0 flex-1 space-y-4 overflow-y-auto px-5 py-4">
        <div
          v-if="errorMsg"
          role="alert"
          class="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700"
        >
          {{ errorMsg }}
        </div>

        <label class="block space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Target Pipeline') }} *</span>
          <select
            v-model="targetPipeline"
            :disabled="saving"
            class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm"
            @change="onPipelineChange"
          >
            <option value="">{{ __('Select Pipeline') }}</option>
            <option
              v-for="pl in enabledPipelines"
              :key="pl.name"
              :value="pl.name"
            >
              {{ pl.pipeline_name || pl.name }}
            </option>
          </select>
        </label>

        <label class="block space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Target Stage') }} *</span>
          <select
            v-model="targetStage"
            :disabled="saving || !targetPipeline"
            class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm"
            @change="checkRequirements"
          >
            <option value="">{{ __('Select Stage') }}</option>
            <option
              v-for="st in targetStages"
              :key="st.name"
              :value="st.name"
            >
              {{ st.stage_name || st.name }} ({{ st.stage_type }})
            </option>
          </select>
        </label>

        <div v-if="checking" class="py-2 text-xs text-ink-gray-5">
          {{ __('Checking stage requirements...') }}
        </div>

        <!-- Always show Lost Reason when target stage is LOST -->
        <div v-if="isTargetLost" class="space-y-1">
          <label class="block text-sm font-medium text-ink-gray-8">
            {{ __('Lost Reason') }} <span class="text-red-600">*</span>
          </label>
          <textarea
            v-model="lostReason"
            rows="2"
            :disabled="saving"
            :placeholder="__('Explain why this Deal was lost...')"
            class="w-full rounded-md border border-outline-gray-2 bg-white px-3 py-2 text-sm"
          />
        </div>

        <!-- EXT-16 Missing Required Fields (excluding lost_reason already rendered above) -->
        <div v-if="scalarMissingFields.length" class="space-y-3 rounded-lg border border-amber-200 bg-amber-50/50 p-3">
          <div class="text-xs font-semibold text-amber-900">
            {{ __('Additional fields required for the target Stage') }}
          </div>
          <div v-for="field in scalarMissingFields" :key="field.fieldname" class="space-y-1">
            <label class="block text-xs font-medium text-ink-gray-8">
              {{ __(field.label) }} <span class="text-red-600">*</span>
            </label>
            <p v-if="field.error_message" class="text-[11px] text-ink-gray-6">
              {{ field.error_message }}
            </p>
            <div v-if="field.can_edit === false" class="rounded border border-amber-200 bg-amber-50 px-2.5 py-1.5 text-xs text-amber-800">
              {{ __('You do not have permission to edit this field.') }}
            </div>
            <input
              v-else-if="field.fieldtype === 'Date'"
              v-model="fieldValues[field.fieldname]"
              type="date"
              class="h-9 w-full rounded-md border border-outline-gray-2 bg-white px-3 text-sm"
            />
            <input
              v-else-if="field.fieldtype === 'Currency' || field.fieldtype === 'Percent'"
              v-model="fieldValues[field.fieldname]"
              type="number"
              min="0"
              :max="field.fieldtype === 'Percent' ? 100 : undefined"
              step="any"
              class="h-9 w-full rounded-md border border-outline-gray-2 bg-white px-3 text-sm tabular-nums"
            />
            <Link
              v-else-if="field.fieldtype === 'Link' && field.options"
              paged
              size="control"
              :value="fieldValues[field.fieldname] || ''"
              :doctype="field.options"
              @change="(val) => (fieldValues[field.fieldname] = val || '')"
            />
            <input
              v-else
              v-model="fieldValues[field.fieldname]"
              type="text"
              class="h-9 w-full rounded-md border border-outline-gray-2 bg-white px-3 text-sm"
            />
          </div>
        </div>

        <div
          v-if="tableMissingFields.length"
          class="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800"
        >
          {{ __('Target Stage also requires table entries ({0}). Please add them on the Deal tabs before moving.', [tableMissingFields.map((f) => __(f.label)).join(', ')]) }}
        </div>
      </div>

      <div class="flex items-center justify-between gap-2 border-t border-outline-gray-2 px-5 py-3.5">
        <Button variant="subtle" :disabled="saving" @click="close">
          {{ __('Cancel') }}
        </Button>
        <Button
          variant="solid"
          :loading="saving"
          :disabled="saving || checking || !canSubmit"
          @click="submit"
        >
          {{ __('Save & Change Pipeline') }}
        </Button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { Button, FeatherIcon, call } from 'frappe-ui'
import Link from '@/components/Controls/Link.vue'
import { findFirstOpenStage } from '@/utils/pipelines'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  deal: { type: Object, default: null },
  pipelines: { type: Array, default: () => [] },
})

const emit = defineEmits(['update:modelValue', 'changed'])

const targetPipeline = ref('')
const targetStage = ref('')
const lostReason = ref('')
const fieldValues = reactive({})
const missingFields = ref([])
const checking = ref(false)
const saving = ref(false)
const errorMsg = ref('')

const enabledPipelines = computed(() =>
  (props.pipelines || []).filter((p) => Number(p.enabled ?? 1) === 1)
)

const selectedPipelineObj = computed(() =>
  enabledPipelines.value.find((p) => p.name === targetPipeline.value) || null
)

const targetStages = computed(() =>
  (selectedPipelineObj.value?.stages || []).filter((s) => Number(s.enabled ?? 1) === 1)
)

const targetStageObj = computed(() =>
  targetStages.value.find((s) => s.name === targetStage.value) || null
)

const isTargetLost = computed(
  () => String(targetStageObj.value?.stage_type || '').toUpperCase() === 'LOST'
)

const scalarMissingFields = computed(() =>
  missingFields.value.filter(
    (f) => f.fieldtype !== 'Table' && !(isTargetLost.value && f.fieldname === 'lost_reason')
  )
)

const tableMissingFields = computed(() =>
  missingFields.value.filter((f) => f.fieldtype === 'Table')
)

const canSubmit = computed(() => {
  if (!targetPipeline.value || !targetStage.value) return false
  if (tableMissingFields.value.length > 0) return false
  if (scalarMissingFields.value.some((f) => f.can_edit === false)) return false
  return true
})

function resetState() {
  errorMsg.value = ''
  missingFields.value = []
  lostReason.value = props.deal?.lost_reason || ''
  Object.keys(fieldValues).forEach((k) => delete fieldValues[k])
  const currentPl = props.deal?.pipeline || ''
  const alternate = enabledPipelines.value.find((p) => p.name !== currentPl)
  targetPipeline.value = alternate?.name || currentPl || enabledPipelines.value[0]?.name || ''
  targetStage.value = findFirstOpenStage(targetStages.value, targetPipeline.value)
}

async function checkRequirements() {
  errorMsg.value = ''
  missingFields.value = []
  Object.keys(fieldValues).forEach((k) => delete fieldValues[k])
  if (!props.deal?.name || !targetPipeline.value || !targetStage.value) return
  checking.value = true
  try {
    const res = await call('doublet_crm.api.stage_rules.check_deal_stage_requirements', {
      deal: props.deal.name,
      target_stage: targetStage.value,
      target_pipeline: targetPipeline.value,
    })
    missingFields.value = res?.missing_fields || []
  } catch (err) {
    errorMsg.value = err?.messages?.join?.('; ') || err?.message || __('Unable to check stage requirements.')
  } finally {
    checking.value = false
  }
}

function onPipelineChange() {
  targetStage.value = findFirstOpenStage(targetStages.value, targetPipeline.value)
  void checkRequirements()
}

function close() {
  if (saving.value) return
  emit('update:modelValue', false)
}

async function submit() {
  if (!canSubmit.value || saving.value) return
  errorMsg.value = ''
  if (isTargetLost.value && !String(lostReason.value || '').trim()) {
    errorMsg.value = __('Lost Reason is required for a lost deal.')
    return
  }
  saving.value = true
  try {
    const payloadFields = {}
    for (const f of scalarMissingFields.value) {
      payloadFields[f.fieldname] = fieldValues[f.fieldname] ?? ''
    }
    const res = await call('doublet_crm.api.pipelines.change_deal_pipeline', {
      deal: props.deal.name,
      target_pipeline: targetPipeline.value,
      target_stage: targetStage.value,
      field_values: payloadFields,
      lost_reason: isTargetLost.value ? lostReason.value.trim() : null,
    })
    emit('changed', res)
    emit('update:modelValue', false)
  } catch (err) {
    errorMsg.value = err?.messages?.join?.('; ') || err?.message || __('Unable to change Pipeline.')
  } finally {
    saving.value = false
  }
}

watch(
  () => props.modelValue,
  (isOpen) => {
    if (isOpen) {
      resetState()
      void checkRequirements()
    }
  }
)
</script>
