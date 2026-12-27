<template>
  <Popover v-model:show="open" class="inline-block w-full" placement="bottom-start">
    <template #target="{ togglePopover }">
      <div
        :class="[
          'dt-datepicker-trigger flex h-9 w-full min-w-0 items-center gap-1.5 rounded-lg border border-outline-gray-2 bg-surface-white px-2.5 text-sm leading-normal transition-colors',
          disabled
            ? 'cursor-not-allowed opacity-60'
            : 'hover:border-[var(--dt-royal)] focus-within:border-[var(--dt-royal)] focus-within:ring-2 focus-within:ring-[var(--dt-royal)]/20',
          customClass,
        ]"
      >
        <input
          v-model="draftText"
          type="text"
          :disabled="disabled"
          :aria-label="ariaLabel || placeholder || __('Select date')"
          :placeholder="placeholder || expectedPlaceholder"
          class="min-w-0 flex-1 border-0 bg-transparent p-0 text-sm tabular-nums text-ink-gray-9 placeholder:text-ink-gray-4 focus:outline-none focus:ring-0"
          @focus="onFocus"
          @blur="commitTyped"
          @keydown.enter.prevent="commitTyped"
        />
        <button
          v-if="modelValue && !disabled && clearable"
          type="button"
          class="inline-flex h-4 w-4 shrink-0 items-center justify-center rounded text-ink-gray-4 hover:text-ink-gray-8"
          :aria-label="__('Clear Selection')"
          @click.stop="clearValue"
        >
          <FeatherIcon name="x" class="h-3.5 w-3.5" />
        </button>
        <button
          type="button"
          :disabled="disabled"
          class="inline-flex h-5 w-5 shrink-0 items-center justify-center rounded text-ink-gray-5 hover:text-[var(--dt-royal)]"
          :aria-label="__('Select date')"
          @click.stop="() => !disabled && togglePopover()"
        >
          <FeatherIcon name="calendar" class="h-4 w-4" />
        </button>
      </div>
    </template>

    <template #body="{ close }">
      <div
        class="dt-datepicker-popover mt-1 w-[280px] max-w-[calc(100vw-2rem)] rounded-xl border border-outline-gray-2 bg-surface-white p-3 text-sm shadow-md"
        @click.stop
      >
        <!-- Header: Quick Month/Year navigation -->
        <div class="mb-2 flex items-center justify-between gap-1">
          <button
            type="button"
            class="inline-flex h-7 w-7 items-center justify-center rounded-md text-ink-gray-6 hover:bg-surface-gray-2 hover:text-ink-gray-9"
            :aria-label="__('Previous month')"
            @click="shiftMonth(-1)"
          >
            <FeatherIcon name="chevron-left" class="h-4 w-4" />
          </button>
          <div class="flex items-center gap-1">
            <select
              v-model.number="viewMonth"
              class="dt-filter-select !h-7 !py-0 !pl-2 !pr-6 rounded-md border border-outline-gray-2 bg-surface-white text-xs font-semibold text-ink-gray-9"
              :aria-label="__('Select month')"
            >
              <option v-for="(m, idx) in monthNames" :key="idx" :value="idx">{{ m }}</option>
            </select>
            <select
              v-model.number="viewYear"
              class="dt-filter-select !h-7 !py-0 !pl-2 !pr-6 rounded-md border border-outline-gray-2 bg-surface-white text-xs font-semibold tabular-nums text-ink-gray-9"
              :aria-label="__('Select year')"
            >
              <option v-for="y in yearOptions" :key="y" :value="y">{{ y }}</option>
            </select>
          </div>
          <button
            type="button"
            class="inline-flex h-7 w-7 items-center justify-center rounded-md text-ink-gray-6 hover:bg-surface-gray-2 hover:text-ink-gray-9"
            :aria-label="__('Next month')"
            @click="shiftMonth(1)"
          >
            <FeatherIcon name="chevron-right" class="h-4 w-4" />
          </button>
        </div>

        <!-- Weekday labels -->
        <div class="mb-1 grid grid-cols-7 gap-0.5 text-center text-[11px] font-medium text-ink-gray-5">
          <span v-for="wd in weekDays" :key="wd" class="py-1">{{ wd }}</span>
        </div>

        <!-- Calendar grid -->
        <div class="grid grid-cols-7 gap-0.5">
          <button
            v-for="cell in calendarCells"
            :key="cell.iso"
            type="button"
            class="inline-flex h-8 w-full items-center justify-center rounded-lg text-xs tabular-nums transition-colors"
            :class="[
              cell.isSelected
                ? 'bg-[var(--dt-royal)] font-semibold text-white'
                : cell.isToday
                  ? 'border border-[var(--dt-royal)] font-semibold text-[var(--dt-royal)] hover:bg-surface-gray-2'
                  : cell.inMonth
                    ? 'text-ink-gray-9 hover:bg-surface-gray-2'
                    : 'text-ink-gray-4 hover:bg-surface-gray-1',
            ]"
            @click="selectDay(cell.iso, close)"
          >
            {{ cell.day }}
          </button>
        </div>

        <!-- Optional time selector for datetime mode -->
        <div v-if="isDateTime" class="mt-2.5 flex items-center justify-between gap-2 border-t border-outline-gray-2 pt-2.5">
          <span class="text-xs font-medium text-ink-gray-6">{{ __('Time') }}</span>
          <div class="flex items-center gap-1">
            <select
              v-model="timeHour"
              class="dt-filter-select h-8 rounded-md border border-outline-gray-2 bg-surface-white text-xs tabular-nums"
              @change="emitDateTime()"
            >
              <option v-for="h in hours" :key="h" :value="h">{{ h }}</option>
            </select>
            <span class="text-xs text-ink-gray-5">:</span>
            <select
              v-model="timeMinute"
              class="dt-filter-select h-8 rounded-md border border-outline-gray-2 bg-surface-white text-xs tabular-nums"
              @change="emitDateTime()"
            >
              <option v-for="m in minutes" :key="m" :value="m">{{ m }}</option>
            </select>
          </div>
        </div>

        <!-- Footer quick actions -->
        <div class="mt-2.5 flex items-center justify-between border-t border-outline-gray-1 pt-2">
          <button
            type="button"
            class="rounded-md px-2 py-1 text-xs font-medium text-[var(--dt-royal)] hover:bg-surface-gray-2"
            @click="selectToday(close)"
          >
            {{ __('Today') }}
          </button>
          <div class="flex items-center gap-1">
            <button
              v-if="clearable"
              type="button"
              class="rounded-md px-2 py-1 text-xs text-ink-gray-6 hover:bg-surface-gray-2"
              @click="clearValue(); close()"
            >
              {{ __('Clear Selection') }}
            </button>
            <button
              v-if="isDateTime"
              type="button"
              class="rounded-md bg-[var(--dt-royal)] px-2.5 py-1 text-xs font-medium text-white"
              @click="close()"
            >
              {{ __('Done') }}
            </button>
          </div>
        </div>
      </div>
    </template>
  </Popover>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { FeatherIcon, Popover } from 'frappe-ui'
