<template>
  <article class="flex min-w-0 flex-col gap-3 rounded-lg border border-outline-gray-2 bg-surface-white p-4">
    <div class="flex items-start justify-between gap-3">
      <div class="min-w-0">
        <h2 class="font-medium text-ink-gray-9">{{ __(provider.name) }}</h2>
        <p class="mt-1 text-sm text-ink-gray-6">{{ __(provider.description) }}</p>
      </div>
      <Badge :label="__(provider.status.label)" :theme="provider.status.theme" />
    </div>
    <div v-if="provider.available" class="mt-auto flex justify-end border-t border-outline-gray-2 pt-3">
      <Button variant="solid" :label="__('Configure')" @click="$emit('configure', provider)" />
    </div>
    <p v-else class="mt-auto border-t border-outline-gray-2 pt-3 text-xs text-ink-gray-5">
      {{ __('Planned — no connection action is available.') }}
    </p>
  </article>
</template>

<script setup>
import { Badge, Button } from 'frappe-ui'

defineProps({
  provider: { type: Object, required: true },
})

defineEmits(['configure'])
</script>
