<template>
  <Dialog v-model="open" :options="{ title: editingView ? __('Edit Saved View') : __('Save View'), size: 'sm' }">
    <template #body-content>
      <div
        class="space-y-4 rounded-lg bg-white p-1"
        style="background-color: #ffffff;"
      >
        <div>
          <label class="mb-1 block text-xs font-medium text-ink-gray-7">
            {{ __('View Name') }} <span class="text-red-500">*</span>
          </label>
          <input
            v-model="form.view_name"
            type="text"
            maxlength="120"
            :placeholder="__('e.g. Hot leads this week')"
            class="w-full rounded-md border border-outline-gray-2 bg-white px-3 py-2 text-sm text-ink-gray-9 focus:border-ink-gray-9 focus:outline-none"
          />
        </div>

        <div v-if="canManageShared">
          <label class="mb-1 block text-xs font-medium text-ink-gray-7">
            {{ __('Scope') }}
          </label>
          <div class="grid grid-cols-2 gap-2">
            <button
              v-for="opt in ['Personal', 'Shared']"
              :key="opt"
              type="button"
              class="rounded-md border px-3 py-2 text-xs font-medium transition-colors"
              :class="
                form.scope === opt
                  ? 'border-[var(--dt-royal)] bg-[var(--dt-royal)] text-white shadow-sm'
                  : 'border-outline-gray-2 bg-surface-white text-ink-gray-7 hover:bg-surface-gray-1'
              "
              @click="form.scope = opt"
            >
              {{ __(opt) }}
            </button>
          </div>
        </div>

        <label class="flex cursor-pointer items-center gap-2 text-sm text-ink-gray-8">
          <input
            v-model="form.is_default"
            type="checkbox"
            class="h-4 w-4 rounded border-outline-gray-3 text-ink-gray-9 focus:ring-0"
          />
          <span>{{ __('Set as default view') }}</span>
        </label>

        <ErrorMessage v-if="errorMessage" :message="errorMessage" />
      </div>
    </template>
    <template #actions>
      <div class="flex w-full justify-end gap-2">
        <Button variant="subtle" :label="__('Cancel')" @click="open = false" />
        <Button
          variant="solid"
          :loading="saving"
          :label="__('Save')"
          @click="handleSubmit"
        />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { Button, Dialog, ErrorMessage, call } from 'frappe-ui'
import { computed, reactive, ref, watch } from 'vue'
import { saveSavedView } from '@/utils/savedViews'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  doctypeName: { type: String, required: true },
  filters: { type: Object, default: () => ({}) },
  viewMode: { type: String, default: 'list' },
  sortBy: { type: String, default: '' },
  canManageShared: { type: Boolean, default: false },
  editingView: { type: Object, default: null },
})

const emit = defineEmits(['update:modelValue', 'saved'])

const open = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

const saving = ref(false)
const errorMessage = ref('')
const form = reactive({
  view_name: '',
  scope: 'Personal',
  is_default: false,
})

watch(
  () => props.modelValue,
  (isOpen) => {
    if (!isOpen) return
    errorMessage.value = ''
    if (props.editingView) {
      form.view_name = props.editingView.view_name || ''
      form.scope = props.editingView.scope || 'Personal'
      form.is_default = Boolean(props.editingView.is_default)
    } else {
      form.view_name = ''
      form.scope = 'Personal'
      form.is_default = false
    }
  },
)

async function handleSubmit() {
  if (!form.view_name.trim()) {
    errorMessage.value = __('View Name is required.')
    return
  }
  saving.value = true
  errorMessage.value = ''
  try {
    const saved = await saveSavedView(call, {
      doctype_name: props.doctypeName,
      view_name: form.view_name.trim(),
      filters: props.filters,
      scope: props.canManageShared ? form.scope : 'Personal',
      view_mode: props.viewMode || 'list',
      sort_by: props.sortBy || '',
      is_default: form.is_default,
      name: props.editingView?.name || null,
    })
    open.value = false
    emit('saved', saved)
  } catch (err) {
    errorMessage.value = err?.messages?.[0] || err?.message || __('Unable to save view.')
  } finally {
    saving.value = false
  }
}
</script>
