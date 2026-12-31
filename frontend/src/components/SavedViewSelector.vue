<template>
  <div class="relative inline-flex items-center gap-1.5">
    <button
      type="button"
      class="inline-flex h-7 items-center gap-1.5 rounded border px-2.5 text-sm font-medium transition-colors"
      :class="
        activeView
          ? 'border-blue-300 bg-blue-50 text-blue-700'
          : 'border-outline-gray-2 bg-surface-white text-ink-gray-7 hover:bg-surface-gray-1'
      "
      @click="dropdownOpen = !dropdownOpen"
    >
      <FeatherIcon name="bookmark" class="size-3.5" />
      <span class="max-w-[140px] truncate">
        {{ activeView ? activeView.view_name : __('Views') }}
      </span>
      <FeatherIcon
        name="chevron-down"
        class="size-3.5 transition-transform duration-150"
        :class="{ 'rotate-180': dropdownOpen }"
      />
    </button>

    <!-- Dropdown Popover -->
    <div
      v-if="dropdownOpen"
      class="fixed inset-0 z-40"
      @click="dropdownOpen = false"
    />
    <div
      v-if="dropdownOpen"
      class="absolute left-0 top-full z-50 mt-1 w-72 rounded-lg border border-outline-gray-2 bg-surface-white p-2 shadow-md"
    >
      <div class="flex items-center justify-between border-b border-outline-gray-2 pb-2 mb-1.5 px-1">
        <span class="text-xs font-semibold text-ink-gray-7">{{ __('Saved Views') }}</span>
        <button
          type="button"
          class="text-xs font-medium text-blue-600 hover:underline"
          @click="openCreateModal"
        >
          + {{ __('Save current') }}
        </button>
      </div>

      <div v-if="loading" class="px-2 py-3 text-center text-xs text-ink-gray-5">
        {{ __('Loading...') }}
      </div>

      <div v-else-if="!views.length" class="px-2 py-3 text-center text-xs text-ink-gray-5">
        {{ __('No saved views yet.') }}
      </div>

      <div v-else class="max-h-64 space-y-1 overflow-y-auto">
        <div
          v-for="view in views"
          :key="view.name"
          class="flex items-center justify-between gap-1 rounded px-2 py-1.5 text-sm hover:bg-surface-gray-1"
          :class="activeView?.name === view.name ? 'bg-blue-50/70' : ''"
        >
          <button
            type="button"
            class="flex min-w-0 flex-1 items-center gap-1.5 text-left"
            @click="selectView(view)"
          >
            <FeatherIcon
              v-if="view.is_default"
              name="star"
              class="size-3.5 shrink-0 text-amber-500"
            />
            <span class="truncate text-ink-gray-9">{{ view.view_name }}</span>
            <span
              class="shrink-0 whitespace-nowrap rounded px-1 py-0.5 text-[10px] font-medium"
              :class="view.scope === 'Shared' ? 'bg-purple-50 text-purple-700' : 'bg-surface-gray-2 text-ink-gray-6'"
            >
              {{ __(view.scope) }}
            </span>
          </button>

          <div class="flex shrink-0 items-center gap-1">
            <button
              v-if="canEdit(view) && !view.is_default"
              type="button"
              class="rounded p-1 text-ink-gray-5 hover:bg-surface-gray-2 hover:text-ink-gray-9"
              :title="__('Set as default')"
              @click.stop="handleSetDefault(view)"
            >
              <FeatherIcon name="star" class="size-3" />
            </button>
            <button
              v-if="canEdit(view)"
              type="button"
              class="rounded p-1 text-ink-gray-5 hover:bg-surface-gray-2 hover:text-ink-gray-9"
              :title="__('Edit')"
              @click.stop="openEditModal(view)"
            >
              <FeatherIcon name="edit-2" class="size-3" />
            </button>
            <button
              v-if="canEdit(view)"
              type="button"
              class="rounded p-1 text-red-500 hover:bg-red-50"
              :title="__('Delete')"
              @click.stop="confirmDelete(view)"
            >
              <FeatherIcon name="trash-2" class="size-3" />
            </button>
          </div>
        </div>
      </div>

      <div v-if="activeView" class="mt-2 border-t border-outline-gray-2 pt-2">
        <button
          type="button"
          class="w-full rounded px-2 py-1 text-left text-xs text-ink-gray-6 hover:bg-surface-gray-1"
          @click="clearActiveView"
        >
          {{ __('Clear active view') }}
        </button>
      </div>
    </div>

    <SavedViewModal
      v-model="modalOpen"
      :doctype-name="doctypeName"
      :filters="currentFilters"
      :view-mode="viewMode"
      :sort-by="sortBy"
      :can-manage-shared="canManageShared"
      :editing-view="editingView"
      @saved="handleSaved"
    />

    <Dialog v-model="deleteDialogOpen" :options="{ title: __('Delete Saved View'), size: 'sm' }">
      <template #body-content>
        <div class="rounded-lg bg-white p-1 text-sm text-ink-gray-8" style="background-color: #ffffff;">
          {{ __('Are you sure you want to delete') }} "{{ deletingView?.view_name }}"?
        </div>
      </template>
      <template #actions>
        <div class="flex w-full justify-end gap-2">
          <Button variant="subtle" :label="__('Cancel')" @click="deleteDialogOpen = false" />
          <Button variant="solid" theme="red" :loading="deleting" :label="__('Delete')" @click="executeDelete" />
        </div>
      </template>
    </Dialog>
  </div>
