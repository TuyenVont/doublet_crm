<template>
  <div class="space-y-3 rounded-lg border border-outline-gray-2 bg-surface-gray-1/40 p-3.5">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <span class="text-sm font-medium text-ink-gray-8">
        {{ __('UTM Tracking') }}
      </span>
      <span v-if="autoSuggested" class="text-xs text-blue-700">
        {{ __('Auto-suggested from Source') }}
      </span>
    </div>

    <div class="grid grid-cols-1 gap-3 md:grid-cols-2">
      <div class="block space-y-1">
        <span class="block text-xs font-medium text-ink-gray-7">
          {{ __('UTM Source') }} <span class="text-red-600">*</span>
        </span>
        <UtmCombobox
          :model-value="utmSource"
          :other-options="UTM_SOURCE_SUGGESTIONS"
          :placeholder="__('e.g. facebook, google')"
          :disabled="disabled"
          @update:model-value="onSourceInput"
          @select="onSourceSelect"
          @clear="onSourceClear"
          @blur="onSourceBlur"
        />
      </div>

      <div class="block space-y-1">
        <span class="block text-xs font-medium text-ink-gray-7">
          {{ __('UTM Medium') }} <span class="text-red-600">*</span>
        </span>
        <UtmCombobox
          :model-value="utmMedium"
          :suggested-options="mediumOptionGroups.suggested"
          :other-options="mediumOptionGroups.other"
          :placeholder="__('e.g. cpc, social')"
          :disabled="disabled"
          @update:model-value="onMediumInput"
          @select="onMediumSelect"
          @clear="onMediumClear"
          @blur="onMediumBlur"
        />
      </div>
    </div>

    <div v-if="showExtended" class="pt-1">
      <button
        type="button"
        class="inline-flex cursor-pointer items-center gap-1.5 text-xs font-medium text-ink-gray-6 hover:text-ink-gray-9 focus:outline-none"
        :aria-expanded="extendedOpen"
        @click="extendedOpen = !extendedOpen"
      >
        <span
          class="lucide-chevron-down h-3.5 w-3.5 shrink-0 transition-transform duration-200 ease-out"
          :class="{ 'rotate-180': extendedOpen }"
          aria-hidden="true"
        />
        <span>{{ __('UTM Campaign, Content & Term (Optional)') }}</span>
      </button>
      <div v-show="extendedOpen" class="mt-2.5 grid grid-cols-1 gap-3 md:grid-cols-2">
        <label class="block space-y-1">
          <span class="block text-xs text-ink-gray-6">{{ __('UTM Campaign') }}</span>
          <input
            :value="utmCampaign"
            type="text"
            maxlength="140"
            :disabled="disabled"
            :placeholder="__('e.g. summer-2026')"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none disabled:bg-surface-gray-1"
            @input="emit('update:utmCampaign', $event.target.value)"
          />
        </label>

        <label class="block space-y-1">
          <span class="block text-xs text-ink-gray-6">{{ __('UTM Content') }}</span>
          <input
            :value="utmContent"
            type="text"
            maxlength="140"
            :disabled="disabled"
            :placeholder="__('e.g. banner-a')"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none disabled:bg-surface-gray-1"
            @input="emit('update:utmContent', $event.target.value)"
          />
        </label>

        <label class="block space-y-1 md:col-span-2">
          <span class="block text-xs text-ink-gray-6">{{ __('UTM Term') }}</span>
          <input
            :value="utmTerm"
            type="text"
            maxlength="140"
            :disabled="disabled"
            :placeholder="__('e.g. crm software')"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none disabled:bg-surface-gray-1"
            @input="emit('update:utmTerm', $event.target.value)"
          />
        </label>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
const extendedOpen = ref(false)
import UtmCombobox from '@/components/Marketing/UtmCombobox.vue'
import {
  UTM_MEDIUM_SUGGESTIONS,
  UTM_SOURCE_SUGGESTIONS,
  getMediumOptionsForSource,
  inferUtmFromSource,
  normalizeUtmValue,
  pickDefaultMediumForSource,
} from '@/utils/marketingAttribution'

const props = defineProps({
  source: { type: String, default: '' },
  utmSource: { type: String, default: '' },
  utmMedium: { type: String, default: '' },
  utmCampaign: { type: String, default: '' },
  utmContent: { type: String, default: '' },
  utmTerm: { type: String, default: '' },
  showExtended: { type: Boolean, default: true },
  disabled: { type: Boolean, default: false },
})

const emit = defineEmits([
  'update:utmSource',
  'update:utmMedium',
  'update:utmCampaign',
  'update:utmContent',
  'update:utmTerm',
])

const userEditedSource = ref(false)
const userEditedMedium = ref(false)
const autoSuggested = ref(false)

const mediumOptionGroups = computed(() => {
  const groups = getMediumOptionsForSource(props.utmSource)
  if (!groups.suggested.length && !groups.other.length) {
    return { suggested: [], other: UTM_MEDIUM_SUGGESTIONS }
  }
  return groups
})

function applySuggestedMediumForSource(newSource, prevSource) {
  const nextMedium = pickDefaultMediumForSource(newSource, props.utmMedium, prevSource)
  if (nextMedium && nextMedium !== normalizeUtmValue(props.utmMedium)) {
    emit('update:utmMedium', nextMedium)
    autoSuggested.value = true
  }
}

function onSourceInput(val) {
  userEditedSource.value = true
  autoSuggested.value = false
  emit('update:utmSource', val)
}

function onSourceSelect(val) {
  const prev = props.utmSource
  userEditedSource.value = true
  emit('update:utmSource', val)
  applySuggestedMediumForSource(val, prev)
}

function onSourceClear() {
  userEditedSource.value = true
  autoSuggested.value = false
  emit('update:utmSource', '')
}

function onSourceBlur(val) {
  const normalized = normalizeUtmValue(val)
  const prev = props.utmSource
  emit('update:utmSource', normalized)
  if (normalized) {
    applySuggestedMediumForSource(normalized, prev)
  }
}

function onMediumInput(val) {
  userEditedMedium.value = true
  autoSuggested.value = false
  emit('update:utmMedium', val)
}

function onMediumSelect(val) {
  userEditedMedium.value = true
  autoSuggested.value = false
  emit('update:utmMedium', val)
}

function onMediumClear() {
  userEditedMedium.value = true
  autoSuggested.value = false
  emit('update:utmMedium', '')
}

function onMediumBlur(val) {
  emit('update:utmMedium', normalizeUtmValue(val))
}

watch(
  () => props.source,
  (newSource) => {
    if (!newSource) return
    const suggested = inferUtmFromSource(newSource)
    let applied = false
    if (!userEditedSource.value || !normalizeUtmValue(props.utmSource)) {
      if (suggested.utm_source) {
        emit('update:utmSource', suggested.utm_source)
        applied = true
      }
    }
    if (!userEditedMedium.value || !normalizeUtmValue(props.utmMedium)) {
      if (suggested.utm_medium) {
        emit('update:utmMedium', suggested.utm_medium)
        applied = true
      }
    }
    if (applied) autoSuggested.value = true
  }
)
</script>
