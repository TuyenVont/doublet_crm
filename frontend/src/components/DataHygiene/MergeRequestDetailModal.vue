<template>
  <div
    v-if="open"
    class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-3 sm:p-4"
    role="dialog"
    aria-modal="true"
    :aria-label="__('Merge Request Details')"
    @keydown.esc="close"
  >
    <div
      class="flex max-h-[90vh] w-full max-w-3xl flex-col overflow-hidden rounded-xl border border-outline-gray-2 bg-white shadow-xl"
      style="background-color: #ffffff;"
    >
      <div class="flex shrink-0 items-center justify-between gap-3 border-b border-outline-gray-2 px-5 py-3.5">
        <div class="flex min-w-0 items-center gap-2.5">
          <h3 class="truncate text-base font-semibold text-ink-gray-9">
            {{ __('Merge Request Details') }}
          </h3>
          <span
            v-if="detail?.request"
            class="inline-flex shrink-0 items-center rounded-full border px-2 py-0.5 text-xs font-medium"
            :class="REQUEST_STATUS_META[detail.request.status]?.badgeClass || 'bg-gray-100 text-gray-700 border-gray-200'"
          >
            {{ __(REQUEST_STATUS_META[detail.request.status]?.label || detail.request.status) }}
          </span>
        </div>
        <Button variant="ghost" icon="x" :aria-label="__('Close')" @click="close" />
      </div>

      <div class="min-h-0 flex-1 space-y-4 overflow-y-auto p-5">
        <div v-if="loading" class="py-10 text-center text-sm text-ink-gray-5">
          {{ __('Loading request details...') }}
        </div>

        <div
          v-else-if="loadError"
          class="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
        >
          {{ loadError }}
        </div>

        <template v-else-if="detail?.request">
          <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div class="rounded-lg border border-outline-gray-2 p-3">
              <div class="text-xs font-medium text-ink-gray-5">{{ __('Primary Record') }}</div>
              <div class="mt-1 font-semibold text-ink-gray-9">{{ detail.request.primary_label }}</div>
              <div class="mt-0.5 text-xs text-ink-gray-5">{{ detail.request.primary_record }}</div>
            </div>
            <div class="rounded-lg border border-outline-gray-2 p-3">
              <div class="text-xs font-medium text-ink-gray-5">{{ __('Duplicate Record') }}</div>
              <div class="mt-1 font-semibold text-ink-gray-9">{{ detail.request.duplicate_label }}</div>
              <div class="mt-0.5 text-xs text-ink-gray-5">{{ detail.request.duplicate_record }}</div>
            </div>
          </div>

          <div class="rounded-lg border border-outline-gray-2 bg-surface-gray-1/40 p-3.5 text-sm">
            <div class="grid grid-cols-1 gap-2 sm:grid-cols-2">
              <div>
                <span class="text-ink-gray-5">{{ __('Entity Type') }}:</span>
                <span class="ml-1 font-medium text-ink-gray-9">{{ detail.request.entity_type }}</span>
              </div>
              <div>
                <span class="text-ink-gray-5">{{ __('Requested By') }}:</span>
                <span class="ml-1 font-medium text-ink-gray-9">{{ detail.request.requested_by }}</span>
              </div>
              <div>
                <span class="text-ink-gray-5">{{ __('Requested At') }}:</span>
                <span class="ml-1 text-ink-gray-9">{{ formatHygieneDateTime(detail.request.requested_at) }}</span>
              </div>
              <div v-if="detail.request.reviewed_by">
                <span class="text-ink-gray-5">{{ __('Reviewed By') }}:</span>
                <span class="ml-1 font-medium text-ink-gray-9">{{ detail.request.reviewed_by }}</span>
              </div>
            </div>
            <div class="mt-2.5 border-t border-outline-gray-2 pt-2.5">
              <div class="text-xs font-medium text-ink-gray-5">{{ __('Reason') }}</div>
              <div class="mt-0.5 text-ink-gray-9">{{ detail.request.reason }}</div>
            </div>
            <div v-if="detail.request.review_note" class="mt-2">
              <div class="text-xs font-medium text-ink-gray-5">{{ __('Review Note') }}</div>
              <div class="mt-0.5 text-ink-gray-9">{{ detail.request.review_note }}</div>
            </div>
            <div v-if="detail.request.error_message" class="mt-2 text-red-700">
              <div class="text-xs font-medium">{{ __('Execution Error') }}</div>
              <div class="mt-0.5">{{ detail.request.error_message }}</div>
            </div>
          </div>

          <div v-if="executionCounts.length" class="rounded-lg border border-emerald-200 bg-emerald-50/50 p-3.5">
            <div class="text-sm font-medium text-emerald-900">{{ __('Transferred Links Summary') }}</div>
            <div class="mt-2 flex flex-wrap gap-2">
              <span
                v-for="[key, count] in executionCounts"
                :key="key"
                class="inline-flex items-center gap-1 rounded-md border border-emerald-200 bg-white px-2.5 py-1 text-xs text-ink-gray-8 tabular-nums"
              >
                <span>{{ __(IMPACT_LABELS[key] || key) }}:</span>
                <strong>{{ count }}</strong>
              </span>
            </div>
          </div>

          <div v-if="showApprove || showReject" class="rounded-lg border border-outline-gray-2 p-3.5">
            <label class="block text-sm font-medium text-ink-gray-8">
              {{ __('Review Note') }}
              <span class="text-xs font-normal text-ink-gray-5">({{ __('Required when rejecting') }})</span>
            </label>
            <textarea
              v-model="reviewNote"
              rows="2"
              maxlength="500"
              class="mt-1 w-full rounded-md border border-outline-gray-2 px-3 py-2 text-sm focus:border-outline-gray-4 focus:outline-none"
              :placeholder="__('Add approval note or rejection reason...')"
            />
          </div>

          <div>
            <h4 class="text-sm font-medium text-ink-gray-9">{{ __('Audit Log') }}</h4>
            <div v-if="detail.logs?.length" class="mt-2 space-y-2">
              <div
                v-for="log in detail.logs"
                :key="log.name"
                class="rounded-lg border border-outline-gray-2 px-3.5 py-2.5 text-sm"
              >
                <div class="flex flex-wrap items-center justify-between gap-2">
                  <span class="font-medium text-ink-gray-9">{{ __(log.action) }}</span>
                  <span class="text-xs text-ink-gray-5">{{ formatHygieneDateTime(log.occurred_at) }} · {{ log.actor }}</span>
                </div>
                <p v-if="log.note" class="mt-1 text-xs text-ink-gray-7">{{ log.note }}</p>
              </div>
            </div>
            <p v-else class="mt-1 text-xs text-ink-gray-5">{{ __('No audit logs yet.') }}</p>
          </div>

          <div
            v-if="actionError"
            class="rounded-lg border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm text-red-700"
          >
            {{ actionError }}
          </div>
        </template>
      </div>

      <div class="flex shrink-0 flex-wrap items-center justify-between gap-2 border-t border-outline-gray-2 bg-white px-5 py-3.5">
        <Button variant="subtle" :label="__('Close')" :disabled="acting" @click="close" />
        <div class="flex flex-wrap items-center gap-2">
          <Button
            v-if="showCancel"
            variant="outline"
            :label="__('Cancel Request')"
            :loading="acting && currentAction === 'cancel'"
            :disabled="acting"
            @click="cancelReq"
          />
          <Button
            v-if="showReject"
            variant="outline"
            theme="red"
            :label="__('Reject Merge')"
            :loading="acting && currentAction === 'reject'"
            :disabled="acting || !reviewNote.trim()"
            @click="rejectReq"
          />
          <Button
            v-if="showApprove"
            variant="solid"
            :label="__('Approve & Merge')"
            :loading="acting && currentAction === 'approve'"
            :disabled="acting"
            @click="approveReq"
          />
          <Button
            v-if="showRetry"
            variant="solid"
            :label="__('Retry Merge')"
            :loading="acting && currentAction === 'retry'"
            :disabled="acting"
            @click="retryReq"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { Button, call, toast } from 'frappe-ui'
