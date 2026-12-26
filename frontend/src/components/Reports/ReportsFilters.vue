<template>
  <section class="rounded-xl border border-outline-gray-2 bg-surface-white p-4" :aria-label="__('Report filters')">
    <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_minmax(0,1.2fr)_11rem] lg:items-start">
      <div class="min-w-0">
        <label class="block">
          <span class="mb-1.5 block text-sm font-medium leading-5 text-ink-gray-7">{{ __('Start Date') }}</span>
          <div class="relative flex items-center">
            <input
              v-model="startDisplay"
              type="text"
              inputmode="numeric"
              maxlength="10"
              placeholder="dd/mm/yyyy"
              :aria-label="__('Start Date')"
              class="h-9 w-full rounded border border-outline-gray-2 bg-surface-white pl-3 pr-9 text-sm tabular-nums text-ink-gray-9"
              :disabled="loading"
              @input="onDateTextInput('start', $event.target.value)"
              @blur="onDateTextBlur('start')"
            />
            <button
              type="button"
              class="absolute right-1.5 inline-flex h-7 w-7 items-center justify-center rounded text-ink-gray-5 hover:bg-surface-gray-1 hover:text-ink-gray-8 disabled:opacity-50"
              :aria-label="__('Choose start date')"
              :disabled="loading"
              @click="openNativePicker(startPickerRef)"
            >
              <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                <rect x="3" y="4" width="18" height="18" rx="2" ry="2" />
                <line x1="16" y1="2" x2="16" y2="6" />
                <line x1="8" y1="2" x2="8" y2="6" />
                <line x1="3" y1="10" x2="21" y2="10" />
              </svg>
            </button>
            <input
              ref="startPickerRef"
              :value="startDate"
              type="date"
              tabindex="-1"
              aria-hidden="true"
              class="pointer-events-none absolute right-0 top-0 h-9 w-8 opacity-0"
              :disabled="loading"
              @input="onNativeDatePick('start', $event.target.value)"
            />
          </div>
        </label>
      </div>
      <div class="min-w-0">
        <label class="block">
          <span class="mb-1.5 block text-sm font-medium leading-5 text-ink-gray-7">{{ __('End Date') }}</span>
          <div class="relative flex items-center">
            <input
              v-model="endDisplay"
              type="text"
              inputmode="numeric"
              maxlength="10"
              placeholder="dd/mm/yyyy"
              :aria-label="__('End Date')"
              class="h-9 w-full rounded border border-outline-gray-2 bg-surface-white pl-3 pr-9 text-sm tabular-nums text-ink-gray-9"
              :disabled="loading"
              @input="onDateTextInput('end', $event.target.value)"
              @blur="onDateTextBlur('end')"
            />
            <button
              type="button"
              class="absolute right-1.5 inline-flex h-7 w-7 items-center justify-center rounded text-ink-gray-5 hover:bg-surface-gray-1 hover:text-ink-gray-8 disabled:opacity-50"
              :aria-label="__('Choose end date')"
              :disabled="loading"
              @click="openNativePicker(endPickerRef)"
            >
              <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                <rect x="3" y="4" width="18" height="18" rx="2" ry="2" />
                <line x1="16" y1="2" x2="16" y2="6" />
                <line x1="8" y1="2" x2="8" y2="6" />
                <line x1="3" y1="10" x2="21" y2="10" />
              </svg>
            </button>
            <input
              ref="endPickerRef"
              :value="endDate"
              type="date"
              tabindex="-1"
              aria-hidden="true"
              class="pointer-events-none absolute right-0 top-0 h-9 w-8 opacity-0"
              :disabled="loading"
              @input="onNativeDatePick('end', $event.target.value)"
            />
          </div>
        </label>
      </div>
      <div class="min-w-0">
        <label class="block">
          <span class="mb-1.5 block text-sm font-medium leading-5 text-ink-gray-7">{{ __(personLabel) }}</span>
          <select
            :value="salesperson"
            class="dt-filter-select h-9 w-full rounded border border-outline-gray-2 bg-surface-white text-sm text-ink-gray-9"
            :disabled="loading || !salespersonSupported"
            @change="$emit('update:salesperson', $event.target.value)"
          >
            <option value="">{{ __(allPeopleLabel) }}</option>
            <option v-for="option in salespersonOptions" :key="option.value" :value="option.value">
              {{ option.label }}
            </option>
          </select>
        </label>
        <span v-if="!salespersonSupported && personUnsupportedText" class="mt-1.5 block text-xs text-ink-gray-5">
          {{ __(personUnsupportedText) }}
        </span>
      </div>
      <div class="flex flex-nowrap gap-2 lg:pt-[26px]">
        <Button class="h-9 w-24 shrink-0" variant="solid" :label="__('Apply')" :aria-busy="loading" :aria-disabled="loading || Boolean(validationError)" :disabled="Boolean(validationError)" @click="apply" />
        <Button class="h-9 w-16 shrink-0" :label="__('Reset')" :aria-disabled="loading" @click="reset" />
      </div>
    </div>

    <div class="mt-3 flex flex-wrap items-center gap-2">
      <span class="text-xs font-medium text-ink-gray-5">{{ __('Presets') }}:</span>
      <button
        v-for="preset in presets"
        :key="preset.value"
        type="button"
        class="rounded-md bg-surface-gray-2 px-2.5 py-1 text-xs font-medium text-ink-gray-7 hover:bg-surface-gray-3 disabled:cursor-not-allowed disabled:opacity-50"
        :disabled="loading"
        @click="setPreset(preset.value)"
      >
        {{ __(preset.label) }}
      </button>
    </div>
    <div v-if="showCompare || teamUnsupportedReason" class="mt-3 flex flex-wrap items-center justify-between gap-3 border-t border-outline-gray-1 pt-3">
      <label v-if="showCompare" class="inline-flex items-center gap-2 text-sm text-ink-gray-7">
        <input
          :checked="comparePrevious"
          type="checkbox"
          class="size-4 rounded border-outline-gray-3"
          :disabled="loading"
          @change="$emit('update:comparePrevious', $event.target.checked)"
        />
        {{ __('Compare with immediately preceding equal-length period') }}
      </label>
      <span v-if="teamUnsupportedReason" class="text-xs text-ink-gray-5" role="status">
        {{ teamUnsupportedReason }}
      </span>
    </div>
    <p v-if="validationError" class="mt-2 text-sm text-ink-red-3">{{ __(validationError) }}</p>
    <ReportActions
      v-if="reportKey"
      class="mt-3"
      :report-key="reportKey"
      :filters="exportFilters"
      :enabled="exportEnabled"
      :export-format="exportFormat"
      @restore="$emit('restore', $event)"
    />
  </section>
