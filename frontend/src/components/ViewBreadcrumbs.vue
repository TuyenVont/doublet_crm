<template>
  <div class="flex min-w-0 items-center">
    <router-link
      :to="{ name: routeName }"
      class="truncate px-0.5 py-1 text-lg-medium focus:outline-none"
      :class="single ? 'text-ink-gray-9' : 'text-ink-gray-5 hover:text-ink-gray-7'"
    >
      {{ __(routeName) }}
    </router-link>
    <template v-if="!single">
      <span class="mx-1 text-base text-ink-gray-4" aria-hidden="true">
        /
      </span>
      <span class="truncate text-lg-medium text-ink-gray-9">
        {{ __('All {0}', [__(routeName)]) }}
      </span>
    </template>
  </div>
</template>

<script setup>
defineProps({
  routeName: { type: String, required: true },
  single: { type: Boolean, default: true },
})
</script>