</template>

<script setup>
import { Button, Dialog, FeatherIcon, call } from 'frappe-ui'
import { storeToRefs } from 'pinia'
import { onMounted, ref } from 'vue'
import SavedViewModal from '@/components/SavedViewModal.vue'
import { sessionStore } from '@/stores/session'
import {
  canEditSavedView,
  deleteSavedView,
  fetchSavedViews,
  pickDefaultSavedView,
  setDefaultSavedView,
} from '@/utils/savedViews'

const props = defineProps({
  doctypeName: { type: String, required: true },
  currentFilters: { type: Object, default: () => ({}) },
  viewMode: { type: String, default: 'list' },
  sortBy: { type: String, default: '' },
  autoApplyDefault: { type: Boolean, default: true },
})

const emit = defineEmits(['apply-view', 'clear-view'])

const { user } = storeToRefs(sessionStore())
const dropdownOpen = ref(false)
const loading = ref(false)
const views = ref([])
const canManageShared = ref(false)
const activeView = ref(null)

const modalOpen = ref(false)
const editingView = ref(null)

const deleteDialogOpen = ref(false)
const deletingView = ref(null)
const deleting = ref(false)

function canEdit(view) {
  return canEditSavedView(view, user.value, canManageShared.value)
}

async function loadViews({ applyDefault = false } = {}) {
  loading.value = true
  try {
    const res = await fetchSavedViews(call, props.doctypeName)
    views.value = res?.views || []
    canManageShared.value = Boolean(res?.can_manage_shared)
    if (applyDefault && props.autoApplyDefault) {
      const def = res?.default_view || pickDefaultSavedView(views.value)
      if (def) {
        activeView.value = def
        emit('apply-view', def)
      }
    }
  } catch {
    views.value = []
  } finally {
    loading.value = false
  }
}

function selectView(view) {
  activeView.value = view
  dropdownOpen.value = false
  emit('apply-view', view)
}

function clearActiveView() {
  activeView.value = null
  dropdownOpen.value = false
  emit('clear-view')
}

function openCreateModal() {
  editingView.value = null
  dropdownOpen.value = false
  modalOpen.value = true
}

function openEditModal(view) {
  editingView.value = view
  dropdownOpen.value = false
  modalOpen.value = true
}

async function handleSaved(saved) {
  await loadViews()
  if (saved) {
    activeView.value = saved
  }
}

async function handleSetDefault(view) {
  try {
    await setDefaultSavedView(call, view.name)
    await loadViews()
  } catch {
    // ignore
  }
}

function confirmDelete(view) {
  deletingView.value = view
  dropdownOpen.value = false
  deleteDialogOpen.value = true
}

async function executeDelete() {
  if (!deletingView.value) return
  deleting.value = true
  try {
    const deletedName = deletingView.value.name
    await deleteSavedView(call, deletedName)
    if (activeView.value?.name === deletedName) {
      activeView.value = null
    }
    deleteDialogOpen.value = false
    deletingView.value = null
    await loadViews()
  } finally {
    deleting.value = false
  }
}

onMounted(() => {
  loadViews({ applyDefault: true })
})
</script>
