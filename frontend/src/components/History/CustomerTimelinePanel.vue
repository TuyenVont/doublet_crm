<template>
  <section class="min-w-0 flex-1 overflow-y-auto px-3 py-4 sm:px-6 sm:py-5" :aria-label="__('Unified Customer Timeline')">
    <!-- Header + Refresh -->
    <div class="mb-3 flex flex-wrap items-center justify-between gap-2">
      <div class="min-w-0">
        <h2 class="text-base font-semibold text-ink-gray-9">{{ __('Multi-Channel Timeline') }}</h2>
        <p class="mt-0.5 text-xs text-ink-gray-5">
          {{ __('Unified read-only view across Sales, Email, Zalo OA, Calls, Tasks, Notes & Appointments.') }}
        </p>
      </div>
      <Button variant="subtle" icon="refresh-cw" :label="__('Refresh')" :loading="loading" @click="load" />
    </div>

    <!-- Channel Filter Pills (mobile-native horizontal scroll) -->
    <div class="mb-4 flex items-center gap-1.5 overflow-x-auto pb-1 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden" role="tablist" :aria-label="__('Filter timeline by channel')">
      <button
        v-for="ch in TIMELINE_CHANNELS"
        :key="ch.key"
        type="button"
        role="tab"
        :aria-selected="selectedChannel === ch.key"
        class="inline-flex min-h-[34px] shrink-0 items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium transition-all duration-150 active:scale-[0.98]"
        :class="
          selectedChannel === ch.key
            ? 'border-ink-gray-9 bg-ink-gray-9 text-white shadow-sm'
            : 'border-outline-gray-2 bg-surface-white text-ink-gray-7 hover:bg-surface-gray-1'
        "
        @click="selectChannel(ch.key)"
      >
        <span>{{ __(ch.label) }}</span>
        <span
          v-if="channelCount(ch.key) !== null"
          class="rounded-full px-1.5 py-0.5 text-[11px] tabular-nums"
          :class="selectedChannel === ch.key ? 'bg-white/20 text-white' : 'bg-surface-gray-2 text-ink-gray-6'"
        >
          {{ channelCount(ch.key) }}
        </span>
      </button>
    </div>

    <!-- Restricted warning -->
    <div
      v-if="timeline && !timeline.complete"
      role="status"
      class="mb-4 flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50/70 px-3.5 py-2.5 text-xs text-amber-900"
    >
      <FeatherIcon name="shield" class="mt-0.5 size-4 shrink-0 text-amber-700" aria-hidden="true" />
      <span>
        {{ __('Some channels or linked records are restricted by your permissions.') }}
        <span v-if="timeline.restricted_channels?.length" class="font-medium">
          ({{ timeline.restricted_channels.join(', ') }})
        </span>
      </span>
    </div>

    <!-- Loading Skeleton -->
    <div v-if="loading && !timeline" class="space-y-3">
      <div v-for="n in 4" :key="n" class="h-20 animate-pulse rounded-xl border border-outline-gray-2 bg-surface-gray-1" />
    </div>

    <!-- Error -->
    <div v-else-if="error" role="alert" class="rounded-xl border border-red-200 bg-red-50/70 p-4 text-sm text-red-700">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <span>{{ error }}</span>
        <Button variant="subtle" :label="__('Retry')" @click="load" />
      </div>
    </div>

    <!-- Empty -->
    <div
      v-else-if="!items.length"
      class="flex min-h-48 flex-col items-center justify-center rounded-xl border border-dashed border-outline-gray-2 px-4 py-8 text-center"
    >
      <FeatherIcon name="clock" class="size-8 text-ink-gray-4" aria-hidden="true" />
      <p class="mt-2 text-sm font-medium text-ink-gray-7">{{ __('No timeline events found') }}</p>
      <p class="mt-1 text-xs text-ink-gray-5">{{ __('Try switching channels or creating a new activity.') }}</p>
    </div>

    <!-- Timeline List -->
    <ol v-else class="relative space-y-3 before:absolute before:bottom-3 before:left-[15px] before:top-3 before:w-px before:bg-outline-gray-2">
      <li
        v-for="item in items"
        :key="item.id"
        class="relative grid grid-cols-[32px_minmax(0,1fr)] gap-3"
      >
        <!-- Node Icon -->
        <div
          class="relative z-10 flex size-8 shrink-0 items-center justify-center rounded-full border bg-surface-white shadow-xs"
          :class="getChannelMeta(item.channel).pillClass"
        >
          <FeatherIcon :name="getChannelMeta(item.channel).icon" class="size-3.5" aria-hidden="true" />
        </div>

        <!-- Card -->
        <article class="min-w-0 rounded-xl border border-outline-gray-2 bg-surface-white p-3.5 transition-colors duration-150 hover:border-outline-gray-3">
          <div class="flex flex-wrap items-start justify-between gap-2">
            <div class="min-w-0 flex-1">
              <div class="flex flex-wrap items-center gap-1.5">
                <span
                  class="inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-medium"
                  :class="getChannelMeta(item.channel).pillClass"
                >
                  {{ __(getChannelMeta(item.channel).label) }}
                </span>
                <span
                  v-if="item.scope_doctype && item.scope_doctype !== doctype"
                  class="inline-flex max-w-[200px] items-center truncate rounded-full bg-surface-gray-2 px-2 py-0.5 text-[11px] text-ink-gray-7"
                  :title="`${item.scope_doctype}: ${item.scope_label}`"
                >
                  {{ item.scope_label || item.scope_name }}
                </span>
                <Badge v-if="item.status" :label="__(item.status)" variant="subtle" theme="gray" />
              </div>

              <h3 class="mt-1.5 break-words text-sm font-medium text-ink-gray-9">
                {{ item.title }}
              </h3>
              <p v-if="item.subtitle" class="mt-0.5 break-words text-xs text-ink-gray-6">
                {{ item.subtitle }}
              </p>
            </div>

            <div class="flex shrink-0 flex-col items-end gap-1">
              <time v-if="item.timestamp" :datetime="item.timestamp" class="text-[11px] tabular-nums text-ink-gray-5">
                {{ formatDate(item.timestamp) }}
              </time>
              <RouterLink
                v-if="resolveTimelineItemRoute(item, doctype)"
                :to="resolveTimelineItemRoute(item, doctype)"
                class="inline-flex items-center gap-1 text-xs font-medium text-blue-600 hover:underline"
              >
                <span>{{ __('Open') }}</span>
                <FeatherIcon name="arrow-up-right" class="size-3" aria-hidden="true" />
              </RouterLink>
            </div>
          </div>

          <div v-if="item.actor" class="mt-2 flex items-center gap-1.5 text-[11px] text-ink-gray-5">
            <FeatherIcon name="user" class="size-3" aria-hidden="true" />
            <span class="truncate">{{ item.actor }}</span>
          </div>
        </article>
      </li>
    </ol>
  </section>
