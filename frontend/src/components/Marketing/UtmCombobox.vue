<template>
  <div ref="rootRef" class="relative">
    <div class="relative flex items-center">
      <input
        ref="inputRef"
        :value="modelValue"
        type="text"
        maxlength="140"
        autocomplete="off"
        role="combobox"
        :aria-expanded="open"
        aria-autocomplete="list"
        :placeholder="placeholder"
        :disabled="disabled"
        class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white pl-3 pr-14 text-sm lowercase leading-normal text-ink-gray-9 focus:border-outline-gray-4 focus:outline-none disabled:bg-surface-gray-1"
        @focus="openDropdown"
        @click="openDropdown"
        @input="onInput"
        @blur="onBlur"
        @keydown.escape="open = false"
        @keydown.down.prevent="open = true"
      />
      <div class="absolute right-1.5 flex items-center gap-0.5">
        <button
          v-if="modelValue && !disabled"
          type="button"
          class="inline-flex size-6 items-center justify-center rounded text-ink-gray-5 hover:bg-surface-gray-2 hover:text-ink-gray-9"
          :aria-label="__('Clear')"
          :title="__('Clear')"
          @mousedown.prevent="clearValue"
        >
          <FeatherIcon name="x" class="size-3.5" aria-hidden="true" />
        </button>
        <button
          type="button"
          :disabled="disabled"
          class="inline-flex size-6 items-center justify-center rounded text-ink-gray-5 hover:bg-surface-gray-2 hover:text-ink-gray-9 disabled:cursor-not-allowed disabled:opacity-50"
          :aria-label="open ? __('Close options') : __('Show options')"
          @mousedown.prevent="toggleDropdown"
        >
          <FeatherIcon
            :name="open ? 'chevron-up' : 'chevron-down'"
            class="size-3.5"
            aria-hidden="true"
          />
        </button>
      </div>
    </div>

    <div
      v-if="open && !disabled"
      role="listbox"
      class="absolute left-0 right-0 z-50 mt-1 max-h-56 overflow-y-auto rounded-lg border border-outline-gray-2 bg-white py-1 shadow-lg"
    >
      <template v-if="suggestedOptions.length">
        <div class="px-3 py-1 text-[11px] font-semibold uppercase tracking-wide text-blue-700">
          {{ __('Suggested') }}
        </div>
        <button
          v-for="opt in suggestedOptions"
          :key="`s-${opt}`"
          type="button"
          role="option"
          :aria-selected="normalizedCurrent === opt"
          class="flex w-full items-center justify-between px-3 py-1.5 text-left text-sm lowercase transition-colors hover:bg-blue-50"
          :class="normalizedCurrent === opt ? 'bg-blue-50/70 font-medium text-blue-800' : 'text-ink-gray-9'"
          @mousedown.prevent="selectOption(opt)"
        >
          <span>{{ opt }}</span>
          <FeatherIcon
            v-if="normalizedCurrent === opt"
            name="check"
            class="size-3.5 shrink-0 text-blue-600"
            aria-hidden="true"
          />
        </button>
      </template>

      <template v-if="otherOptions.length">
        <div
          v-if="suggestedOptions.length"
          class="mt-1 border-t border-outline-gray-1 px-3 pb-1 pt-1.5 text-[11px] font-semibold uppercase tracking-wide text-ink-gray-5"
        >
          {{ __('Other') }}
        </div>
        <button
          v-for="opt in otherOptions"
          :key="`o-${opt}`"
          type="button"
          role="option"
          :aria-selected="normalizedCurrent === opt"
          class="flex w-full items-center justify-between px-3 py-1.5 text-left text-sm lowercase transition-colors hover:bg-surface-gray-1"
          :class="normalizedCurrent === opt ? 'bg-surface-gray-1 font-medium text-ink-gray-9' : 'text-ink-gray-8'"
          @mousedown.prevent="selectOption(opt)"
        >
          <span>{{ opt }}</span>
          <FeatherIcon
            v-if="normalizedCurrent === opt"
            name="check"
            class="size-3.5 shrink-0 text-ink-gray-7"
            aria-hidden="true"
          />
        </button>
      </template>

      <div
        v-if="!suggestedOptions.length && !otherOptions.length"
        class="px-3 py-2 text-xs text-ink-gray-5"
      >
        {{ __('Type a custom value') }}
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { FeatherIcon } from 'frappe-ui'
import { normalizeUtmValue } from '@/utils/marketingAttribution'

const props = defineProps({
  modelValue: { type: String, default: '' },
  suggestedOptions: { type: Array, default: () => [] },
  otherOptions: { type: Array, default: () => [] },
  placeholder: { type: String, default: '' },
  disabled: { type: Boolean, default: false },
})

const emit = defineEmits(['update:modelValue', 'select', 'clear', 'blur'])

const rootRef = ref(null)
const inputRef = ref(null)
const open = ref(false)

const normalizedCurrent = computed(() => normalizeUtmValue(props.modelValue))

function openDropdown() {
  if (props.disabled) return
  open.value = true
}

function toggleDropdown() {
  if (props.disabled) return
  open.value = !open.value
  if (open.value) inputRef.value?.focus()
}

function onInput(event) {
  open.value = true
  emit('update:modelValue', event.target.value)
}

function onBlur(event) {
  const normalized = normalizeUtmValue(event.target.value)
  emit('update:modelValue', normalized)
  emit('blur', normalized)
}

function selectOption(opt) {
  emit('update:modelValue', opt)
  emit('select', opt)
  open.value = false
}

function clearValue() {
  emit('update:modelValue', '')
  emit('clear')
  open.value = true
  inputRef.value?.focus()
}

function handleOutsideClick(event) {
  if (!open.value) return
  if (rootRef.value && !rootRef.value.contains(event.target)) {
    open.value = false
  }
}

onMounted(() => {
  document.addEventListener('mousedown', handleOutsideClick)
})

onBeforeUnmount(() => {
  document.removeEventListener('mousedown', handleOutsideClick)
})
</script>