import { sessionStore } from '@/stores/session'
import {
  IMPACT_LABELS,
  REQUEST_STATUS_META,
  canApproveRequest,
  canCancelRequest,
  canRetryRequest,
  formatHygieneDateTime,
} from '@/utils/duplicateMerge'
import { recordErrorText } from '@/utils/recordErrors'

const props = defineProps({
  open: { type: Boolean, default: false },
  requestName: { type: String, default: '' },
})

const emit = defineEmits(['close', 'updated'])

const loading = ref(false)
const loadError = ref('')
const detail = ref(null)
const reviewNote = ref('')
const acting = ref(false)
const currentAction = ref('')
const actionError = ref('')

const session = sessionStore()
const currentUser = computed(() => session.user || '')
const showApprove = computed(() => canApproveRequest(detail.value?.request, detail.value?.can_approve))
const showReject = computed(() => canApproveRequest(detail.value?.request, detail.value?.can_approve))
const showRetry = computed(() => canRetryRequest(detail.value?.request, detail.value?.can_approve))
const showCancel = computed(() => canCancelRequest(detail.value?.request, currentUser.value, detail.value?.can_approve))

const executionCounts = computed(() => {
  const raw = detail.value?.request?.execution_summary_json
  if (!raw) return []
  try {
    const parsed = typeof raw === 'string' ? JSON.parse(raw) : raw
    return Object.entries(parsed || {}).filter(([, val]) => Number(val) > 0)
  } catch {
    return []
  }
})

