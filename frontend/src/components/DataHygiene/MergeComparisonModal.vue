<template>
  <div
    v-if="open"
    class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-3 sm:p-4"
    role="dialog"
    aria-modal="true"
    :aria-label="__('Compare & Merge Records')"
    @keydown.esc="close"
  >
    <div
      class="flex max-h-[90vh] w-full max-w-4xl flex-col overflow-hidden rounded-xl border border-outline-gray-2 bg-white shadow-xl"
      style="background-color: #ffffff;"
    >
      <div class="flex shrink-0 items-center justify-between gap-3 border-b border-outline-gray-2 px-5 py-3.5">
        <div class="min-w-0">
          <h3 class="truncate text-base font-semibold text-ink-gray-9">
            {{ __('Compare & Merge Records') }}
          </h3>
          <p class="mt-0.5 text-xs text-ink-gray-5">
            {{ __('Select the primary record to keep and choose field values to preserve.') }}
          </p>
        </div>
        <Button variant="ghost" icon="x" :aria-label="__('Close')" @click="close" />
      </div>

      <div class="min-h-0 flex-1 space-y-4 overflow-y-auto p-5">
        <div v-if="loading" class="py-10 text-center text-sm text-ink-gray-5">
          {{ __('Loading merge preview...') }}
        </div>

        <div
          v-else-if="loadError"
          class="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
        >
          {{ loadError }}
        </div>

        <template v-else-if="preview">
          <div class="grid grid-cols-1 gap-3 sm:grid-cols-[1fr_auto_1fr] sm:items-center">
            <div class="rounded-lg border border-emerald-200 bg-emerald-50/60 p-3">
              <div class="text-xs font-medium uppercase text-emerald-700">{{ __('Primary Record') }}</div>
              <div class="mt-1 truncate font-semibold text-ink-gray-9">{{ preview.primary.label }}</div>
              <div class="mt-0.5 truncate text-xs text-ink-gray-6">
                {{ [preview.primary.email, preview.primary.phone, preview.primary.name].filter(Boolean).join(' · ') }}
              </div>
            </div>

            <div class="flex justify-center">
              <Button
                variant="outline"
                size="sm"
                icon-left="repeat"
                :label="__('Swap Primary')"
                :disabled="submitting"
                @click="swapPrimary"
              />
            </div>

            <div class="rounded-lg border border-orange-200 bg-orange-50/60 p-3">
              <div class="text-xs font-medium uppercase text-orange-800">{{ __('Duplicate Record') }}</div>
              <div class="mt-1 truncate font-semibold text-ink-gray-9">{{ preview.duplicate.label }}</div>
              <div class="mt-0.5 truncate text-xs text-ink-gray-6">
                {{ [preview.duplicate.email, preview.duplicate.phone, preview.duplicate.name].filter(Boolean).join(' · ') }}
              </div>
            </div>
          </div>

          <div
            v-if="preview.blocking_errors?.length"
            class="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
          >
            <div class="font-medium">{{ __('Cannot merge this pair') }}</div>
            <ul class="mt-1 list-disc pl-5">
              <li v-for="(err, idx) in preview.blocking_errors" :key="idx">{{ err }}</li>
            </ul>
          </div>

          <div
            v-if="preview.warnings?.length"
            class="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800"
          >
            <ul class="list-disc pl-5">
              <li v-for="(warn, idx) in preview.warnings" :key="idx">{{ warn }}</li>
            </ul>
          </div>

          <div class="rounded-lg border border-outline-gray-2">
            <div class="border-b border-outline-gray-2 bg-surface-gray-1 px-4 py-2.5 text-sm font-medium text-ink-gray-9">
              {{ __('Field Values to Keep') }}
            </div>
            <div class="overflow-x-auto">
              <table class="w-full min-w-[540px] text-left text-sm">
                <thead class="border-b border-outline-gray-2 bg-surface-gray-1/50 text-xs text-ink-gray-6">
                  <tr>
                    <th class="px-4 py-2 font-medium">{{ __('Field') }}</th>
                    <th class="px-4 py-2 font-medium">{{ __('Primary') }}</th>
                    <th class="px-4 py-2 font-medium">{{ __('Duplicate') }}</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-outline-gray-2">
                  <tr v-for="field in preview.fields" :key="field.fieldname">
                    <td class="px-4 py-2.5 font-medium text-ink-gray-8">{{ field.label }}</td>
                    <td class="px-4 py-2.5">
                      <label class="flex cursor-pointer items-start gap-2">
                        <input
                          v-model="selections[field.fieldname]"
                          type="radio"
                          :name="`field-${field.fieldname}`"
                          value="primary"
                          class="mt-0.5"
                        />
                        <span class="break-words text-ink-gray-9">{{ displayVal(field.primary_value) }}</span>
                      </label>
                    </td>
                    <td class="px-4 py-2.5">
                      <label class="flex cursor-pointer items-start gap-2">
                        <input
                          v-model="selections[field.fieldname]"
                          type="radio"
                          :name="`field-${field.fieldname}`"
                          value="duplicate"
                          class="mt-0.5"
                        />
                        <span class="break-words text-ink-gray-9">{{ displayVal(field.duplicate_value) }}</span>
                      </label>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <div class="rounded-lg border border-outline-gray-2 bg-surface-gray-1/40 p-4">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <span class="text-sm font-medium text-ink-gray-9">{{ __('Linked Records to Preserve') }}</span>
              <span class="text-xs font-medium text-ink-gray-6 tabular-nums">
                {{ __('{0} linked records will be transferred', [totalLinked]) }}
              </span>
            </div>
            <div v-if="nonZeroImpacts.length" class="mt-2.5 flex flex-wrap gap-2">
              <span
                v-for="[key, count] in nonZeroImpacts"
                :key="key"
                class="inline-flex items-center gap-1 rounded-md border border-outline-gray-2 bg-white px-2.5 py-1 text-xs text-ink-gray-8 tabular-nums"
              >
                <span>{{ __(IMPACT_LABELS[key] || key) }}:</span>
                <strong>{{ count }}</strong>
              </span>
            </div>
            <p v-else class="mt-1.5 text-xs text-ink-gray-5">
              {{ __('No linked deals, quotations, orders, or activities on the duplicate record.') }}
            </p>
          </div>

          <div>
            <label class="block text-sm font-medium text-ink-gray-8">
              {{ __('Merge Reason') }} <span class="text-red-600">*</span>
            </label>
            <textarea
              v-model="reason"
              rows="2"
              maxlength="500"
              class="mt-1 w-full rounded-md border border-outline-gray-2 px-3 py-2 text-sm focus:border-outline-gray-4 focus:outline-none"
              :placeholder="__('Explain why these records should be merged...')"
            />
          </div>

          <div
            v-if="submitError"
            class="rounded-lg border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm text-red-700"
          >
            {{ submitError }}
          </div>
        </template>
      </div>

      <div class="flex shrink-0 flex-wrap items-center justify-between gap-2 border-t border-outline-gray-2 bg-white px-5 py-3.5">
        <Button variant="subtle" :label="__('Cancel')" :disabled="submitting" @click="close" />
        <div class="flex flex-wrap items-center gap-2">
          <Button
            variant="outline"
            :label="__('Submit for Approval')"
            :loading="submitting && submitMode === 'request'"
            :disabled="!canSubmit"
            @click="submit(false)"
          />
          <Button
            v-if="preview?.can_auto_approve"
            variant="solid"
            :label="__('Approve & Merge')"
            :loading="submitting && submitMode === 'execute'"
            :disabled="!canSubmit"
            @click="submit(true)"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { Button, call, toast } from 'frappe-ui'
