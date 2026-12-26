<template>
  <details open class="border-b">
    <summary
      class="flex cursor-pointer items-center justify-between px-5 py-4 text-sm font-semibold text-ink-gray-9"
    >
      <div class="flex items-center gap-2">
        <span>{{ __('Recurring & Renewal') }}</span>
        <span
          v-if="!loading && !loadError && settings.is_recurring"
          class="inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-medium"
          :class="getRenewalStatusClass(settings.renewal_status)"
        >
          {{ __(settings.renewal_status || 'Inactive') }}
        </span>
      </div>

      <button
        v-if="canWrite && !loadError"
        type="button"
        class="rounded-md px-2 py-1 text-xs font-normal text-ink-gray-6 hover:bg-surface-gray-2 hover:text-ink-gray-9"
        @click.prevent.stop="toggleEdit"
      >
        {{ editing ? __('Editing') : __('Edit') }}
      </button>
    </summary>

    <!-- LOADING -->
    <div v-if="loading" class="space-y-2 px-5 pb-5">
      <div class="h-10 animate-pulse rounded-lg bg-surface-gray-2" />
      <div class="h-10 animate-pulse rounded-lg bg-surface-gray-2" />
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
        @click="fetchContext"
      >
        {{ __('Retry') }}
      </Button>
    </div>

    <!-- VIEW -->
    <div v-else-if="!editing" class="space-y-3 px-5 pb-5">
      <div
        v-if="renewedFrom"
        class="rounded-lg border border-outline-gray-1 bg-gray-50/70 p-2.5 text-xs"
      >
        <span class="text-ink-gray-5">{{ __('Renewed From Deal') }}: </span>
        <button
          type="button"
          class="font-medium text-blue-700 hover:underline"
          @click="openDeal(renewedFrom.name)"
        >
          {{ renewedFrom.deal_title || renewedFrom.name }}
        </button>
      </div>

      <div v-if="!settings.is_recurring" class="text-xs text-ink-gray-5">
        {{ __('Recurring renewal is not enabled for this Deal.') }}
      </div>

      <div
        v-else
        class="space-y-2 rounded-lg border border-outline-gray-1 bg-gray-50/70 p-3 text-xs"
      >
        <div class="flex items-center justify-between gap-2">
          <span class="text-ink-gray-5">{{ __('Renewal Interval') }}</span>
          <span class="font-medium text-ink-gray-9">
            {{ intervalSummary }}
          </span>
        </div>

        <div class="flex items-center justify-between gap-2">
          <span class="text-ink-gray-5">{{ __('Lead Days Before Due') }}</span>
          <span class="font-medium tabular-nums text-ink-gray-9">
            {{ settings.renewal_lead_days }} {{ __('days') }}
          </span>
        </div>

        <div class="flex items-center justify-between gap-2">
          <span class="text-ink-gray-5">{{ __('Next Renewal Date') }}</span>
          <span class="font-medium tabular-nums text-ink-gray-9">
            {{ settings.next_renewal_date || __('Auto on Won') }}
          </span>
        </div>

        <div v-if="settings.renewal_target_stage" class="flex items-center justify-between gap-2">
          <span class="text-ink-gray-5">{{ __('Target Stage') }}</span>
          <span class="font-medium text-ink-gray-9">
            {{ settings.renewal_target_stage }}
          </span>
        </div>

        <div v-if="settings.renewal_end_date" class="flex items-center justify-between gap-2">
          <span class="text-ink-gray-5">{{ __('Renewal End Date') }}</span>
          <span class="font-medium tabular-nums text-ink-gray-9">
            {{ settings.renewal_end_date }}
          </span>
        </div>

        <div
          v-if="canWrite && (settings.renewal_status === 'Active' || settings.renewal_status === 'Paused' || canTriggerNow)"
          class="flex flex-wrap items-center justify-end gap-2 border-t border-outline-gray-1 pt-2.5"
        >
          <Button
            v-if="settings.renewal_status === 'Active' || settings.renewal_status === 'Paused'"
            variant="subtle"
            size="sm"
            :loading="togglingPause"
            @click="togglePause"
          >
            {{ settings.renewal_status === 'Paused' ? __('Resume Renewal') : __('Pause Renewal') }}
          </Button>

          <Button
            v-if="canTriggerNow"
            variant="solid"
            size="sm"
            iconLeft="repeat"
            @click="showCreateDialog = true"
          >
            {{ __('Create Renewal Now') }}
          </Button>
        </div>
      </div>

      <!-- RENEWAL CHAIN -->
      <div v-if="chain.length > 1" class="space-y-1.5">
        <div class="text-xs font-medium text-ink-gray-6">
          {{ __('Renewal Chain') }}
        </div>
        <div class="space-y-1">
          <button
            v-for="item in chain"
            :key="item.name"
            type="button"
            class="flex w-full items-center justify-between gap-2 rounded-lg border px-2.5 py-2 text-left text-xs transition-colors"
            :class="item.name === deal.name
              ? 'border-blue-200 bg-blue-50/70 font-medium text-ink-gray-9'
              : 'border-outline-gray-1 bg-white text-ink-gray-7 hover:bg-surface-gray-1'"
            @click="openDeal(item.name)"
          >
            <span class="min-w-0 truncate">
              #{{ item.renewal_cycle_no || 0 }} · {{ item.deal_title || item.name }}
            </span>
            <span class="shrink-0 text-[11px] text-ink-gray-5">
              {{ item.stage }}
            </span>
          </button>
        </div>
      </div>
    </div>

    <!-- EDIT -->
    <div v-else class="space-y-3 px-5 pb-5">
      <label class="flex cursor-pointer items-center gap-2 text-sm text-ink-gray-9">
        <input
          v-model="form.is_recurring"
          type="checkbox"
          class="size-4 rounded border-outline-gray-3"
        />
        <span>{{ __('Enable Recurring Renewal') }}</span>
      </label>

      <template v-if="form.is_recurring">
        <label class="block space-y-1">
          <span class="text-xs text-ink-gray-5">{{ __('Renewal Interval') }} *</span>
          <select
            v-model="form.renewal_interval"
            class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm"
          >
            <option value="">{{ __('Select interval') }}</option>
            <option
              v-for="opt in RENEWAL_INTERVAL_OPTIONS"
              :key="opt.value"
              :value="opt.value"
            >
              {{ __(opt.label) }}
            </option>
          </select>
        </label>

        <label v-if="form.renewal_interval === 'Custom Days'" class="block space-y-1">
          <span class="text-xs text-ink-gray-5">{{ __('Custom Interval (Days)') }} *</span>
          <input
            v-model.number="form.renewal_interval_days"
            type="number"
            min="1"
            max="3650"
            class="h-9 w-full rounded-md border border-outline-gray-2 px-3 text-sm tabular-nums"
          />
        </label>

        <div class="grid grid-cols-1 gap-2 sm:grid-cols-2">
          <label class="block space-y-1">
            <span class="text-xs text-ink-gray-5">{{ __('Lead Days Before Due') }}</span>
            <input
              v-model.number="form.renewal_lead_days"
              type="number"
              min="0"
              max="365"
              class="h-9 w-full rounded-md border border-outline-gray-2 px-3 text-sm tabular-nums"
            />
          </label>

          <label class="block space-y-1">
            <span class="text-xs text-ink-gray-5">{{ __('Next Renewal Date') }}</span>
            <input
              v-model="form.next_renewal_date"
              type="date"
              class="h-9 w-full rounded-md border border-outline-gray-2 px-3 text-sm tabular-nums"
            />
          </label>
        </div>

        <label class="block space-y-1">
          <span class="text-xs text-ink-gray-5">{{ __('Target Stage for Next Cycle') }}</span>
          <select
            v-model="form.renewal_target_stage"
            class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm"
          >
            <option value="">{{ __('Default first OPEN stage') }}</option>
            <option
              v-for="stg in openStages"
              :key="stg.name"
              :value="stg.name"
            >
              {{ stg.stage_name || stg.name }}
            </option>
          </select>
        </label>

        <label class="block space-y-1">
          <span class="text-xs text-ink-gray-5">{{ __('Renewal End Date') }}</span>
          <input
            v-model="form.renewal_end_date"
            type="date"
            class="h-9 w-full rounded-md border border-outline-gray-2 px-3 text-sm tabular-nums"
          />
        </label>
      </template>

      <p
        v-if="saveError"
        class="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-600"
      >
        {{ saveError }}
      </p>

      <div class="flex justify-end gap-2">
        <Button
          variant="subtle"
          size="sm"
          :disabled="saving"
          @click="cancelEdit"
        >
          {{ __('Cancel') }}
        </Button>
        <Button
          variant="solid"
          size="sm"
          :loading="saving"
          @click="saveSettings"
        >
          {{ __('Save') }}
        </Button>
      </div>
    </div>

    <!-- CONFIRM CREATE RENEWAL DIALOG -->
    <Dialog
      v-model="showCreateDialog"
      :options="{ title: __('Create Renewal Deal') }"
    >
      <template #body-content>
        <p class="text-sm text-ink-gray-7">
          {{ __('Create the next renewal Deal for this customer and mark the current cycle as Completed?') }}
        </p>
        <p
          v-if="triggerError"
          class="mt-3 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-600"
        >
          {{ triggerError }}
        </p>
      </template>
      <template #actions>
        <div class="flex w-full justify-end gap-2">
          <Button
            variant="subtle"
            :disabled="triggering"
            @click="showCreateDialog = false"
          >
            {{ __('Cancel') }}
          </Button>
          <Button
            variant="solid"
            :loading="triggering"
            @click="confirmCreateRenewal"
          >
            {{ __('Create Renewal Now') }}
          </Button>
        </div>
      </template>
    </Dialog>
  </details>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Button, Dialog, call, toast } from 'frappe-ui'
