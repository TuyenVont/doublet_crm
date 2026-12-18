<template>
  <!-- Floating Bulk Action Bar -->
  <div
    v-if="selectedCount > 0 || result || errorMessage"
    class="pointer-events-none fixed inset-x-0 bottom-4 z-50 flex flex-col items-center gap-2 px-3 sm:px-6"
  >
    <!-- Execution Error Banner -->
    <div
      v-if="errorMessage"
      role="alert"
      class="pointer-events-auto flex w-full max-w-2xl items-start justify-between gap-3 rounded-xl border border-red-200 bg-white px-4 py-3 text-sm text-red-700 shadow-lg"
      style="background-color: #ffffff;"
    >
      <div class="flex min-w-0 items-start gap-2">
        <FeatherIcon name="alert-circle" class="mt-0.5 size-4 shrink-0 text-red-600" />
        <span class="break-words">{{ errorMessage }}</span>
      </div>
      <button
        type="button"
        class="shrink-0 rounded p-1 text-gray-500 hover:bg-gray-100 hover:text-gray-800"
        :aria-label="__('Dismiss')"
        @click="$emit('dismiss-result')"
      >
        <FeatherIcon name="x" class="size-4" />
      </button>
    </div>

    <!-- Execution Summary Banner -->
    <div
      v-if="resultSummary"
      role="status"
      class="pointer-events-auto w-full max-w-2xl rounded-xl border border-gray-200 bg-white px-4 py-3 text-sm text-gray-900 shadow-lg"
      style="background-color: #ffffff;"
    >
      <div class="flex items-start justify-between gap-3">
        <div class="min-w-0 flex-1">
          <div class="flex flex-wrap items-center gap-2 font-medium">
            <span
              class="inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold"
              :class="
                resultSummary.hasErrors
                  ? 'bg-amber-100 text-amber-800'
                  : 'bg-green-100 text-green-800'
              "
            >
              {{ __('Succeeded') }}: {{ resultSummary.succeeded }}/{{ resultSummary.total }}
            </span>
            <span
              v-if="resultSummary.failed > 0"
              class="inline-flex items-center gap-1 rounded-full bg-red-100 px-2.5 py-0.5 text-xs font-semibold text-red-800"
            >
              {{ __('Failed') }}: {{ resultSummary.failed }}
            </span>
          </div>
          <ul
            v-if="resultSummary.errors.length"
            class="mt-2 max-h-32 space-y-1 overflow-y-auto rounded-lg border border-red-100 bg-red-50/70 p-2 text-xs text-red-800"
          >
            <li
              v-for="err in resultSummary.errors"
              :key="err.name"
              class="break-words"
            >
              <span class="font-semibold">{{ err.name }}:</span> {{ err.reason }}
            </li>
          </ul>
        </div>
        <button
          type="button"
          class="shrink-0 rounded p-1 text-gray-500 hover:bg-gray-100 hover:text-gray-800"
          :aria-label="__('Dismiss')"
          @click="$emit('dismiss-result')"
        >
          <FeatherIcon name="x" class="size-4" />
        </button>
      </div>
    </div>

    <!-- Action Bar -->
    <div
      v-if="selectedCount > 0"
      class="pointer-events-auto flex w-full max-w-3xl flex-wrap items-center justify-between gap-2 rounded-xl border border-gray-200 bg-white px-3.5 py-2.5 shadow-xl sm:px-4"
      style="background-color: #ffffff;"
      data-testid="bulk-action-bar"
    >
      <div class="flex flex-wrap items-center gap-2">
        <span
          class="inline-flex items-center rounded-full bg-gray-900 px-2.5 py-0.5 text-xs font-semibold text-white tabular-nums"
          style="background-color: #111827; color: #ffffff;"
        >
          {{ __('{0} selected', [selectedCount]) }}
        </span>
        <span
          v-if="limitExceeded"
          class="text-xs font-medium text-red-600"
        >
          {{ __('Max {0} records per batch', [maxRecords]) }}
        </span>
      </div>

      <div class="flex flex-wrap items-center gap-2">
        <button
          v-if="canAssignOwner"
          type="button"
          class="inline-flex h-8 items-center gap-1.5 rounded-lg border border-gray-300 bg-white px-3 text-xs font-medium text-gray-800 transition-colors hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-50"
          style="background-color: #ffffff;"
          :disabled="running || limitExceeded || loadingOptions"
          data-testid="bulk-assign-owner-btn"
          @click="openModal('assign_owner')"
        >
          <FeatherIcon name="user-check" class="size-3.5 shrink-0" />
          <span>{{ __('Assign Owner') }}</span>
        </button>

        <button
          type="button"
          class="inline-flex h-8 items-center gap-1.5 rounded-lg border border-gray-300 bg-white px-3 text-xs font-medium text-gray-800 transition-colors hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-50"
          style="background-color: #ffffff;"
          :disabled="running || limitExceeded || loadingOptions"
          data-testid="bulk-update-status-btn"
          @click="openModal('update_status')"
        >
          <FeatherIcon name="refresh-cw" class="size-3.5 shrink-0" />
          <span>{{ __(statusLabel) }}</span>
        </button>

        <button
          v-if="canDelete"
          type="button"
          class="inline-flex h-8 items-center gap-1.5 rounded-lg border border-red-300 bg-white px-3 text-xs font-medium text-red-700 transition-colors hover:bg-red-50 disabled:cursor-not-allowed disabled:opacity-50"
          style="background-color: #ffffff;"
          :disabled="running || limitExceeded"
          data-testid="bulk-delete-btn"
          @click="openModal('bulk_delete')"
        >
          <FeatherIcon name="trash-2" class="size-3.5 shrink-0" />
          <span>{{ __('Delete') }}</span>
        </button>

        <button
          type="button"
          class="inline-flex h-8 items-center gap-1 rounded-lg border border-transparent px-2.5 text-xs font-medium text-gray-600 hover:bg-gray-100 hover:text-gray-900"
          :disabled="running"
          data-testid="bulk-clear-btn"
          @click="$emit('clear')"
        >
          <FeatherIcon name="x" class="size-3.5 shrink-0" />
          <span>{{ __('Clear') }}</span>
        </button>
      </div>
    </div>
  </div>

  <!-- Bulk Action Modal (Solid white background, z-50) -->
  <div
    v-if="activeModal"
    class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 px-4 py-6"
    role="dialog"
    aria-modal="true"
    @click.self="closeModal"
  >
    <div
      class="w-full max-w-md overflow-hidden rounded-2xl border border-gray-200 bg-white shadow-2xl"
      style="background-color: #ffffff;"
    >
      <div class="flex items-center justify-between border-b border-gray-200 px-5 py-4">
        <h3 class="text-base font-semibold text-gray-900">
          {{ modalTitle }}
        </h3>
        <button
          type="button"
          class="rounded-md p-1 text-gray-500 hover:bg-gray-100 hover:text-gray-800"
          :disabled="running"
          :aria-label="__('Close')"
          @click="closeModal"
        >
          <FeatherIcon name="x" class="size-4" />
        </button>
      </div>

      <div class="space-y-4 px-5 py-4">
        <p class="text-sm text-gray-600">
          {{ __('Selected records: {0}', [selectedCount]) }}
        </p>

        <div v-if="activeModal === 'assign_owner'" class="space-y-1.5">
          <label
            for="bulk-owner-select"
            class="block text-sm font-medium text-gray-700"
          >
            {{ __('New Owner') }} <span class="text-red-500">*</span>
          </label>
          <select
            id="bulk-owner-select"
            v-model="selectedValue"
            class="h-9 w-full rounded-lg border border-gray-300 bg-white px-3 text-sm text-gray-900 focus:border-gray-500 focus:outline-none"
            style="background-color: #ffffff;"
          >
            <option value="">{{ __('Select user') }}</option>
            <option
              v-for="owner in owners"
              :key="owner.name"
              :value="owner.name"
            >
              {{ owner.full_name || owner.name }}
            </option>
          </select>
        </div>

        <div v-else-if="activeModal === 'update_status'" class="space-y-3">
          <div class="space-y-1.5">
            <label
              for="bulk-status-select"
              class="block text-sm font-medium text-gray-700"
            >
              {{ doctype === 'DoubleT Deal' ? __('Target Stage') : __('Target Status') }}
              <span class="text-red-500">*</span>
            </label>
            <select
              id="bulk-status-select"
              v-model="selectedValue"
              class="h-9 w-full rounded-lg border border-gray-300 bg-white px-3 text-sm text-gray-900 focus:border-gray-500 focus:outline-none"
              style="background-color: #ffffff;"
            >
              <option value="">{{ __('Select option') }}</option>
              <option
                v-for="opt in statuses"
                :key="opt.value"
                :value="opt.value"
              >
                {{ opt.label }}
              </option>
            </select>
          </div>

          <div v-if="needsLostReason" class="space-y-1.5">
            <label
              for="bulk-lost-reason"
              class="block text-sm font-medium text-gray-700"
            >
              {{ __('Lost Reason') }} <span class="text-red-500">*</span>
            </label>
            <textarea
              id="bulk-lost-reason"
              v-model="lostReason"
              rows="3"
              maxlength="500"
              class="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900 focus:border-gray-500 focus:outline-none"
              style="background-color: #ffffff;"
              :placeholder="__('Enter the reason these deals were lost...')"
            />
          </div>
        </div>

        <div
          v-else-if="activeModal === 'bulk_delete'"
          class="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800"
        >
          {{ __('Are you sure you want to delete {0} selected records? This action cannot be undone.', [selectedCount]) }}
        </div>
      </div>

      <div class="flex items-center justify-end gap-2 border-t border-gray-200 bg-gray-50 px-5 py-3.5">
        <button
          type="button"
          class="inline-flex h-9 items-center rounded-lg border border-gray-300 bg-white px-4 text-sm font-medium text-gray-700 hover:bg-gray-100 disabled:opacity-50"
          style="background-color: #ffffff;"
          :disabled="running"
          @click="closeModal"
        >
          {{ __('Cancel') }}
        </button>
        <button
          type="button"
          class="inline-flex h-9 items-center gap-1.5 rounded-lg px-4 text-sm font-medium text-white disabled:cursor-not-allowed disabled:opacity-50"
          :class="
            activeModal === 'bulk_delete'
              ? 'bg-red-600 hover:bg-red-700'
              : 'bg-gray-900 hover:bg-gray-800'
          "
          :style="
            activeModal === 'bulk_delete'
              ? 'background-color: #dc2626; color: #ffffff;'
              : 'background-color: #111827; color: #ffffff;'
          "
          :disabled="running || !canSubmitModal"
          data-testid="bulk-confirm-btn"
          @click="confirmAction"
        >
          <FeatherIcon v-if="running" name="loader" class="size-3.5 animate-spin" />
          <span>{{ confirmButtonLabel }}</span>
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { FeatherIcon } from 'frappe-ui'
import {
  MAX_BULK_RECORDS,
  formatBulkResultSummary,
  requiresLostReason,
  statusActionLabel,
} from '@/utils/bulkActions'