import {
  IMPACT_LABELS,
  buildFieldOverridesPayload,
  totalImpactCount,
} from '@/utils/duplicateMerge'
import { recordErrorText } from '@/utils/recordErrors'

const props = defineProps({
  open: { type: Boolean, default: false },
  entityType: { type: String, default: 'DoubleT Contact' },
  primaryRecord: { type: String, default: '' },
  duplicateRecord: { type: String, default: '' },
})

const emit = defineEmits(['close', 'submitted'])

const currentPrimary = ref('')
const currentDuplicate = ref('')
const loading = ref(false)
const loadError = ref('')
const preview = ref(null)
const selections = reactive({})
const reason = ref('')
const submitting = ref(false)
const submitMode = ref('request')
const submitError = ref('')

const totalLinked = computed(() => totalImpactCount(preview.value?.impact_counts))
const nonZeroImpacts = computed(() =>
  Object.entries(preview.value?.impact_counts || {}).filter(([, val]) => Number(val) > 0),
)
const canSubmit = computed(() =>
  Boolean(
    preview.value &&
      !preview.value.blocking_errors?.length &&
      reason.value.trim() &&
      !submitting.value,
  ),
)

function displayVal(val) {
  return val === null || val === undefined || val === '' ? '—' : String(val)
}

async function loadPreview() {
  if (!props.open || !props.entityType || !currentPrimary.value || !currentDuplicate.value) return
  loading.value = true
  loadError.value = ''
  submitError.value = ''
  try {
    const res = await call('doublet_crm.api.duplicate_merge.preview_merge', {
      entity_type: props.entityType,
      primary_record: currentPrimary.value,
      duplicate_record: currentDuplicate.value,
    })
    preview.value = res
    Object.keys(selections).forEach((k) => delete selections[k])
    for (const field of res.fields || []) {
      selections[field.fieldname] = field.default_choice || 'primary'
    }
  } catch (err) {
    loadError.value = recordErrorText(err) || __('Could not load merge preview.')
  } finally {
    loading.value = false
  }
}

watch(
  () => [props.open, props.entityType, props.primaryRecord, props.duplicateRecord],
  ([isOpen, , primary, duplicate]) => {
    if (!isOpen) return
    currentPrimary.value = primary
    currentDuplicate.value = duplicate
    reason.value = ''
    submitError.value = ''
    loadPreview()
  },
  { immediate: true },
)

function swapPrimary() {
  const prev = currentPrimary.value
  currentPrimary.value = currentDuplicate.value
  currentDuplicate.value = prev
  loadPreview()
}

function close() {
  if (submitting.value) return
  emit('close')
}

async function submit(autoApprove) {
  if (!canSubmit.value) return
  submitting.value = true
  submitMode.value = autoApprove ? 'execute' : 'request'
  submitError.value = ''
  try {
    const overrides = buildFieldOverridesPayload(preview.value?.fields || [], selections)
    const res = await call('doublet_crm.api.duplicate_merge.create_merge_request', {
      entity_type: props.entityType,
      primary_record: currentPrimary.value,
      duplicate_record: currentDuplicate.value,
      reason: reason.value.trim(),
      field_overrides: JSON.stringify(overrides),
      auto_approve_and_execute: autoApprove ? 1 : 0,
    })
    if (res?.status === 'Failed') {
      submitError.value = res.error_message || __('Merge execution failed and was rolled back.')
      emit('submitted', res)
      return
    }
    toast.success(
      res?.status === 'Merged'
        ? __('Records merged successfully.')
        : __('Merge request submitted for approval.'),
    )
    emit('submitted', res)
    emit('close')
  } catch (err) {
    submitError.value = recordErrorText(err) || __('Failed to submit merge request.')
  } finally {
    submitting.value = false
  }
}
</script>
