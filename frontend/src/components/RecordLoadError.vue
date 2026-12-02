<template>
  <div class="flex h-full flex-1 items-center justify-center px-5 py-12 text-center">
    <div class="flex max-w-lg flex-col items-center gap-3">
      <span class="lucide-shield-alert size-10 text-ink-red-6" aria-hidden="true" />
      <h1 class="text-xl font-semibold text-ink-gray-9">{{ state.title }}</h1>
      <p class="text-sm text-ink-gray-6" role="alert">{{ state.message }}</p>
      <div class="mt-2 flex flex-wrap justify-center gap-2">
        <Button v-if="!state.permission" :label="__('Retry')" @click="$emit('retry')" />
        <Button variant="solid" :label="__('Back to list')" @click="router.push({ name: listRoute })" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { Button } from 'frappe-ui'
import { recordErrorState } from '@/utils/recordErrors'

const props = defineProps({
  error: { type: [Object, String, Error], required: true },
  entity: { type: String, required: true },
  listRoute: { type: String, required: true },
})

defineEmits(['retry'])
const router = useRouter()
const state = computed(() => recordErrorState(props.error, props.entity))
</script>