async function loadDetail() {
  if (!props.open || !props.requestName) return
  loading.value = true
  loadError.value = ''
  actionError.value = ''
  try {
    detail.value = await call('doublet_crm.api.duplicate_merge.get_merge_request', {
      name: props.requestName,
    })
  } catch (err) {
    loadError.value = recordErrorText(err) || __('Could not load merge request.')
  } finally {
    loading.value = false
  }
}

watch(
  () => [props.open, props.requestName],
  ([isOpen]) => {
    if (!isOpen) return
    reviewNote.value = ''
    actionError.value = ''
    loadDetail()
  },
  { immediate: true },
)

function close() {
  if (acting.value) return
  emit('close')
}

async function approveReq() {
  acting.value = true
  currentAction.value = 'approve'
  actionError.value = ''
  try {
    const res = await call('doublet_crm.api.duplicate_merge.approve_merge_request', {
      name: props.requestName,
      review_note: reviewNote.value.trim(),
      execute_now: 1,
    })
    if (res?.status === 'Failed') {
      actionError.value = res.error_message || __('Merge execution failed and was rolled back.')
      await loadDetail()
      emit('updated')
      return
    }
    toast.success(__('Records merged successfully.'))
    emit('updated')
    emit('close')
  } catch (err) {
    actionError.value = recordErrorText(err) || __('Failed to approve merge request.')
  } finally {
    acting.value = false
  }
}

async function rejectReq() {
  if (!reviewNote.value.trim()) return
  acting.value = true
  currentAction.value = 'reject'
  actionError.value = ''
  try {
    await call('doublet_crm.api.duplicate_merge.reject_merge_request', {
      name: props.requestName,
      review_note: reviewNote.value.trim(),
    })
    toast.success(__('Merge request rejected.'))
    emit('updated')
    emit('close')
  } catch (err) {
    actionError.value = recordErrorText(err) || __('Failed to reject merge request.')
  } finally {
    acting.value = false
  }
}

async function cancelReq() {
  acting.value = true
  currentAction.value = 'cancel'
  actionError.value = ''
  try {
    await call('doublet_crm.api.duplicate_merge.cancel_merge_request', {
      name: props.requestName,
    })
    toast.success(__('Merge request cancelled.'))
    emit('updated')
    emit('close')
  } catch (err) {
    actionError.value = recordErrorText(err) || __('Failed to cancel merge request.')
  } finally {
    acting.value = false
  }
}

async function retryReq() {
  acting.value = true
  currentAction.value = 'retry'
  actionError.value = ''
  try {
    const res = await call('doublet_crm.api.duplicate_merge.execute_merge', {
      name: props.requestName,
    })
    if (res?.status === 'Failed') {
      actionError.value = res.error_message || __('Merge execution failed and was rolled back.')
      await loadDetail()
      emit('updated')
      return
    }
    toast.success(__('Records merged successfully.'))
    emit('updated')
    emit('close')
  } catch (err) {
    actionError.value = recordErrorText(err) || __('Failed to execute merge.')
  } finally {
    acting.value = false
  }
}
</script>
