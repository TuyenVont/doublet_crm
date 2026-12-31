<template>
  <Popover v-model:show="open" placement="bottom-start">
    <template #target="{ togglePopover }">
      <button
        type="button"
        class="inline-flex shrink-0 items-center whitespace-nowrap rounded-full focus:outline-none focus:ring-2 focus:ring-[var(--dt-royal)]/30"
        :title="summary || label"
        @click.stop="togglePopover"
      >
        <slot>
          <Badge :label="label" :theme="theme" size="md" class="whitespace-nowrap shrink-0" />
        </slot>
      </button>
    </template>

    <template #body="{ close }">
      <div
        class="mt-1 w-[320px] max-w-[calc(100vw-2rem)] rounded-xl border border-outline-gray-2 bg-surface-white p-3.5 text-sm shadow-xl"
        @click.stop
      >
        <div class="flex items-start justify-between gap-2">
          <div class="min-w-0">
            <div class="font-semibold text-ink-gray-9">{{ title || label }}</div>
            <div v-if="timestamp" class="mt-0.5 text-xs tabular-nums text-ink-gray-5">
              {{ timestamp }}
            </div>
          </div>
          <button
            type="button"
            class="inline-flex h-6 w-6 shrink-0 items-center justify-center rounded text-ink-gray-4 hover:bg-surface-gray-2 hover:text-ink-gray-8"
            :aria-label="__('Close')"
            @click="close"
          >
            <FeatherIcon name="x" class="h-3.5 w-3.5" />
          </button>
        </div>

        <p v-if="summary" class="mt-2 break-words rounded-lg bg-surface-gray-1 px-2.5 py-2 text-xs text-ink-gray-7">
          {{ summary }}
        </p>

        <ul v-if="reasons.length" class="mt-2 space-y-1.5 text-xs text-ink-gray-8">
          <li
            v-for="(reason, idx) in reasons"
            :key="idx"
            class="flex items-start gap-2 rounded-lg border border-outline-gray-2 bg-surface-white px-2.5 py-1.5"
          >
            <span class="mt-1 inline-block h-1.5 w-1.5 shrink-0 rounded-full bg-red-500" />
            <span class="min-w-0 break-words">{{ reason }}</span>
          </li>
        </ul>

        <div v-if="actionLabel || secondaryLabel" class="mt-3 flex flex-wrap items-center justify-end gap-2 border-t border-outline-gray-2 pt-2.5">
          <Button
            v-if="secondaryLabel"
            size="sm"
            variant="subtle"
            :label="secondaryLabel"
            @click="emit('secondary'); close()"
          />
          <Button
            v-if="actionLabel"
            size="sm"
            variant="solid"
            :label="actionLabel"
            :loading="actionLoading"
            @click="emit('action'); close()"
          />
        </div>
      </div>
    </template>
  </Popover>
</template>

<script setup>
import { ref } from 'vue'
import { Badge, Button, FeatherIcon, Popover } from 'frappe-ui'

defineProps({
  label: { type: String, required: true },
  theme: { type: String, default: 'gray' },
  title: { type: String, default: '' },
  summary: { type: String, default: '' },
  timestamp: { type: String, default: '' },
  reasons: { type: Array, default: () => [] },
  actionLabel: { type: String, default: '' },
  actionLoading: { type: Boolean, default: false },
  secondaryLabel: { type: String, default: '' },
})

const emit = defineEmits(['action', 'secondary'])
const open = ref(false)
</script>
