<template>
  <Dialog
    v-model:open="dialogState.open"
    :title="dialogState.title"
    size="md"
    @update:open="(val) => { if (!val && dialogState.resolve) resolveAppDialog(false) }"
  >
    <template #default>
      <div class="space-y-3 py-1">
        <p v-if="dialogState.message" class="whitespace-pre-line text-sm text-ink-gray-7">
          {{ dialogState.message }}
        </p>
        <input
          v-if="dialogState.mode === 'prompt'"
          ref="inputRef"
          v-model="dialogState.inputValue"
          type="text"
          :placeholder="dialogState.placeholder"
          class="h-9 w-full rounded-lg border border-outline-gray-2 bg-surface-white px-3 text-sm text-ink-gray-9 focus:border-[var(--dt-royal)] focus:outline-none focus:ring-2 focus:ring-[var(--dt-royal)]/20"
          @keydown.enter.prevent="resolveAppDialog(true)"
        />
      </div>
    </template>
    <template #actions>
      <div class="flex w-full justify-end gap-2">
        <Button
          variant="subtle"
          :label="dialogState.cancelLabel || __('Cancel')"
          @click="resolveAppDialog(false)"
        />
        <Button
          variant="solid"
          :theme="dialogState.theme === 'red' ? 'red' : 'gray'"
          :label="dialogState.confirmLabel || __('Confirm')"
          @click="resolveAppDialog(true)"
        />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { nextTick, ref, watch } from 'vue'
import { Button, Dialog } from 'frappe-ui'
import { dialogState, resolveAppDialog } from '@/composables/useAppDialog'

const inputRef = ref(null)

watch(
  () => dialogState.open,
  async (isOpen) => {
    if (isOpen && dialogState.mode === 'prompt') {
      await nextTick()
      inputRef.value?.focus?.()
    }
  }
)
</script>
