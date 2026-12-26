<template>
  <Dialog v-model="open" :options="{ size: 'lg' }">
    <template #body-title>
      <h3 class="text-base font-semibold text-ink-gray-9">
        {{ isEdit ? __('Edit Sales Target') : __('New Sales Target') }}
      </h3>
    </template>

    <template #body-content>
      <form class="space-y-4 bg-white" @submit.prevent="submit">
        <div v-if="errorMessage" role="alert" class="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
          {{ errorMessage }}
        </div>

        <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <label class="block space-y-1 sm:col-span-2">
            <span class="text-sm font-medium text-ink-gray-8">{{ __('Salesperson') }} *</span>
            <select
              v-model="form.salesperson"
              :disabled="isEdit"
              class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm disabled:bg-surface-gray-1"
            >
              <option value="">{{ __('Select Salesperson') }}</option>
              <option v-for="sp in salespeople" :key="sp.value" :value="sp.value">
                {{ sp.label }}
              </option>
            </select>
          </label>

          <label class="block space-y-1">
            <span class="text-sm font-medium text-ink-gray-8">{{ __('Period Type') }} *</span>
            <select
              v-model="form.period_type"
              :disabled="isEdit"
              class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm disabled:bg-surface-gray-1"
              @change="onPeriodTypeChange"
            >
              <option v-for="pt in periodTypes" :key="pt" :value="pt">{{ __(pt) }}</option>
            </select>
          </label>

          <label class="block space-y-1">
            <span class="text-sm font-medium text-ink-gray-8">{{ __('Target Metric') }} *</span>
            <select
              v-model="form.target_metric"
              :disabled="isEdit"
              class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm disabled:bg-surface-gray-1"
            >
              <option v-for="m in targetMetrics" :key="m" :value="m">{{ __(m) }}</option>
            </select>
          </label>

          <label class="block space-y-1">
            <span class="text-sm font-medium text-ink-gray-8">{{ __('Year') }} *</span>
            <input
              v-model.number="form.year"
              type="number"
              min="2020"
              max="2100"
              :disabled="isEdit"
              class="h-9 w-full rounded-md border border-outline-gray-2 px-3 text-sm tabular-nums disabled:bg-surface-gray-1"
            />
          </label>

          <label class="block space-y-1">
            <span class="text-sm font-medium text-ink-gray-8">{{ __('Period') }} *</span>
            <select
              v-model.number="form.period_no"
              :disabled="isEdit || form.period_type === 'Yearly'"
              class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm disabled:bg-surface-gray-1"
            >
              <option v-for="no in periodNumbers" :key="no" :value="no">
                {{ formatPeriodLabel(form.period_type, form.year, no) }}
              </option>
            </select>
          </label>

          <label class="block space-y-1">
            <span class="text-sm font-medium text-ink-gray-8">{{ __('Target Amount') }} ({{ currency }}) *</span>
            <input
              v-model.number="form.target_amount"
              type="number"
              min="1"
              step="any"
              class="h-9 w-full rounded-md border border-outline-gray-2 px-3 text-sm tabular-nums"
            />
          </label>

          <label class="block space-y-1">
            <span class="text-sm font-medium text-ink-gray-8">{{ __('Target Count') }}</span>
            <input
              v-model.number="form.target_deal_count"
              type="number"
              min="0"
              step="1"
              class="h-9 w-full rounded-md border border-outline-gray-2 px-3 text-sm tabular-nums"
            />
          </label>

          <label class="flex items-center gap-2 sm:col-span-2">
            <input v-model="form.is_active" type="checkbox" class="size-4 rounded border-outline-gray-3" />
            <span class="text-sm text-ink-gray-8">{{ __('Active') }}</span>
          </label>

          <label class="block space-y-1 sm:col-span-2">
            <span class="text-sm font-medium text-ink-gray-8">{{ __('Notes') }}</span>
            <textarea
              v-model="form.notes"
              rows="2"
              class="w-full rounded-md border border-outline-gray-2 p-2.5 text-sm"
              :placeholder="__('Optional notes')"
            />
          </label>
        </div>
      </form>
    </template>

    <template #actions>
      <div class="flex w-full items-center justify-end gap-2">
        <Button variant="subtle" :label="__('Cancel')" :disabled="saving" @click="open = false" />
        <Button variant="solid" :label="isEdit ? __('Save') : __('Create Target')" :loading="saving" @click="submit" />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { Button, Dialog, call } from 'frappe-ui'