</template>

<script setup>
import { computed, ref, watch } from 'vue'

import ReportActions from '@/components/Reports/ReportActions.vue'
import { formatDisplayDate, parseDisplayDate, reportDateError, reportDatePreset } from '@/utils/reportFilters'

const props = defineProps({
  startDate: { type: String, required: true },
  endDate: { type: String, required: true },
  salesperson: { type: String, default: '' },
  salespersonOptions: { type: Array, default: () => [] },
  salespersonSupported: { type: Boolean, default: true },
  personLabel: { type: String, default: 'Salesperson (Deal Owner)' },
  allPeopleLabel: { type: String, default: 'All salespeople' },
  personUnsupportedText: { type: String, default: 'Deal ownership is unavailable with your permissions.' },
  showCompare: { type: Boolean, default: true },
  comparePrevious: { type: Boolean, default: false },
  teamUnsupportedReason: { type: String, default: '' },
  loading: { type: Boolean, default: false },
  reportKey: { type: String, default: '' },
  exportFilters: { type: Object, default: () => ({}) },
  exportEnabled: { type: Boolean, default: false },
  exportFormat: { type: String, default: 'csv' },
})
const emit = defineEmits([
  'update:startDate',
  'update:endDate',
  'update:salesperson',
  'update:comparePrevious',
  'apply',
  'reset',
  'restore',
])

const presets = [
  { value: '7-days', label: '7 days' },
  { value: '30-days', label: '30 days' },
  { value: 'this-month', label: 'This month' },
  { value: 'previous-month', label: 'Previous month' },
  { value: 'this-quarter', label: 'This quarter' },
  { value: 'previous-quarter', label: 'Previous quarter' },
]

const validationError = computed(() => reportDateError(props.startDate, props.endDate))
const startPickerRef = ref(null)
const endPickerRef = ref(null)
const startDisplay = ref(formatDisplayDate(props.startDate))
const endDisplay = ref(formatDisplayDate(props.endDate))

watch(() => props.startDate, (next) => {
  startDisplay.value = formatDisplayDate(next)
})

watch(() => props.endDate, (next) => {
  endDisplay.value = formatDisplayDate(next)
})

function onDateTextInput(which, value) {
  const parsed = parseDisplayDate(value)
  if (parsed === null) return
  emit(which === 'start' ? 'update:startDate' : 'update:endDate', parsed)
}

function onDateTextBlur(which) {
  const raw = which === 'start' ? startDisplay.value : endDisplay.value
  const parsed = parseDisplayDate(raw)
  if (parsed) {
    const formatted = formatDisplayDate(parsed)
    if (which === 'start') {
      startDisplay.value = formatted
      emit('update:startDate', parsed)
    } else {
      endDisplay.value = formatted
      emit('update:endDate', parsed)
    }
  } else {
    if (which === 'start') startDisplay.value = formatDisplayDate(props.startDate)
    else endDisplay.value = formatDisplayDate(props.endDate)
  }
}

function onNativeDatePick(which, iso) {
  if (!iso) return
  if (which === 'start') {
    startDisplay.value = formatDisplayDate(iso)
    emit('update:startDate', iso)
  } else {
    endDisplay.value = formatDisplayDate(iso)
    emit('update:endDate', iso)
  }
}

function openNativePicker(inputEl) {
  if (!inputEl) return
  if (typeof inputEl.showPicker === 'function') {
    try {
      inputEl.showPicker()
      return
    } catch {
      // Fallback for browsers without showPicker support
    }
  }
  inputEl.focus()
  inputEl.click()
}

function setPreset(preset) {
  const range = reportDatePreset(preset)
  emit('update:startDate', range.startDate)
  emit('update:endDate', range.endDate)
}

function apply() {
  if (props.loading || validationError.value) return
  emit('apply')
}

function reset() {
  if (props.loading) return
  emit('reset')
}
</script>