import {
  RENEWAL_INTERVAL_OPTIONS,
  formatIntervalLabel,
  getRenewalStatusClass,
  validateRenewalForm,
} from '@/utils/recurringDeal'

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
const canTriggerNow = ref(false)
const editing = ref(false)
const saving = ref(false)
const saveError = ref('')
const togglingPause = ref(false)
const showCreateDialog = ref(false)
const triggering = ref(false)
const triggerError = ref('')

const settings = ref({
  is_recurring: 0,
  renewal_interval: '',
  renewal_interval_days: 0,
  renewal_lead_days: 14,
  next_renewal_date: '',
  renewal_status: 'Inactive',
  renewal_target_stage: '',
  renewal_end_date: '',
})
const renewedFrom = ref(null)
const chain = ref([])
const openStages = ref([])

const form = reactive({
  is_recurring: false,
  renewal_interval: '',
  renewal_interval_days: 30,
  renewal_lead_days: 14,
  next_renewal_date: '',
  renewal_target_stage: '',
  renewal_end_date: '',
})

const intervalSummary = computed(() =>
  formatIntervalLabel(settings.value.renewal_interval, settings.value.renewal_interval_days, __),
)

function applyContext(res) {
  canWrite.value = Boolean(res?.can_write)
  canTriggerNow.value = Boolean(res?.can_trigger_now)
  settings.value = res?.settings || settings.value
  renewedFrom.value = res?.renewed_from || null
  chain.value = res?.chain || []
  openStages.value = res?.open_stages || []
}

