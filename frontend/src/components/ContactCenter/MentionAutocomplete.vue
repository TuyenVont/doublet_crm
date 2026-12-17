<template>
  <div v-if="isOpen" class="relative">
    <div
      role="listbox"
      :aria-label="__('Mention teammate')"
      class="absolute bottom-1 left-0 z-30 max-h-52 w-full max-w-sm overflow-y-auto rounded-lg border border-outline-gray-2 bg-surface-white py-1 shadow-lg"
    >
      <button
        v-for="(user, idx) in filteredUsers"
        :key="user.name"
        type="button"
        role="option"
        :aria-selected="idx === activeIndex"
        class="flex w-full items-center justify-between gap-2 px-3 py-2 text-left text-sm transition-colors"
        :class="idx === activeIndex ? 'bg-amber-50 text-ink-gray-9' : 'text-ink-gray-8 hover:bg-surface-gray-1'"
        @mousedown.prevent="selectUser(user)"
      >
        <span class="truncate font-medium">{{ user.full_name || user.name }}</span>
        <span class="truncate text-xs text-ink-gray-5">{{ user.name }}</span>
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { applyMentionSelection, filterMentionUsers, findMentionQuery } from '@/utils/internalNotes'

const props = defineProps({
  users: { type: Array, default: () => [] },
  draft: { type: String, default: '' },
  cursorPosition: { type: Number, default: 0 },
  isComposing: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
})

const emit = defineEmits(['select'])

const activeIndex = ref(0)
const dismissedStart = ref(-1)

const mentionRange = computed(() => {
  if (props.disabled) return null
  return findMentionQuery(props.draft, props.cursorPosition)
})

const filteredUsers = computed(() => {
  if (!mentionRange.value) return []
  return filterMentionUsers(props.users, mentionRange.value.query)
})

const isOpen = computed(() => {
  if (!mentionRange.value || !filteredUsers.value.length) return false
  return dismissedStart.value !== mentionRange.value.start
})

watch(mentionRange, (next) => {
  activeIndex.value = 0
  if (!next || next.start !== dismissedStart.value) {
    dismissedStart.value = -1
  }
})

function selectUser(user) {
  if (!mentionRange.value || !user?.name) return
  const updated = applyMentionSelection(props.draft, mentionRange.value, user)
  dismissedStart.value = -1
  emit('select', updated)
}

function handleComposerKeydown(event) {
  if (!isOpen.value || props.isComposing || event.isComposing || event.keyCode === 229) {
    return false
  }
  if (event.key === 'ArrowDown') {
    event.preventDefault()
    activeIndex.value = (activeIndex.value + 1) % filteredUsers.value.length
    return true
  }
  if (event.key === 'ArrowUp') {
    event.preventDefault()
    activeIndex.value = (activeIndex.value - 1 + filteredUsers.value.length) % filteredUsers.value.length
    return true
  }
  if (event.key === 'Enter' || event.key === 'Tab') {
    event.preventDefault()
    const chosen = filteredUsers.value[activeIndex.value] || filteredUsers.value[0]
    if (chosen) selectUser(chosen)
    return true
  }
  if (event.key === 'Escape') {
    event.preventDefault()
    dismissedStart.value = mentionRange.value?.start ?? -1
    return true
  }
  return false
}

defineExpose({ handleComposerKeydown })
</script>
