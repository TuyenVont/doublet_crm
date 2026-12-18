<template>
  <details open class="border-b">
    <summary class="flex cursor-pointer items-center justify-between px-5 py-4 text-sm font-semibold text-ink-gray-9">
      <span>{{ __('Tags') }}</span>
      <span class="rounded-full bg-surface-gray-2 px-2 py-0.5 text-xs font-normal text-ink-gray-6">
        {{ tags.length }}
      </span>
    </summary>

    <div class="space-y-3 px-5 pb-5">
      <div v-if="error" class="text-xs text-red-700">{{ error }}</div>

      <div class="flex flex-wrap gap-1.5">
        <span
          v-for="tag in tags"
          :key="tag"
          class="inline-flex items-center gap-1 rounded-full border border-outline-gray-2 bg-surface-gray-1 px-2.5 py-0.5 text-xs font-medium text-ink-gray-8"
        >
          <span>{{ tag }}</span>
          <button
            v-if="canWrite"
            type="button"
            class="ml-0.5 text-ink-gray-5 hover:text-red-600"
            :aria-label="__('Remove tag')"
            @click="removeTag(tag)"
          >
            ×
          </button>
        </span>
        <span v-if="!tags.length && !loading" class="text-xs text-ink-gray-5">{{ __('No tags yet.') }}</span>
      </div>

      <div v-if="canWrite" class="flex items-center gap-2">
        <input
          v-model="newTag"
          type="text"
          :list="datalistId"
          class="h-8 flex-1 rounded-md border border-outline-gray-2 px-2.5 text-xs"
          :placeholder="__('Add tag...')"
          @keydown.enter="onEnterKey"
        />
        <datalist :id="datalistId">
          <option v-for="opt in suggestions" :key="opt.tag" :value="opt.tag" />
        </datalist>
        <Button size="sm" variant="subtle" :label="__('Add')" :loading="saving" @click="addTag" />
      </div>
    </div>
  </details>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { Button, call } from 'frappe-ui'
import { normalizeTagInput } from '@/utils/customFields'

const props = defineProps({
  doctype: { type: String, required: true },
  docname: { type: String, required: true },
})

const tags = ref([])
const suggestions = ref([])
const canWrite = ref(false)
const loading = ref(false)
const saving = ref(false)
const error = ref('')
const newTag = ref('')

const datalistId = computed(() => `tags-${props.doctype.replace(/\s+/g, '-')}-${props.docname}`)

async function load() {
  if (!props.doctype || !props.docname) return
  loading.value = true
  error.value = ''
  try {
    const [recRes, availRes] = await Promise.all([
      call('doublet_crm.api.tags.get_record_tags', {
        doctype: props.doctype,
        docname: props.docname,
      }),
      call('doublet_crm.api.tags.list_available_tags', {
        doctype: props.doctype,
      }),
    ])
    tags.value = recRes?.tags || []
    canWrite.value = Boolean(recRes?.can_write)
    suggestions.value = availRes?.tags || []
  } catch (err) {
    error.value = err?.messages?.[0] || err?.message || __('Unable to load tags.')
  } finally {
    loading.value = false
  }
}

watch(
  () => [props.doctype, props.docname],
  () => {
    newTag.value = ''
    load()
  },
  { immediate: true }
)

function onEnterKey(event) {
  if (event.isComposing) return
  event.preventDefault()
  addTag()
}

async function addTag() {
  const check = normalizeTagInput(newTag.value)
  if (!check.valid) {
    error.value = __(check.error)
    return
  }
  saving.value = true
  error.value = ''
  try {
    const res = await call('doublet_crm.api.tags.add_record_tag', {
      doctype: props.doctype,
      docname: props.docname,
      tag: check.value,
    })
    tags.value = res?.tags || []
    newTag.value = ''
  } catch (err) {
    error.value = err?.messages?.[0] || err?.message || __('Unable to add tag.')
  } finally {
    saving.value = false
  }
}

async function removeTag(tag) {
  saving.value = true
  error.value = ''
  try {
    const res = await call('doublet_crm.api.tags.remove_record_tag', {
      doctype: props.doctype,
      docname: props.docname,
      tag,
    })
    tags.value = res?.tags || []
  } catch (err) {
    error.value = err?.messages?.[0] || err?.message || __('Unable to remove tag.')
  } finally {
    saving.value = false
  }
}
</script>