function syncFormFromSettings() {
  form.is_recurring = Boolean(settings.value.is_recurring)
  form.renewal_interval = settings.value.renewal_interval || 'Monthly'
  form.renewal_interval_days = settings.value.renewal_interval_days || 30
  form.renewal_lead_days = settings.value.renewal_lead_days ?? 14
  form.next_renewal_date = settings.value.next_renewal_date || ''
  form.renewal_target_stage = settings.value.renewal_target_stage || ''
  form.renewal_end_date = settings.value.renewal_end_date || ''
}

let activeRequest = 0

async function fetchContext() {
  if (!props.deal?.name) return
  const reqId = ++activeRequest
  loading.value = true
  loadError.value = ''
  isPermissionError.value = false
  try {
    const res = await call('doublet_crm.api.recurring_deals.get_deal_renewal_context', {
      deal_name: props.deal.name,
    })
    if (reqId !== activeRequest) return
    applyContext(res)
  } catch (err) {
    if (reqId !== activeRequest) return
    const status = err?.httpStatus || err?.status
    isPermissionError.value = status === 403
    loadError.value = status === 403
      ? __('You do not have permission to view renewal settings.')
      : (err?.message || __('Could not load renewal settings.'))
  } finally {
    if (reqId === activeRequest) loading.value = false
  }
}

