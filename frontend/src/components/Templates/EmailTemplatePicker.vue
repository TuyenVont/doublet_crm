<template>
  <div ref="rootRef" class="relative inline-block">
    <Button
      type="button"
      variant="subtle"
      size="sm"
      icon-left="file-text"
      :label="__('Use template')"
      :disabled="disabled || applying"
      :loading="applying"
      :aria-expanded="open"
      @click="toggle"
    />

    <div
      v-if="open"
      role="dialog"
      :aria-label="__('Select email template')"
      class="absolute left-0 z-30 mt-1.5 w-80 max-w-[calc(100vw-2rem)] rounded-xl border border-outline-gray-2 bg-surface-white p-3 shadow-lg"
    >
      <div class="space-y-2">
        <input
          ref="searchInputRef"
          v-model="search"
          type="search"
          :placeholder="__('Search email templates…')"
          :aria-label="__('Search email templates')"
          class="h-9 w-full rounded-md border border-outline-gray-3 bg-surface-white px-3 text-sm"
        />
        <select
          v-model="category"
          :aria-label="__('Template category')"
          class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-3 bg-surface-white text-sm"
        >
          <option value="">{{ __('All categories') }}</option>
          <option v-for="cat in EMAIL_TEMPLATE_CATEGORIES" :key="cat" :value="cat">{{ __(cat) }}</option>
        </select>
      </div>

      <div class="mt-2 max-h-60 overflow-y-auto">
        <p v-if="loading" class="py-4 text-center text-xs text-ink-gray-5">{{ __('Loading templates…') }}</p>
        <div v-else-if="loadError" class="space-y-2 py-3 text-center">
          <p class="text-xs text-red-700" role="alert">{{ loadError }}</p>
          <Button type="button" size="sm" :label="__('Retry')" @click="loadTemplates" />
        </div>
        <p v-else-if="!filtered.length" class="py-4 text-center text-xs text-ink-gray-5">
          {{ __('No matching email templates.') }}
        </p>
        <ul v-else class="divide-y divide-outline-gray-1">
          <li v-for="item in filtered" :key="item.name">
            <button
              type="button"
              class="w-full rounded-md px-2 py-2 text-left hover:bg-surface-gray-1 focus-visible:outline focus-visible:-outline-offset-2"
              @click="requestSelect(item)"
            >
              <div class="flex items-center justify-between gap-2">
                <span class="truncate text-sm font-medium text-ink-gray-9">{{ item.template_name }}</span>
                <Badge :label="__(item.category)" variant="subtle" theme="gray" />
              </div>
              <p v-if="!bodyOnly" class="mt-0.5 truncate text-xs text-ink-gray-6">{{ item.subject }}</p>
              <p class="mt-0.5 line-clamp-2 text-xs text-ink-gray-5">{{ item.body }}</p>
            </button>
          </li>
        </ul>
      </div>
    </div>

    <p
      v-if="warningMessage"
      role="status"
      class="mt-2 rounded-md border border-amber-200 bg-amber-50 px-2.5 py-1.5 text-xs text-amber-800"
    >
      {{ warningMessage }}
    </p>

    <Dialog
      v-model:open="confirmOpen"
      :title="__('Replace current email content?')"
      size="sm"
      :dismissible="!applying"
    >
      <p class="text-sm text-ink-gray-7">
        {{ __('Applying "{0}" will replace what you have typed. You can still edit the email before sending.', [pendingTemplate?.template_name || '']) }}
      </p>
      <template #actions>
        <div class="flex justify-end gap-2">
          <Button type="button" :label="__('Cancel')" :disabled="applying" @click="cancelConfirm" />
          <Button type="button" variant="solid" :label="__('Replace')" :loading="applying" @click="confirmApply" />
        </div>
      </template>
    </Dialog>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { Badge, Button, Dialog, call } from 'frappe-ui'
