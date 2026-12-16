<template>
  <div ref="rootRef" class="relative inline-block">
    <Button
      type="button"
      variant="subtle"
      size="sm"
      icon-left="zap"
      :label="__('Quick replies')"
      :disabled="disabled || inserting"
      :loading="inserting"
      :aria-expanded="isOpen"
      @click="toggleManual"
    />

    <div
      v-if="isOpen"
      role="listbox"
      :aria-label="__('Quick replies')"
      class="absolute bottom-full left-0 z-30 mb-1.5 w-80 max-w-[calc(100vw-2rem)] rounded-xl border border-outline-gray-2 bg-surface-white p-2.5 shadow-lg"
    >
      <div v-if="manualOpen" class="mb-2">
        <input
          ref="searchInputRef"
          v-model="manualSearch"
          type="search"
          :placeholder="__('Search title or /shortcut…')"
          :aria-label="__('Search quick replies')"
          class="h-9 w-full rounded-md border border-outline-gray-3 bg-surface-white px-3 text-sm"
          @keydown="onSearchKeydown"
        />
      </div>
      <div v-else class="mb-1.5 flex items-center justify-between px-1 text-xs text-ink-gray-5">
        <span>{{ __('Quick replies matching /{0}', [slashMatch?.query || '']) }}</span>
        <span>{{ __('Enter to insert') }}</span>
      </div>

      <div class="max-h-56 overflow-y-auto">
        <p v-if="loading" class="py-3 text-center text-xs text-ink-gray-5">{{ __('Loading quick replies…') }}</p>
        <div v-else-if="loadError" class="space-y-2 py-2 text-center">
          <p class="text-xs text-red-700" role="alert">{{ loadError }}</p>
          <Button type="button" size="sm" :label="__('Retry')" @click="loadItems" />
        </div>
        <p v-else-if="!filtered.length" class="py-3 text-center text-xs text-ink-gray-5">
          {{ __('No matching quick replies.') }}
        </p>
        <ul v-else class="space-y-0.5">
          <li v-for="(item, idx) in filtered" :key="item.name">
            <button
              type="button"
              role="option"
              :aria-selected="idx === activeIndex"
              class="w-full rounded-md px-2 py-1.5 text-left transition-colors"
              :class="idx === activeIndex ? 'bg-surface-gray-2' : 'hover:bg-surface-gray-1'"
              @mouseenter="activeIndex = idx"
              @mousedown.prevent="selectItem(item)"
            >
              <div class="flex items-center justify-between gap-2">
                <span class="truncate text-sm font-medium text-ink-gray-9">{{ item.title }}</span>
                <code v-if="item.shortcut" class="shrink-0 rounded bg-surface-gray-1 px-1.5 py-0.5 text-xs text-ink-gray-7">/{{ item.shortcut }}</code>
              </div>
              <p class="mt-0.5 line-clamp-2 text-xs text-ink-gray-5">{{ item.content }}</p>
            </button>
          </li>
        </ul>
      </div>
    </div>

    <p
      v-if="warningMessage"
      role="status"
      class="mt-1.5 text-xs text-amber-800"
    >
      {{ warningMessage }}
    </p>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { Button, call } from 'frappe-ui'
import { extractSlashQuery, filterQuickReplies } from '@/utils/messageTemplates'
import { message } from '@/utils/quotation'

const props = defineProps({
  channel: { type: String, default: 'All' },
  referenceDoctype: { type: String, default: '' },
  referenceName: { type: String, default: '' },
  draft: { type: String, default: '' },
  cursorPosition: { type: Number, default: 0 },
  isComposing: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
})

const emit = defineEmits(['insert'])

const rootRef = ref(null)
const searchInputRef = ref(null)
const manualOpen = ref(false)
const slashDismissedToken = ref(null)
const loading = ref(false)
const inserting = ref(false)
const loadError = ref('')
const items = ref([])
const loadedChannel = ref(null)
const manualSearch = ref('')
const activeIndex = ref(0)
const warningMessage = ref('')

const slashMatch = computed(() => {
  if (props.disabled || props.isComposing) return null
  return extractSlashQuery(props.draft, props.cursorPosition)
})

const slashOpen = computed(() => {
  if (!slashMatch.value) return false
  const token = `${slashMatch.value.start}:${slashMatch.value.query}`
  return slashDismissedToken.value !== token
})