watch(
  () => [props.deal?.name, props.deal?.stage, props.deal?.renewal_status],
  () => {
    editing.value = false
    saveError.value = ''
    showCreateDialog.value = false
    triggerError.value = ''
    fetchContext()
  },
  { immediate: true },
)

function toggleEdit() {
  if (editing.value) {
    editing.value = false
    saveError.value = ''
    return
  }
  syncFormFromSettings()
  saveError.value = ''
  editing.value = true
}

function cancelEdit() {
  editing.value = false
  saveError.value = ''
}

async function saveSettings() {
  const err = validateRenewalForm(form, __)
  if (err) {
    saveError.value = err
    return
  }
  saving.value = true
  saveError.value = ''
  try {
    const res = await call('doublet_crm.api.recurring_deals.update_deal_renewal_settings', {
      deal_name: props.deal.name,
      settings: {
        is_recurring: form.is_recurring ? 1 : 0,
        renewal_interval: form.renewal_interval,
        renewal_interval_days: form.renewal_interval === 'Custom Days' ? Number(form.renewal_interval_days || 0) : 0,
        renewal_lead_days: Number(form.renewal_lead_days ?? 14),
        next_renewal_date: form.next_renewal_date || '',
        renewal_target_stage: form.renewal_target_stage || '',
        renewal_end_date: form.renewal_end_date || '',
      },
    })
    applyContext(res)
    editing.value = false
    toast.success(__('Renewal settings saved'))
    emit('saved')
  } catch (error) {
    saveError.value = error?.message || __('Could not save renewal settings.')
  } finally {
    saving.value = false
  }
}

async function togglePause() {
  const targetStatus = settings.value.renewal_status === 'Paused' ? 'Active' : 'Paused'
  togglingPause.value = true
  try {
    const res = await call('doublet_crm.api.recurring_deals.update_deal_renewal_settings', {
      deal_name: props.deal.name,
      settings: {
        ...settings.value,
        renewal_status: targetStatus,
      },
    })
    applyContext(res)
    toast.success(targetStatus === 'Paused' ? __('Renewal paused') : __('Renewal resumed'))
    emit('saved')
  } catch (error) {
    toast.error(error?.message || __('Could not update renewal status.'))
  } finally {
    togglingPause.value = false
  }
}

async function confirmCreateRenewal() {
  triggering.value = true
  triggerError.value = ''
  try {
    const res = await call('doublet_crm.api.recurring_deals.create_renewal_deal_now', {
      deal_name: props.deal.name,
    })
    showCreateDialog.value = false
    await fetchContext()
    emit('saved')
    if (res?.status === 'Skipped Duplicate') {
      toast.info(__('Renewal Deal already exists for this cycle.'))
    } else {
      toast.success(__('Renewal Deal created'))
    }
    if (res?.renewal_deal) {
      openDeal(res.renewal_deal)
    }
  } catch (error) {
    triggerError.value = error?.message || __('Could not create renewal Deal.')
  } finally {
    triggering.value = false
  }
}

function openDeal(name) {
  if (!name || name === props.deal?.name) return
  router.push({ name: 'DealDetail', params: { dealId: name } })
}
</script>
