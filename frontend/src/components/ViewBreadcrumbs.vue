<template>
  <div class="flex min-w-0 items-center">
    <router-link
      :to="{ name: routeName }"
      class="truncate px-0.5 py-1 text-lg-medium focus:outline-none"
      :class="single ? 'text-ink-gray-9' : 'text-ink-gray-5 hover:text-ink-gray-7'"
    >
      {{ __(displayLabel) }}
    </router-link>
    <template v-if="!single">
      <span class="mx-1 text-base text-ink-gray-4" aria-hidden="true">
        /
      </span>
      <span class="truncate text-lg-medium text-ink-gray-9">
        {{ __('All {0}', [__(displayLabel)]) }}
      </span>
    </template>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  routeName: { type: String, required: true },
  single: { type: Boolean, default: true },
})

const ROUTE_LABELS = {
  PriceLists: 'Price Lists',
}

const displayLabel = computed(() => ROUTE_LABELS[props.routeName] || props.routeName)
</script>
