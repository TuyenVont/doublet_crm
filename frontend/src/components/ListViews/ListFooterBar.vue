<template>
  <div
    class="dt-list-footer flex shrink-0 flex-wrap items-center justify-between gap-2 border-t border-outline-gray-2 bg-surface-white px-4 py-2 text-xs text-ink-gray-6 sm:px-5"
    data-dt-list-footer
  >
    <span class="tabular-nums">
      {{ labelText }}
    </span>
    <Button
      v-if="hasMore"
      size="sm"
      variant="subtle"
      :label="__('Load More')"
      :loading="loading"
      @click="emit('loadMore')"
    />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Button } from 'frappe-ui'

const props = defineProps({
  shown: { type: Number, default: 0 },
  total: { type: Number, default: 0 },
  entityKey: { type: String, default: '' },
  hasMore: { type: Boolean, default: false },
  loading: { type: Boolean, default: false },
})

const emit = defineEmits(['loadMore'])

const ENTITY_KEY_MAP = {
  'DoubleT Lead': 'Showing {0}/{1} leads',
  'DoubleT Deal': 'Showing {0}/{1} deals',
  'DoubleT Contact': 'Showing {0}/{1} contacts',
  'DoubleT Company': 'Showing {0}/{1} companies',
}

const labelText = computed(() => {
  const safeTotal = Math.max(props.total || 0, props.shown || 0)
  const key = ENTITY_KEY_MAP[props.entityKey] || props.entityKey
  if (key && key.includes('{1}')) {
    return __(key, [props.shown, safeTotal])
  }
  if (key && key.includes('{0}')) {
    return __(key, [props.shown])
  }
  return __('Showing {0}/{1} records', [props.shown, safeTotal])
})
</script>