const props = defineProps({
  doctype: { type: String, required: true },
  selectedNames: { type: Array, default: () => [] },
  canDelete: { type: Boolean, default: false },
  canAssignOwner: { type: Boolean, default: false },
  owners: { type: Array, default: () => [] },
  statuses: { type: Array, default: () => [] },
  loadingOptions: { type: Boolean, default: false },
  running: { type: Boolean, default: false },
  maxRecords: { type: Number, default: MAX_BULK_RECORDS },
  result: { type: Object, default: null },
  errorMessage: { type: String, default: '' },
})

const emit = defineEmits(['clear', 'execute', 'dismiss-result'])

const activeModal = ref('')
const selectedValue = ref('')
const lostReason = ref('')

const selectedCount = computed(() => (props.selectedNames || []).length)
const limitExceeded = computed(() => selectedCount.value > props.maxRecords)
const statusLabel = computed(() => statusActionLabel(props.doctype))
const needsLostReason = computed(() =>
  activeModal.value === 'update_status' &&
  requiresLostReason(props.doctype, props.statuses, selectedValue.value),
)

const resultSummary = computed(() =>
  props.result ? formatBulkResultSummary(props.result) : null,
)

const modalTitle = computed(() => {
  if (activeModal.value === 'assign_owner') return __('Bulk Assign Owner')
  if (activeModal.value === 'update_status') return __(statusLabel.value)
  if (activeModal.value === 'bulk_delete') return __('Bulk Delete')
  return ''
})