import {
  TARGET_METRICS,
  TARGET_PERIOD_TYPES,
  formatPeriodLabel,
  periodNumbersForType,
  validateSalesTargetPayload,
} from '@/utils/salesTargets'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  target: { type: Object, default: null },
  salespeople: { type: Array, default: () => [] },
  currency: { type: String, default: 'USD' },
  defaultFilters: { type: Object, default: () => ({}) },
})

const emit = defineEmits(['update:modelValue', 'saved'])

const open = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

const isEdit = computed(() => Boolean(props.target?.name))
const periodTypes = TARGET_PERIOD_TYPES
const targetMetrics = TARGET_METRICS

const now = new Date()
const form = reactive({
  name: '',
  salesperson: '',
  period_type: 'Monthly',
  year: now.getFullYear(),
  period_no: now.getMonth() + 1,
  target_metric: 'Won Deal Value',
  target_amount: 0,
  target_deal_count: 0,
  is_active: true,
  notes: '',
})

const saving = ref(false)
const errorMessage = ref('')

const periodNumbers = computed(() => periodNumbersForType(form.period_type))

function onPeriodTypeChange() {
  const valid = periodNumbersForType(form.period_type)
  if (!valid.includes(form.period_no)) {
    form.period_no = valid[0]
  }
}

watch(
  () => props.modelValue,
  (visible) => {
    if (!visible) return
    errorMessage.value = ''
    if (props.target) {
      form.name = props.target.name || ''
      form.salesperson = props.target.salesperson || ''
      form.period_type = props.target.period_type || 'Monthly'
      form.year = Number(props.target.year || now.getFullYear())
      form.period_no = Number(props.target.period_no || 1)
      form.target_metric = props.target.target_metric || 'Won Deal Value'
      form.target_amount = Number(props.target.target_amount || 0)
      form.target_deal_count = Number(props.target.target_deal_count || 0)
      form.is_active = Boolean(props.target.is_active ?? 1)
      form.notes = props.target.notes || ''
    } else {
      form.name = ''
      form.salesperson = props.salespeople[0]?.value || ''
      form.period_type = props.defaultFilters?.period_type || 'Monthly'
      form.year = Number(props.defaultFilters?.year || now.getFullYear())
      form.period_no = Number(props.defaultFilters?.period_no || now.getMonth() + 1)
      form.target_metric = props.defaultFilters?.target_metric || 'Won Deal Value'
      form.target_amount = 0
      form.target_deal_count = 0
      form.is_active = true
      form.notes = ''
    }
  }
)

async function submit() {
  const validation = validateSalesTargetPayload(form)
  if (!validation.valid) {
    const firstErr = Object.values(validation.errors)[0]
    errorMessage.value = __(firstErr)
    return
  }
  saving.value = true
  errorMessage.value = ''
  try {
    await call('doublet_crm.api.sales_targets.save_sales_target', {
      payload: {
        name: form.name || undefined,
        salesperson: form.salesperson,
        period_type: form.period_type,
        year: form.year,
        period_no: form.period_no,
        target_metric: form.target_metric,
        target_amount: form.target_amount,
        target_deal_count: form.target_deal_count || 0,
        is_active: form.is_active ? 1 : 0,
        notes: form.notes,
      },
    })
    open.value = false
    emit('saved')
  } catch (err) {
    errorMessage.value = err?.messages?.[0] || err?.message || __('Unable to save Sales Target.')
  } finally {
    saving.value = false
  }
}
</script>
