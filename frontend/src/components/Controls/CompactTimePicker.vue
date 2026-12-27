<template>
  <Popover v-model:show="open" class="inline-block w-full" placement="bottom-start">
    <template #target="{ togglePopover }">
      <button
        type="button"
        :disabled="disabled"
        class="dt-datepicker-trigger flex h-9 w-full items-center justify-between gap-2 rounded-lg border border-outline-gray-2 bg-surface-white px-3 text-left text-sm tabular-nums text-ink-gray-9 shadow-sm transition-colors hover:border-[var(--dt-royal)] disabled:cursor-not-allowed disabled:opacity-60"
        @click="() => !disabled && togglePopover()"
      >
        <span>{{ displayValue }}</span>
        <FeatherIcon name="clock" class="size-4 shrink-0 text-ink-gray-5" />
      </button>
    </template>

    <template #body="{ close }">
      <div
        class="z-[70] mt-1 w-64 rounded-xl border border-outline-gray-2 bg-surface-white p-3 text-sm shadow-lg"
        @click.stop
      >
        <div class="mb-2 flex items-center justify-between">
          <span class="text-xs font-semibold text-ink-gray-7">{{ __('Chọn giờ') }}</span>
          <span class="rounded bg-surface-gray-1 px-2 py-0.5 text-xs font-semibold tabular-nums text-ink-gray-9">{{ displayValue }}</span>
        </div>

        <div class="mb-2.5 flex flex-wrap gap-1">
          <button
            v-for="preset in presets"
            :key="preset"
            type="button"
            class="rounded-md border px-2 py-0.5 text-xs tabular-nums transition"
            :class="displayValue === preset
              ? 'border-[var(--dt-royal)] bg-[var(--dt-royal)] text-white'
              : 'border-outline-gray-2 bg-surface-gray-1 text-ink-gray-7 hover:border-[var(--dt-royal)]'"
            @click="pick(preset, close)"
          >
            {{ preset }}
          </button>
        </div>

        <div class="grid grid-cols-6 gap-1 border-t border-outline-gray-1 pt-2">
          <button
            v-for="h in hours"
            :key="h"
            type="button"
            class="rounded py-1 text-center text-xs tabular-nums transition"
            :class="currentHour === h
              ? 'bg-[var(--dt-royal)] font-semibold text-white'
              : 'text-ink-gray-8 hover:bg-surface-gray-2'"
            @click="setHour(h)"
          >
            {{ h }}
          </button>
        </div>

        <div class="mt-2 grid grid-cols-4 gap-1 border-t border-outline-gray-1 pt-2">
          <button
            v-for="m in minutes"
            :key="m"
            type="button"
            class="rounded border py-1 text-center text-xs tabular-nums transition"
            :class="currentMinute === m
              ? 'border-[var(--dt-royal)] bg-blue-50 font-semibold text-[var(--dt-royal)]'
              : 'border-outline-gray-2 text-ink-gray-7 hover:bg-surface-gray-1'"
            @click="setMinute(m, close)"
          >
            :{{ m }}
          </button>
        </div>
      </div>
    </template>
  </Popover>
</template>

<script setup>
import { computed, ref } from 'vue'
import { FeatherIcon, Popover } from 'frappe-ui'

const props = defineProps({
  modelValue: { type: String, default: '08:00' },
  disabled: { type: Boolean, default: false },
})
const emit = defineEmits(['update:modelValue'])
const open = ref(false)

const hours = Array.from({ length: 24 }, (_, i) => String(i).padStart(2, '0'))
const minutes = ['00', '15', '30', '45']
const presets = ['08:00', '08:30', '12:00', '17:30', '18:00', '22:00']

const parts = computed(() => {
  const m = String(props.modelValue || '08:00').match(/^(\d{1,2}):(\d{1,2})/)
  return {
    h: (m ? m[1] : '08').padStart(2, '0'),
    m: (m ? m[2] : '00').padStart(2, '0'),
  }
})
const currentHour = computed(() => parts.value.h)
const currentMinute = computed(() => parts.value.m)
const displayValue = computed(() => `${parts.value.h}:${parts.value.m}`)

function pick(val, close) {
  emit('update:modelValue', val)
  close?.()
}
function setHour(h) {
  emit('update:modelValue', `${h}:${currentMinute.value}`)
}
function setMinute(m, close) {
  emit('update:modelValue', `${currentHour.value}:${m}`)
  close?.()
}
</script>