const isOpen = computed(() => manualOpen.value || slashOpen.value)

const activeQuery = computed(() => (manualOpen.value ? manualSearch.value : slashMatch.value?.query || ''))
const filtered = computed(() => filterQuickReplies(items.value, activeQuery.value))

async function loadItems() {
  loading.value = true
  loadError.value = ''
  try {
    const res = await call('doublet_crm.api.templates.list_quick_replies', {
      channel: props.channel || 'All',
      active_only: 1,
    })
    items.value = res?.items || []
    loadedChannel.value = props.channel
  } catch (err) {
    loadError.value = message(err) || __('Unable to load quick replies.')
  } finally {
    loading.value = false
  }
}

function ensureLoaded() {
  if (loadedChannel.value !== props.channel && !loading.value) {
    loadItems()
  }
}

async function toggleManual() {
  if (props.disabled) return
  manualOpen.value = !manualOpen.value
  if (manualOpen.value) {
    activeIndex.value = 0
    ensureLoaded()
    await nextTick()
    searchInputRef.value?.focus()
  }
}

function closePopover() {
  manualOpen.value = false
  if (slashMatch.value) {
    slashDismissedToken.value = `${slashMatch.value.start}:${slashMatch.value.query}`
  }
}

async function selectItem(item) {
  if (!item || inserting.value) return
  const replaceRange = !manualOpen.value && slashMatch.value
    ? { start: slashMatch.value.start, end: slashMatch.value.end }
    : null
  closePopover()
  manualSearch.value = ''
  warningMessage.value = ''

  let content = item.content || ''
  let missing = []
  if (content.includes('{{')) {
    inserting.value = true
    try {
      const rendered = await call('doublet_crm.api.templates.render_quick_reply', {
        quick_reply_name: item.name,
        reference_doctype: props.referenceDoctype || '',
        reference_name: props.referenceName || '',
      })
      content = rendered?.content || content
      missing = rendered?.missing_placeholders || []
    } catch (err) {
      warningMessage.value = message(err) || __('Unable to render placeholders.')
    } finally {
      inserting.value = false
    }
  }
  if (missing.length) {
    warningMessage.value = __('Review unfilled placeholders: {0}', [missing.map(k => `{{${k}}}`).join(', ')])
  }
  emit('insert', { content, replaceRange, missingPlaceholders: missing })
}

function handleComposerKeydown(event) {
  if (!isOpen.value || props.isComposing || event.isComposing || event.keyCode === 229) {
    return false
  }
  if (event.key === 'ArrowDown') {
    if (!filtered.value.length) return false
    event.preventDefault()
    activeIndex.value = (activeIndex.value + 1) % filtered.value.length
    return true
  }
  if (event.key === 'ArrowUp') {
    if (!filtered.value.length) return false
    event.preventDefault()
    activeIndex.value = (activeIndex.value - 1 + filtered.value.length) % filtered.value.length
    return true
  }
  if (event.key === 'Enter' && !event.shiftKey) {
    if (!filtered.value.length) {
      closePopover()
      return false
    }
    event.preventDefault()
    event.stopPropagation()
    const target = filtered.value[activeIndex.value] || filtered.value[0]
    selectItem(target)
    return true
  }
  if (event.key === 'Escape') {
    event.preventDefault()
    closePopover()
    return true
  }
  return false
}

function onSearchKeydown(event) {
  handleComposerKeydown(event)
}

function onOutsideClick(event) {
  if (!isOpen.value) return
  if (rootRef.value && !rootRef.value.contains(event.target)) {
    closePopover()
  }
}

watch(slashOpen, (opened) => {
  if (opened) {
    activeIndex.value = 0
    ensureLoaded()
  }
})

watch(slashMatch, (match) => {
  if (!match) slashDismissedToken.value = null
})

watch(filtered, (list) => {
  if (activeIndex.value >= list.length) activeIndex.value = 0
})

watch(() => [props.referenceDoctype, props.referenceName], () => {
  warningMessage.value = ''
})

onMounted(() => document.addEventListener('mousedown', onOutsideClick))
onBeforeUnmount(() => document.removeEventListener('mousedown', onOutsideClick))

defineExpose({ handleComposerKeydown, isOpen })
</script>
