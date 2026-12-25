<template>
  <article class="flex min-w-0 flex-col gap-3 rounded-xl border border-outline-gray-2 bg-surface-white p-4 shadow-sm">
    <div class="flex flex-wrap items-start justify-between gap-2.5">
      <div class="flex min-w-0 flex-1 items-start gap-3">
        <div
          class="flex size-9 shrink-0 items-center justify-center rounded-lg border"
          :class="iconStyle"
          aria-hidden="true"
        >
          <FeatherIcon :name="iconName" class="size-4" />
        </div>
        <div class="min-w-0 flex-1">
          <h2 class="font-medium text-ink-gray-9">{{ __(provider.name) }}</h2>
          <p class="mt-1 text-sm text-ink-gray-6">{{ __(provider.description) }}</p>
        </div>
      </div>
      <Badge
        :label="provider.status.args ? __(provider.status.label, provider.status.args) : __(provider.status.label)"
        :theme="provider.status.theme"
        class="shrink-0"
      />
    </div>
    <div v-if="provider.available" class="mt-auto flex justify-end border-t border-outline-gray-1 pt-3">
      <Button
        variant="solid"
        class="h-9 touch-manipulation transition-transform duration-150 ease-[cubic-bezier(0.23,1,0.32,1)] active:scale-[0.97]"
        :label="__('Configure')"
        @click="$emit('configure', provider)"
      />
    </div>
    <p v-else class="mt-auto border-t border-outline-gray-1 pt-3 text-xs text-ink-gray-5">
      {{ __('Planned — no connection action is available.') }}
    </p>
  </article>
</template>

<script setup>
import { computed } from 'vue'
import { Badge, Button, FeatherIcon } from 'frappe-ui'

const props = defineProps({
  provider: { type: Object, required: true },
})

defineEmits(['configure'])

const iconName = computed(() => {
  if (props.provider.key === 'woocommerce') return 'shopping-bag'
  if (props.provider.key === 'n8n') return 'git-branch'
  if (props.provider.key === 'webhooks') return 'zap'
  return 'phone'
})

const iconStyle = computed(() => {
  if (props.provider.key === 'woocommerce') return 'border-purple-200 bg-purple-50 text-purple-600'
  if (props.provider.key === 'n8n') return 'border-orange-200 bg-orange-50 text-orange-600'
  if (props.provider.key === 'webhooks') return 'border-blue-200 bg-blue-50 text-blue-600'
  return 'border-outline-gray-2 bg-surface-gray-1 text-ink-gray-6'
})
</script>