const confirmButtonLabel = computed(() => {
  if (activeModal.value === 'bulk_delete') return __('Confirm Delete')
  return __('Apply')
})

const canSubmitModal = computed(() => {
  if (limitExceeded.value || selectedCount.value === 0) return false
  if (activeModal.value === 'bulk_delete') return props.canDelete
  if (activeModal.value === 'assign_owner' && !props.canAssignOwner) return false
  if (!selectedValue.value) return false
  if (needsLostReason.value && !lostReason.value.trim()) return false
  return true
})

function openModal(mode) {
  if (mode === 'assign_owner' && !props.canAssignOwner) return
  if (mode === 'bulk_delete' && !props.canDelete) return
  emit('dismiss-result')
  selectedValue.value = ''
  lostReason.value = ''
  activeModal.value = mode
}

function closeModal() {
  if (props.running) return
  activeModal.value = ''
  selectedValue.value = ''
  lostReason.value = ''
}

function confirmAction() {
  if (!canSubmitModal.value || props.running) return
  const payload = {
    action: activeModal.value,
    value: activeModal.value === 'bulk_delete' ? null : selectedValue.value,
    lost_reason: needsLostReason.value ? lostReason.value.trim() : null,
  }
  activeModal.value = ''
  emit('execute', payload)
}
</script>