</template>

<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { Badge, Button, FeatherIcon, call } from 'frappe-ui'
import { formatDate } from '@/utils'
import {
  TIMELINE_CHANNELS,
  formatChannelPillCount,
  getChannelMeta,
  resolveTimelineItemRoute,
} from '@/utils/history'

const props = defineProps({
  doctype: { type: String, required: true },
  docname: { type: String, required: true },
})

const selectedChannel = ref('All')
const timeline = ref(null)
const allCounts = ref({})
const allRestrictedChannels = ref([])
const loading = ref(false)
const error = ref('')
let requestId = 0

const items = computed(() => timeline.value?.items || [])

function channelCount(key) {
  return formatChannelPillCount(
    key,
    allCounts.value,
    allRestrictedChannels.value,
    Boolean(timeline.value),
  )
}

function selectChannel(key) {
  if (selectedChannel.value === key) return
  selectedChannel.value = key
  load()
}

async function load() {
  if (!props.doctype || !props.docname) return
  const id = ++requestId
  loading.value = true
  error.value = ''
  try {
    const res = await call('doublet_crm.api.history.get_customer_timeline', {
      doctype: props.doctype,
      docname: props.docname,
      channel: selectedChannel.value,
      limit: 100,
    })
    if (id !== requestId) return
    timeline.value = res
    if (selectedChannel.value === 'All') {
      allCounts.value = res?.counts || {}
      allRestrictedChannels.value = res?.restricted_channels || []
    } else if (res?.restricted_channels?.length) {
      const merged = new Set([...allRestrictedChannels.value, ...res.restricted_channels])
      allRestrictedChannels.value = [...merged]
    }
  } catch (e) {
    if (id !== requestId) return
    error.value = e?.messages?.join?.('; ') || e?.message || __('Failed to load timeline')
  } finally {
    if (id === requestId) loading.value = false
  }
}

watch(
  () => [props.doctype, props.docname],
  () => {
    selectedChannel.value = 'All'
    timeline.value = null
    allCounts.value = {}
    allRestrictedChannels.value = []
    load()
  },
  { immediate: true },
)

onBeforeUnmount(() => {
  requestId++
})
</script>