import { EMAIL_TEMPLATE_CATEGORIES, needsOverwriteConfirm } from '@/utils/messageTemplates'
import { message } from '@/utils/quotation'

const props = defineProps({
  referenceDoctype: { type: String, default: '' },
  referenceName: { type: String, default: '' },
  currentSubject: { type: String, default: '' },
  currentBody: { type: String, default: '' },
  bodyOnly: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
})

const emit = defineEmits(['apply'])

const rootRef = ref(null)
const searchInputRef = ref(null)
const open = ref(false)
const loading = ref(false)
const applying = ref(false)
const loadError = ref('')
const items = ref([])
const loadedOnce = ref(false)
const search = ref('')
const category = ref('')
const confirmOpen = ref(false)
const pendingTemplate = ref(null)
const warningMessage = ref('')

const filtered = computed(() => {
  const term = search.value.trim().toLowerCase()
  return items.value.filter((item) => {
    if (category.value && item.category !== category.value) return false
    if (!term) return true
    return (
      String(item.template_name || '').toLowerCase().includes(term)
      || String(item.subject || '').toLowerCase().includes(term)
      || String(item.body || '').toLowerCase().includes(term)
    )
  })
})

async function loadTemplates() {
  loading.value = true
  loadError.value = ''
  try {
    const res = await call('doublet_crm.api.templates.list_email_templates', { active_only: 1 })
    items.value = res?.items || []
    loadedOnce.value = true
  } catch (err) {
    loadError.value = message(err) || __('Unable to load email templates.')
  } finally {
    loading.value = false
  }
}

async function toggle() {
  if (props.disabled) return
  open.value = !open.value
  if (open.value) {
    if (!loadedOnce.value) loadTemplates()
    await nextTick()
    searchInputRef.value?.focus()
  }
}

function requestSelect(item) {
  const hasDraft = props.bodyOnly
    ? Boolean(props.currentBody && props.currentBody.trim())
    : needsOverwriteConfirm(props.currentSubject, props.currentBody)
  if (hasDraft) {
    pendingTemplate.value = item
    open.value = false
    confirmOpen.value = true
    return
  }
  applyTemplate(item)
}

function cancelConfirm() {
  confirmOpen.value = false
  pendingTemplate.value = null
}

async function confirmApply() {
  if (!pendingTemplate.value) return
  const item = pendingTemplate.value
  confirmOpen.value = false
  pendingTemplate.value = null
  await applyTemplate(item)
}

async function applyTemplate(item) {
  applying.value = true
  warningMessage.value = ''
  open.value = false
  try {
    const rendered = await call('doublet_crm.api.templates.render_email_template', {
      template_name: item.name,
      reference_doctype: props.referenceDoctype || '',
      reference_name: props.referenceName || '',
    })
    const missing = rendered?.missing_placeholders || []
    const warnings = []
    if (missing.length) {
      warnings.push(__('Review unfilled placeholders: {0}', [missing.map(k => `{{${k}}}`).join(', ')]))
    }
    if (!props.bodyOnly && rendered?.subject_too_long) {
      warnings.push(__('Rendered subject exceeds 140 characters; please shorten it before sending.'))
    }
    warningMessage.value = warnings.join(' ')
    emit('apply', {
      subject: rendered?.subject || '',
      body: rendered?.body || '',
      missingPlaceholders: missing,
      subjectTooLong: Boolean(rendered?.subject_too_long),
      templateName: item.template_name,
    })
  } catch (err) {
    warningMessage.value = message(err) || __('Unable to apply email template.')
  } finally {
    applying.value = false
  }
}

function onOutsideClick(event) {
  if (!open.value) return
  if (rootRef.value && !rootRef.value.contains(event.target)) {
    open.value = false
  }
}

watch(() => [props.referenceDoctype, props.referenceName], () => {
  warningMessage.value = ''
})

onMounted(() => document.addEventListener('mousedown', onOutsideClick))
onBeforeUnmount(() => document.removeEventListener('mousedown', onOutsideClick))
</script>