import { useDatePreferences } from '@/composables/useDatePreferences'

const props = defineProps({
  modelValue: { type: [String, Number, null], default: '' },
  mode: { type: String, default: 'date' }, // 'date' | 'datetime'
  placeholder: { type: String, default: '' },
  ariaLabel: { type: String, default: '' },
  disabled: { type: Boolean, default: false },
  clearable: { type: Boolean, default: true },
  customClass: { type: String, default: '' },
  min: { type: String, default: '' },
  max: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue', 'change'])
const { dateFormat, timeFormat, formatDateByPref, formatDateTimeByPref } = useDatePreferences()

const open = ref(false)
const isFocused = ref(false)
const isDateTime = computed(() => props.mode === 'datetime')
const weekDays = ['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN']
const monthNames = Array.from({ length: 12 }, (_, i) => `Tháng ${i + 1}`)
const yearOptions = Array.from({ length: 36 }, (_, i) => 2000 + i)
const hours = Array.from({ length: 24 }, (_, i) => String(i).padStart(2, '0'))
const minutes = Array.from({ length: 12 }, (_, i) => String(i * 5).padStart(2, '0'))

const expectedPlaceholder = computed(() =>
  isDateTime.value ? `${dateFormat.value} HH:mm` : dateFormat.value
)

function parseIso(val) {
  if (!val) return null
  const s = String(val).trim()
  const m = s.match(/^(\d{4})-(\d{2})-(\d{2})(?:[T\s](\d{2}):(\d{2}))?/)
  if (!m) return null
  return {
    year: Number(m[1]),
    month: Number(m[2]) - 1,
    day: Number(m[3]),
    hour: m[4] || '09',
    minute: m[5] || '00',
  }
}

function toIsoDate(y, m, d) {
  return `${y}-${String(m + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}`
}

function formatForDisplay(val) {
  if (!val) return ''
  return isDateTime.value
    ? formatDateTimeByPref(val, dateFormat.value, timeFormat.value)
    : formatDateByPref(val, dateFormat.value)
}

function parseUserInput(raw) {
  const s = String(raw || '').trim()
  if (!s) return ''
  // Extract optional time
  let hh = timeHour.value || '09'
  let min = timeMinute.value || '00'
  const tm = s.match(/\s+(\d{1,2}):(\d{2})(?:\s*(AM|PM))?$/i)
  let datePart = s
  if (tm) {
    let h = Number(tm[1])
    const m = Number(tm[2])
    const mer = (tm[3] || '').toUpperCase()
    if (mer === 'PM' && h < 12) h += 12
    if (mer === 'AM' && h === 12) h = 0
    if (h >= 0 && h <= 23 && m >= 0 && m <= 59) {
      hh = String(h).padStart(2, '0')
      min = String(m).padStart(2, '0')
    }
    datePart = s.slice(0, tm.index).trim()
  }
  let y = 0, mo = 0, d = 0
  const isoM = datePart.match(/^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$/)
  const slashM = datePart.match(/^(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})$/)
  if (isoM) {
    y = Number(isoM[1]); mo = Number(isoM[2]); d = Number(isoM[3])
  } else if (slashM) {
    if (dateFormat.value === 'MM/DD/YYYY') {
      mo = Number(slashM[1]); d = Number(slashM[2]); y = Number(slashM[3])
    } else {
      d = Number(slashM[1]); mo = Number(slashM[2]); y = Number(slashM[3])
    }
  } else {
    return null
  }
  if (mo < 1 || mo > 12 || d < 1 || d > 31 || y < 1900 || y > 2200) return null
  const test = new Date(y, mo - 1, d)
  if (test.getFullYear() !== y || test.getMonth() !== mo - 1 || test.getDate() !== d) return null
  const iso = toIsoDate(y, mo - 1, d)
  return isDateTime.value ? `${iso}T${hh}:${min}` : iso
}

const today = new Date()
const todayIso = toIsoDate(today.getFullYear(), today.getMonth(), today.getDate())

const initial = parseIso(props.modelValue)
const viewYear = ref(initial ? initial.year : today.getFullYear())
const viewMonth = ref(initial ? initial.month : today.getMonth())
const timeHour = ref(initial ? initial.hour : '09')
const timeMinute = ref(initial ? initial.minute : '00')
const draftText = ref(formatForDisplay(props.modelValue))

watch(
  () => [props.modelValue, dateFormat.value, timeFormat.value],
  ([next]) => {
    const parsed = parseIso(next)
    if (parsed) {
      viewYear.value = parsed.year
      viewMonth.value = parsed.month
      if (isDateTime.value) {
        timeHour.value = parsed.hour
        timeMinute.value = parsed.minute
      }
    }
    if (!isFocused.value) {
      draftText.value = formatForDisplay(next)
    }
  }
)

function onFocus() {
  isFocused.value = true
}

function commitTyped() {
  isFocused.value = false
  if (!draftText.value.trim()) {
    if (props.modelValue) emitValue('')
    return
  }
  const parsed = parseUserInput(draftText.value)
  if (parsed !== null) {
    emitValue(parsed)
    draftText.value = formatForDisplay(parsed)
  } else {
    // Revert invalid input safely
    draftText.value = formatForDisplay(props.modelValue)
  }
}

const selectedDateIso = computed(() => {
  const p = parseIso(props.modelValue)
  return p ? toIsoDate(p.year, p.month, p.day) : ''
})

const monthLabel = computed(() => `Tháng ${viewMonth.value + 1}, ${viewYear.value}`)

const calendarCells = computed(() => {
  const first = new Date(viewYear.value, viewMonth.value, 1)
  const startDow = (first.getDay() + 6) % 7
  const daysInMonth = new Date(viewYear.value, viewMonth.value + 1, 0).getDate()
  const prevMonthDays = new Date(viewYear.value, viewMonth.value, 0).getDate()

  const cells = []
  for (let i = startDow - 1; i >= 0; i--) {
    const d = prevMonthDays - i
    const dt = new Date(viewYear.value, viewMonth.value - 1, d)
    const iso = toIsoDate(dt.getFullYear(), dt.getMonth(), dt.getDate())
    cells.push({ day: d, iso, inMonth: false, isToday: iso === todayIso, isSelected: iso === selectedDateIso.value })
  }
  for (let d = 1; d <= daysInMonth; d++) {
    const iso = toIsoDate(viewYear.value, viewMonth.value, d)
    cells.push({ day: d, iso, inMonth: true, isToday: iso === todayIso, isSelected: iso === selectedDateIso.value })
  }
  const rem = (7 - (cells.length % 7)) % 7
  for (let d = 1; d <= rem; d++) {
    const dt = new Date(viewYear.value, viewMonth.value + 1, d)
    const iso = toIsoDate(dt.getFullYear(), dt.getMonth(), dt.getDate())
    cells.push({ day: d, iso, inMonth: false, isToday: iso === todayIso, isSelected: iso === selectedDateIso.value })
  }
  return cells
})

function shiftMonth(delta) {
  const dt = new Date(viewYear.value, viewMonth.value + delta, 1)
  viewYear.value = dt.getFullYear()
  viewMonth.value = dt.getMonth()
}

function emitValue(val) {
  emit('update:modelValue', val)
  emit('change', val)
  draftText.value = formatForDisplay(val)
}

function emitDateTime(dateIso = selectedDateIso.value || todayIso) {
  emitValue(`${dateIso}T${timeHour.value}:${timeMinute.value}`)
}

function selectDay(iso, close) {
  if (isDateTime.value) {
    emitDateTime(iso)
  } else {
    emitValue(iso)
    if (typeof close === 'function') close()
    open.value = false
  }
}

function selectToday(close) {
  viewYear.value = today.getFullYear()
  viewMonth.value = today.getMonth()
  selectDay(todayIso, close)
}

function clearValue() {
  emitValue('')
}
</script>
