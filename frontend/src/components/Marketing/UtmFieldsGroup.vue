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
      <label class="block space-y-1">
        <span class="block text-xs font-medium text-ink-gray-7">
          {{ __('UTM Source') }} <span class="text-red-600">*</span>
        </span>
        <input
          :value="utmSource"
          type="text"
          maxlength="140"
          :list="sourceListId"
          :placeholder="__('e.g. facebook, google')"
          :disabled="disabled"
          class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm lowercase leading-normal focus:border-outline-gray-4 focus:outline-none disabled:bg-surface-gray-1"
          @input="onSourceInput"
          @blur="onSourceBlur"
        />
        <datalist :id="sourceListId">
          <option v-for="opt in UTM_SOURCE_SUGGESTIONS" :key="opt" :value="opt" />
        </datalist>
      </label>

      <label class="block space-y-1">
        <span class="block text-xs font-medium text-ink-gray-7">
          {{ __('UTM Medium') }} <span class="text-red-600">*</span>
        </span>
        <input
          :value="utmMedium"
          type="text"
          maxlength="140"
          :list="mediumListId"
          :placeholder="__('e.g. cpc, social')"
          :disabled="disabled"
          class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm lowercase leading-normal focus:border-outline-gray-4 focus:outline-none disabled:bg-surface-gray-1"
          @input="onMediumInput"
          @blur="onMediumBlur"
        />
        <datalist :id="mediumListId">
          <option v-for="opt in UTM_MEDIUM_SUGGESTIONS" :key="opt" :value="opt" />
        </datalist>
      </label>
    </div>

    <details v-if="showExtended" class="pt-1">
      <summary class="cursor-pointer text-xs font-medium text-ink-gray-6 hover:text-ink-gray-9">
        {{ __('UTM Campaign, Content & Term (Optional)') }}
      </summary>
      <div class="mt-2.5 grid grid-cols-1 gap-3 md:grid-cols-2">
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
    </details>
  </div>
</template>

<script setup>
import { ref, useId, watch } from 'vue'
import {
  UTM_MEDIUM_SUGGESTIONS,
  UTM_SOURCE_SUGGESTIONS,
  inferUtmFromSource,
  normalizeUtmValue,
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

const uid = useId ? useId() : Math.random().toString(36).slice(2, 8)
const sourceListId = `utm-source-list-${uid}`
const mediumListId = `utm-medium-list-${uid}`

const userEditedSource = ref(false)
const userEditedMedium = ref(false)
const autoSuggested = ref(false)

function onSourceInput(event) {
  userEditedSource.value = true
  autoSuggested.value = false
  emit('update:utmSource', event.target.value)
}

function onSourceBlur(event) {
  emit('update:utmSource', normalizeUtmValue(event.target.value))
}

function onMediumInput(event) {
  userEditedMedium.value = true
  autoSuggested.value = false
  emit('update:utmMedium', event.target.value)
}

function onMediumBlur(event) {
  emit('update:utmMedium', normalizeUtmValue(event.target.value))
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
