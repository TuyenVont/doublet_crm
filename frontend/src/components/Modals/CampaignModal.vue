<template>
  <Dialog
    v-model:open="show"
    :title="isEdit ? __('Edit Campaign') : __('Create Campaign')"
    size="xl"
  >
    <template #default>
      <form
        id="campaign-modal-form"
        class="grid grid-cols-1 gap-4 md:grid-cols-2"
        @submit.prevent="save"
      >
        <div
          v-if="error"
          role="alert"
          class="md:col-span-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2.5 text-sm text-red-700"
        >
          {{ error }}
        </div>

        <label class="space-y-1 md:col-span-2">
          <span class="block text-sm font-medium text-ink-gray-8">
            {{ __('Campaign Name') }} *
          </span>
          <input
            v-model="form.campaign_name"
            type="text"
            maxlength="140"
            :placeholder="__('e.g. Summer Promo 2026')"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">
            {{ __('Campaign Code / Slug') }}
          </span>
          <input
            v-model="form.campaign_code"
            type="text"
            maxlength="100"
            :placeholder="suggestedCode || __('auto-generated-slug')"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm font-mono leading-normal focus:border-outline-gray-4 focus:outline-none"
          />
          <span class="block text-xs text-ink-gray-5">
            {{ __('Leave blank to auto-generate from Campaign Name.') }}
          </span>
        </label>

        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">
            {{ __('Status') }} *
          </span>
          <select
            v-model="form.status"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none"
          >
            <option
              v-for="status in CAMPAIGN_STATUSES"
              :key="status"
              :value="status"
            >
              {{ __(status) }}
            </option>
          </select>
        </label>

        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">
            {{ __('Start Date') }}
          </span>
          <input
            v-model="form.start_date"
            type="date"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm tabular-nums leading-normal focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">
            {{ __('End Date') }}
          </span>
          <input
            v-model="form.end_date"
            type="date"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm tabular-nums leading-normal focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">
            {{ __('Currency') }}
          </span>
          <select
            v-model="form.currency"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none"
          >
            <option v-for="code in supportedCurrencies" :key="code" :value="code">{{ code }}</option>
          </select>
        </label>

        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">
            {{ __('Budget') }} ({{ form.currency }})
          </span>
          <input
            v-model="form.budget"
            type="number"
            min="0"
            :step="budgetStep"
            :placeholder="budgetPlaceholder"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm tabular-nums leading-normal focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">
            {{ __('Actual Cost') }} ({{ form.currency }})
          </span>
          <input
            v-model="form.actual_cost"
            type="number"
            min="0"
            :step="budgetStep"
            :placeholder="budgetPlaceholder"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm tabular-nums leading-normal focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <label class="space-y-1 md:col-span-2">
          <span class="block text-sm font-medium text-ink-gray-8">
            {{ __('Description') }}
          </span>
          <textarea
            v-model="form.description"
            rows="3"
            :placeholder="__('Optional campaign notes or channel details')"
            class="w-full resize-y rounded-md border border-outline-gray-2 bg-surface-white px-3 py-2 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none"
          />
        </label>
      </form>
    </template>

    <template #actions>
      <div class="flex justify-end gap-2">
        <Button
          class="active:scale-[0.98] transition-transform duration-150"
          :label="__('Cancel')"
          :disabled="saving"
          @click="show = false"
        />
        <Button
          variant="solid"
          class="active:scale-[0.98] transition-transform duration-150"
          :label="isEdit ? __('Save Changes') : __('Create Campaign')"
          :loading="saving"
          @click="save"
        />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { Button, Dialog, call, toast } from 'frappe-ui'
import { getBaseCurrency, getCurrencyPrecision, getCurrencyStep, getSupportedCurrencies } from '@/utils/currency'
import {
  CAMPAIGN_STATUSES,
  slugifyCampaignCode,
  validateCampaignForm,
} from '@/utils/campaigns'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
  campaign: {
    type: Object,
    default: null,
  },
})

const emit = defineEmits(['update:modelValue', 'saved'])

const show = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
})

const isEdit = computed(() => Boolean(props.campaign?.name))
const saving = ref(false)
const error = ref('')

const form = reactive({
  name: '',
  campaign_name: '',
  campaign_code: '',
  status: 'Draft',
  start_date: '',
  end_date: '',
  currency: getBaseCurrency(),
  budget: 0,
  actual_cost: 0,
  description: '',
})
const supportedCurrencies = getSupportedCurrencies()
const budgetStep = computed(() => getCurrencyStep(form.currency))
const budgetPlaceholder = computed(() => getCurrencyPrecision(form.currency) === 0 ? '0' : '0.00')

const suggestedCode = computed(() => slugifyCampaignCode(form.campaign_name))

function resetForm() {
  error.value = ''
  if (props.campaign?.name) {
    form.name = props.campaign.name
    form.campaign_name = props.campaign.campaign_name || ''
    form.campaign_code = props.campaign.campaign_code || ''
    form.status = props.campaign.status || 'Draft'
    form.start_date = props.campaign.start_date || ''
    form.end_date = props.campaign.end_date || ''
    form.currency = props.campaign.currency || getBaseCurrency()
    form.budget = props.campaign.budget ?? 0
    form.actual_cost = props.campaign.actual_cost ?? 0
    form.description = props.campaign.description || ''
  } else {
    form.name = ''
    form.campaign_name = ''
    form.campaign_code = ''
    form.status = 'Draft'
    form.start_date = ''
    form.end_date = ''
    form.currency = getBaseCurrency()
    form.budget = 0
    form.actual_cost = 0
    form.description = ''
  }
}

watch(
  () => [props.modelValue, props.campaign],
  ([open]) => {
    if (open) resetForm()
  },
  { immediate: true }
)

function extractApiError(err) {
  if (err?.messages?.length) return err.messages[0]
  if (err?._server_messages) {
    try {
      const parsed = JSON.parse(err._server_messages)
      if (parsed?.length) {
        const first = JSON.parse(parsed[0])
        if (first?.message) return first.message
      }
    } catch {
      // ignore parse fallback
    }
  }
  return err?.message || __('Unable to save campaign.')
}

async function save() {
  error.value = ''
  const validationError = validateCampaignForm(form)
  if (validationError) {
    error.value = __(validationError)
    return
  }

  saving.value = true
  try {
    const saved = await call('doublet_crm.api.campaigns.save_campaign', {
      name: form.name || undefined,
      campaign_name: form.campaign_name.trim(),
      campaign_code: form.campaign_code.trim() || undefined,
      status: form.status,
      start_date: form.start_date || undefined,
      end_date: form.end_date || undefined,
      currency: form.currency || getBaseCurrency(),
      budget: form.budget === '' || form.budget === null ? 0 : Number(form.budget),
      actual_cost: form.actual_cost === '' || form.actual_cost === null ? 0 : Number(form.actual_cost),
      description: form.description || '',
    })
    toast.success(isEdit.value ? __('Campaign updated') : __('Campaign created'))
    emit('saved', saved)
    show.value = false
  } catch (err) {
    error.value = extractApiError(err)
  } finally {
    saving.value = false
  }
}
</script>
