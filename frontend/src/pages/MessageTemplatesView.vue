<template>
  <div class="flex h-full min-h-0 flex-col bg-gray-50/70">
    <LayoutHeader stack-on-mobile>
      <template #left-header>
        <div class="flex items-center gap-2">
          <h1 class="text-lg-medium text-ink-gray-9">{{ __('Message Templates') }}</h1>
        </div>
      </template>
      <template #right-header>
        <div class="flex flex-wrap items-center gap-2">
          <RouterLink :to="{ name: 'Inbox' }">
            <Button variant="subtle" :label="__('Back to Inbox')" />
          </RouterLink>
          <Button
            v-if="canManage"
            variant="solid"
            icon-left="plus"
            :label="activeTab === 'email' ? __('New Email Template') : __('New Quick Reply')"
            @click="openCreate"
          />
        </div>
      </template>
    </LayoutHeader>

    <div class="border-b border-outline-gray-2 bg-surface-white px-4 sm:px-6">
      <nav class="flex gap-4" :aria-label="__('Template types')">
        <button
          type="button"
          class="border-b-2 py-2.5 text-sm font-medium transition-colors"
          :class="activeTab === 'email' ? 'border-ink-gray-9 text-ink-gray-9' : 'border-transparent text-ink-gray-5 hover:text-ink-gray-8'"
          @click="setTab('email')"
        >
          {{ __('Email Templates') }}
        </button>
        <button
          type="button"
          class="border-b-2 py-2.5 text-sm font-medium transition-colors"
          :class="activeTab === 'quick-replies' ? 'border-ink-gray-9 text-ink-gray-9' : 'border-transparent text-ink-gray-5 hover:text-ink-gray-8'"
          @click="setTab('quick-replies')"
        >
          {{ __('Quick Replies') }}
        </button>
      </nav>
    </div>

    <div class="min-h-0 flex-1 overflow-y-auto p-4 sm:p-6">
      <div class="mx-auto max-w-6xl space-y-4">
        <div class="flex flex-wrap items-center gap-2 rounded-xl border border-outline-gray-2 bg-surface-white p-3">
          <input
            v-model="search"
            type="search"
            :placeholder="activeTab === 'email' ? __('Search email templates…') : __('Search title, /shortcut, or content…')"
            :aria-label="__('Search templates')"
            class="h-9 min-w-0 w-full flex-1 rounded-md border border-outline-gray-3 bg-surface-white px-3 text-sm sm:w-auto sm:min-w-[200px]"
            @input="debouncedLoad"
          />
          <select
            v-model="categoryFilter"
            :aria-label="__('Filter by category')"
            class="dt-filter-select h-9 rounded-md border border-outline-gray-3 bg-surface-white text-sm"
            @change="loadItems"
          >
            <option value="">{{ __('All categories') }}</option>
            <option v-for="cat in categoryOptions" :key="cat" :value="cat">{{ __(cat) }}</option>
          </select>
          <select
            v-if="activeTab === 'quick-replies'"
            v-model="channelFilter"
            :aria-label="__('Filter by channel')"
            class="dt-filter-select h-9 rounded-md border border-outline-gray-3 bg-surface-white text-sm"
            @change="loadItems"
          >
            <option value="">{{ __('All channels') }}</option>
            <option v-for="ch in QUICK_REPLY_CHANNELS" :key="ch" :value="ch">{{ __(ch) }}</option>
          </select>
          <select
            v-if="canManage"
            v-model="activeFilter"
            :aria-label="__('Filter by status')"
            class="dt-filter-select h-9 rounded-md border border-outline-gray-3 bg-surface-white text-sm"
            @change="loadItems"
          >
            <option value="all">{{ __('All statuses') }}</option>
            <option value="1">{{ __('Active') }}</option>
          </select>
          <Button variant="subtle" :label="__('Refresh')" :loading="loading" @click="loadItems" />
        </div>

        <div v-if="error" class="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700" role="alert">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <span>{{ error }}</span>
            <Button size="sm" :label="__('Retry')" @click="loadItems" />
          </div>
        </div>

        <div v-else-if="loading && !items.length" class="space-y-2 rounded-xl border border-outline-gray-2 bg-surface-white p-6">
          <div class="h-4 w-1/3 animate-pulse rounded bg-surface-gray-2" />
          <div class="h-4 w-2/3 animate-pulse rounded bg-surface-gray-2" />
          <div class="h-4 w-1/2 animate-pulse rounded bg-surface-gray-2" />
        </div>

        <div v-else-if="!items.length" class="rounded-xl border border-outline-gray-2 bg-surface-white p-8 text-center">
          <p class="text-sm font-medium text-ink-gray-8">
            {{ activeTab === 'email' ? __('No email templates found.') : __('No quick replies found.') }}
          </p>
          <p class="mt-1 text-xs text-ink-gray-5">
            {{ canManage ? __('Create reusable templates with safe placeholders for your sales team.') : __('Ask a Sales Manager or System Manager to create templates.') }}
          </p>
          <Button
            v-if="canManage"
            class="mt-4"
            variant="solid"
            :label="activeTab === 'email' ? __('Create Email Template') : __('Create Quick Reply')"
            @click="openCreate"
          />
        </div>

        <template v-else>
          <!-- Desktop Table -->
          <div class="hidden overflow-x-auto rounded-xl border border-outline-gray-2 bg-surface-white sm:block">
            <table class="min-w-full divide-y divide-outline-gray-2 text-left text-sm">
              <thead class="bg-surface-gray-1 text-xs font-medium text-ink-gray-6">
                <tr>
                  <th class="px-4 py-3">{{ activeTab === 'email' ? __('Template Name') : __('Title') }}</th>
                  <th v-if="activeTab === 'email'" class="px-4 py-3">{{ __('Subject') }}</th>
                  <th v-else class="px-4 py-3">{{ __('Shortcut') }}</th>
                  <th v-if="activeTab === 'quick-replies'" class="px-4 py-3">{{ __('Channel') }}</th>
                  <th class="px-4 py-3">{{ __('Category') }}</th>
                  <th class="px-4 py-3">{{ __('Status') }}</th>
                  <th v-if="canManage" class="px-4 py-3 text-right">{{ __('Actions') }}</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-outline-gray-1">
                <tr v-for="item in items" :key="item.name" class="hover:bg-surface-gray-1/50">
                  <td class="px-4 py-3 font-medium text-ink-gray-9">
                    <div>{{ activeTab === 'email' ? item.template_name : item.title }}</div>
                    <p v-if="activeTab === 'quick-replies'" class="mt-0.5 line-clamp-1 text-xs font-normal text-ink-gray-5">{{ item.content }}</p>
                  </td>
                  <td v-if="activeTab === 'email'" class="max-w-xs truncate px-4 py-3 text-ink-gray-7">{{ item.subject }}</td>
                  <td v-else class="px-4 py-3">
                    <code v-if="item.shortcut" class="rounded bg-surface-gray-1 px-1.5 py-0.5 text-xs text-ink-gray-8">/{{ item.shortcut }}</code>
                    <span v-else class="text-xs text-ink-gray-4">—</span>
                  </td>
                  <td v-if="activeTab === 'quick-replies'" class="px-4 py-3 text-ink-gray-7">{{ __(item.channel) }}</td>
                  <td class="px-4 py-3"><Badge :label="__(item.category)" variant="subtle" theme="gray" /></td>
                  <td class="px-4 py-3">
                    <Badge :label="item.is_active ? __('Active') : __('Inactive')" :theme="item.is_active ? 'green' : 'gray'" variant="subtle" />
                  </td>
                  <td v-if="canManage" class="px-4 py-3 text-right">
                    <div class="inline-flex items-center gap-1.5">
                      <Button size="sm" variant="subtle" :label="__('Edit')" @click="openEdit(item)" />
                      <Button size="sm" variant="ghost" theme="red" :label="__('Delete')" @click="confirmDelete(item)" />
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <!-- Mobile Cards (< 640px) -->
          <div class="space-y-3 sm:hidden">
            <article
              v-for="item in items"
              :key="item.name"
              class="space-y-2 rounded-xl border border-outline-gray-2 bg-surface-white p-4"
            >
              <div class="flex items-start justify-between gap-2">
                <h3 class="text-sm font-semibold text-ink-gray-9">
                  {{ activeTab === 'email' ? item.template_name : item.title }}
                </h3>
                <Badge :label="item.is_active ? __('Active') : __('Inactive')" :theme="item.is_active ? 'green' : 'gray'" variant="subtle" />
              </div>
              <p v-if="activeTab === 'email'" class="text-xs font-medium text-ink-gray-7">{{ item.subject }}</p>
              <p v-else-if="item.shortcut" class="text-xs"><code class="rounded bg-surface-gray-1 px-1.5 py-0.5">/{{ item.shortcut }}</code></p>
              <p class="line-clamp-2 text-xs text-ink-gray-6">{{ activeTab === 'email' ? item.body : item.content }}</p>
              <div class="flex flex-wrap items-center justify-between gap-2 pt-1">
                <div class="flex flex-wrap gap-1.5">
                  <Badge :label="__(item.category)" variant="subtle" theme="gray" />
                  <Badge v-if="activeTab === 'quick-replies'" :label="__(item.channel)" variant="subtle" theme="blue" />
                </div>
                <div v-if="canManage" class="flex gap-1.5">
                  <Button size="sm" variant="subtle" :label="__('Edit')" @click="openEdit(item)" />
                  <Button size="sm" variant="ghost" theme="red" :label="__('Delete')" @click="confirmDelete(item)" />
                </div>
              </div>
            </article>
          </div>
        </template>
      </div>
    </div>

    <!-- Create / Edit Dialog -->
    <Dialog
      v-model:open="formOpen"
      :title="formTitle"
      size="2xl"
      :dismissible="!saving"
    >
      <form class="flex max-h-[75vh] min-h-0 flex-col" @submit.prevent="saveForm">
        <div class="min-h-0 flex-1 space-y-4 overflow-y-auto px-1 pb-4">
          <template v-if="activeTab === 'email'">
            <div class="grid gap-3 sm:grid-cols-2">
              <label class="block space-y-1 text-sm">
                <span class="font-medium">{{ __('Template Name') }} *</span>
                <input v-model="emailForm.template_name" required maxlength="140" class="h-9 w-full rounded-md border border-outline-gray-3 px-3 text-sm" :disabled="saving" />
              </label>
              <label class="block space-y-1 text-sm">
                <span class="font-medium">{{ __('Category') }} *</span>
                <select v-model="emailForm.category" class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-3 bg-surface-white text-sm" :disabled="saving">
                  <option v-for="cat in EMAIL_TEMPLATE_CATEGORIES" :key="cat" :value="cat">{{ __(cat) }}</option>
                </select>
              </label>
            </div>
            <label class="block space-y-1 text-sm">
              <span class="font-medium">{{ __('Subject') }} *</span>
              <input
                ref="subjectInputRef"
                v-model="emailForm.subject"
                required
                maxlength="140"
                class="h-9 w-full rounded-md border border-outline-gray-3 px-3 text-sm"
                :disabled="saving"
                @focus="activePlaceholderTarget = 'subject'"
              />
            </label>
            <label class="block space-y-1 text-sm">
              <span class="font-medium">{{ __('Body') }} *</span>
              <textarea
                ref="bodyInputRef"
                v-model="emailForm.body"
                required
                rows="6"
                maxlength="10000"
                class="w-full rounded-md border border-outline-gray-3 px-3 py-2 text-sm"
                :disabled="saving"
                @focus="activePlaceholderTarget = 'body'"
              />
            </label>
            <label class="block space-y-1 text-sm">
              <span class="font-medium">{{ __('Description') }}</span>
              <input v-model="emailForm.description" maxlength="300" class="h-9 w-full rounded-md border border-outline-gray-3 px-3 text-sm" :disabled="saving" />
            </label>
            <div class="flex flex-wrap items-center gap-4">
              <label class="flex items-center gap-2 text-sm">
                <input v-model="emailForm.is_active" type="checkbox" :disabled="saving" />
                <span>{{ __('Active') }}</span>
              </label>
              <label class="flex items-center gap-2 text-sm">
                <span>{{ __('Sort Order') }}</span>
                <input v-model.number="emailForm.sort_order" type="number" class="h-9 w-24 rounded-md border border-outline-gray-3 px-2.5 text-sm" :disabled="saving" />
              </label>
            </div>
          </template>

          <template v-else>
            <div class="grid gap-3 sm:grid-cols-2">
              <label class="block space-y-1 text-sm">
                <span class="font-medium">{{ __('Title') }} *</span>
                <input v-model="qrForm.title" required maxlength="140" class="h-9 w-full rounded-md border border-outline-gray-3 px-3 text-sm" :disabled="saving" />
              </label>
              <label class="block space-y-1 text-sm">
                <span class="font-medium">{{ __('Shortcut') }}</span>
                <input
                  v-model="qrForm.shortcut"
                  maxlength="40"
                  :placeholder="__('e.g. baogia (letters, numbers, - or _)')"
                  class="h-9 w-full rounded-md border border-outline-gray-3 px-3 text-sm"
                  :disabled="saving"
                />
              </label>
            </div>
            <div class="grid gap-3 sm:grid-cols-2">
              <label class="block space-y-1 text-sm">
                <span class="font-medium">{{ __('Channel') }} *</span>
                <select v-model="qrForm.channel" class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-3 bg-surface-white text-sm" :disabled="saving">
                  <option v-for="ch in QUICK_REPLY_CHANNELS" :key="ch" :value="ch">{{ __(ch) }}</option>
                </select>
              </label>
              <label class="block space-y-1 text-sm">
                <span class="font-medium">{{ __('Category') }} *</span>
                <select v-model="qrForm.category" class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-3 bg-surface-white text-sm" :disabled="saving">
                  <option v-for="cat in QUICK_REPLY_CATEGORIES" :key="cat" :value="cat">{{ __(cat) }}</option>
                </select>
              </label>
            </div>
            <label class="block space-y-1 text-sm">
              <span class="font-medium">{{ __('Content') }} *</span>
              <textarea
                ref="qrContentRef"
                v-model="qrForm.content"
                required
                rows="5"
                maxlength="5000"
                class="w-full rounded-md border border-outline-gray-3 px-3 py-2 text-sm"
                :disabled="saving"
                @focus="activePlaceholderTarget = 'content'"
              />
            </label>
            <div class="flex flex-wrap items-center gap-4">
              <label class="flex items-center gap-2 text-sm">
                <input v-model="qrForm.is_active" type="checkbox" :disabled="saving" />
                <span>{{ __('Active') }}</span>
              </label>
              <label class="flex items-center gap-2 text-sm">
                <span>{{ __('Sort Order') }}</span>
                <input v-model.number="qrForm.sort_order" type="number" class="h-9 w-24 rounded-md border border-outline-gray-3 px-2.5 text-sm" :disabled="saving" />
              </label>
            </div>
          </template>

          <div class="rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-3">
            <p class="text-xs font-medium text-ink-gray-7">{{ __('Insert safe placeholder') }}</p>
            <div class="mt-2 flex flex-wrap gap-1.5">
              <button
                v-for="ph in TEMPLATE_PLACEHOLDERS"
                :key="ph.key"
                type="button"
                class="rounded-md border border-outline-gray-3 bg-surface-white px-2 py-1 text-xs text-ink-gray-8 hover:bg-surface-gray-2"
                @click="insertPlaceholder(ph.key)"
              >
                {{ __(ph.label) }} <code>&#123;&#123;{{ ph.key }}&#125;&#125;</code>
              </button>
            </div>
          </div>

          <p v-if="formError" class="text-sm text-red-700" role="alert">{{ formError }}</p>
        </div>
        <div class="flex shrink-0 justify-end gap-2 border-t border-outline-gray-2 bg-surface-white pt-3">
          <Button type="button" :label="__('Cancel')" :disabled="saving" @click="formOpen = false" />
          <Button type="submit" variant="solid" :label="__('Save')" :loading="saving" />
        </div>
      </form>
    </Dialog>

    <!-- Delete Confirm Dialog -->
    <Dialog v-model:open="deleteOpen" :title="__('Delete template?')" size="sm" :dismissible="!deleting">
      <p class="text-sm text-ink-gray-7">
        {{ __('Are you sure you want to delete "{0}"? This cannot be undone.', [deleteTargetLabel]) }}
      </p>
      <template #actions>
        <div class="flex justify-end gap-2">
          <Button type="button" :label="__('Cancel')" :disabled="deleting" @click="deleteOpen = false" />
          <Button type="button" variant="solid" theme="red" :label="__('Delete')" :loading="deleting" @click="executeDelete" />
        </div>
      </template>
    </Dialog>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { Badge, Button, Dialog, call, toast } from 'frappe-ui'
import LayoutHeader from '@/components/LayoutHeader.vue'
import {
  EMAIL_TEMPLATE_CATEGORIES,
  QUICK_REPLY_CATEGORIES,
  QUICK_REPLY_CHANNELS,
  TEMPLATE_PLACEHOLDERS,
  insertTextAtCursor,
} from '@/utils/messageTemplates'
import { message } from '@/utils/quotation'

const route = useRoute()
const router = useRouter()

const activeTab = computed(() => (route.query.tab === 'quick-replies' ? 'quick-replies' : 'email'))
const items = ref([])
const canManage = ref(false)
const loading = ref(false)
const error = ref('')
const search = ref('')
const categoryFilter = ref('')
const channelFilter = ref('')
const activeFilter = ref('all')

const formOpen = ref(false)
const saving = ref(false)
const formError = ref('')
const editingName = ref('')
const activePlaceholderTarget = ref('body')
const subjectInputRef = ref(null)
const bodyInputRef = ref(null)
const qrContentRef = ref(null)

const deleteOpen = ref(false)
const deleting = ref(false)
const deleteTarget = ref(null)

const emailForm = reactive({
  template_name: '',
  category: 'General',
  subject: '',
  body: '',
  description: '',
  is_active: true,
  sort_order: 0,
})

const qrForm = reactive({
  title: '',
  shortcut: '',
  channel: 'All',
  category: 'General',
  content: '',
  is_active: true,
  sort_order: 0,
})

const categoryOptions = computed(() =>
  activeTab.value === 'email' ? EMAIL_TEMPLATE_CATEGORIES : QUICK_REPLY_CATEGORIES,
)
const formTitle = computed(() => {
  if (activeTab.value === 'email') {
    return editingName.value ? __('Edit Email Template') : __('New Email Template')
  }
  return editingName.value ? __('Edit Quick Reply') : __('New Quick Reply')
})
const deleteTargetLabel = computed(() =>
  deleteTarget.value?.template_name || deleteTarget.value?.title || '',
)

let debounceTimer = null
function debouncedLoad() {
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(loadItems, 250)
}

function setTab(tab) {
  if (activeTab.value === tab) return
  categoryFilter.value = ''
  channelFilter.value = ''
  router.replace({ name: 'MessageTemplates', query: tab === 'quick-replies' ? { tab } : {} })
}

async function loadItems() {
  loading.value = true
  error.value = ''
  try {
    if (activeTab.value === 'email') {
      const res = await call('doublet_crm.api.templates.list_email_templates', {
        search: search.value,
        category: categoryFilter.value,
        active_only: activeFilter.value === '1' ? 1 : 0,
      })
      items.value = res?.items || []
      canManage.value = Boolean(res?.can_manage)
    } else {
      const res = await call('doublet_crm.api.templates.list_quick_replies', {
        search: search.value,
        channel: channelFilter.value,
        category: categoryFilter.value,
        active_only: activeFilter.value === '1' ? 1 : 0,
      })
      items.value = res?.items || []
      canManage.value = Boolean(res?.can_manage)
    }
  } catch (err) {
    items.value = []
    error.value = message(err) || __('Unable to load templates.')
  } finally {
    loading.value = false
  }
}

function openCreate() {
  editingName.value = ''
  formError.value = ''
  if (activeTab.value === 'email') {
    Object.assign(emailForm, {
      template_name: '',
      category: 'General',
      subject: '',
      body: '',
      description: '',
      is_active: true,
      sort_order: 0,
    })
    activePlaceholderTarget.value = 'body'
  } else {
    Object.assign(qrForm, {
      title: '',
      shortcut: '',
      channel: 'All',
      category: 'General',
      content: '',
      is_active: true,
      sort_order: 0,
    })
    activePlaceholderTarget.value = 'content'
  }
  formOpen.value = true
}

function openEdit(item) {
  editingName.value = item.name
  formError.value = ''
  if (activeTab.value === 'email') {
    Object.assign(emailForm, {
      template_name: item.template_name || '',
      category: item.category || 'General',
      subject: item.subject || '',
      body: item.body || '',
      description: item.description || '',
      is_active: Boolean(item.is_active),
      sort_order: Number(item.sort_order || 0),
    })
    activePlaceholderTarget.value = 'body'
  } else {
    Object.assign(qrForm, {
      title: item.title || '',
      shortcut: item.shortcut || '',
      channel: item.channel || 'All',
      category: item.category || 'General',
      content: item.content || '',
      is_active: Boolean(item.is_active),
      sort_order: Number(item.sort_order || 0),
    })
    activePlaceholderTarget.value = 'content'
  }
  formOpen.value = true
}

function insertPlaceholder(key) {
  const token = `{{${key}}}`
  if (activeTab.value === 'email') {
    const isSubject = activePlaceholderTarget.value === 'subject'
    const el = isSubject ? subjectInputRef.value : bodyInputRef.value
    const current = isSubject ? emailForm.subject : emailForm.body
    const cursorPos = el?.selectionStart ?? current.length
    const result = insertTextAtCursor(current, cursorPos, token)
    if (isSubject) emailForm.subject = result.text
    else emailForm.body = result.text
    nextTick(() => {
      if (el) {
        el.focus()
        el.setSelectionRange(result.cursor, result.cursor)
      }
    })
    return
  }
  const el = qrContentRef.value
  const cursorPos = el?.selectionStart ?? qrForm.content.length
  const result = insertTextAtCursor(qrForm.content, cursorPos, token)
  qrForm.content = result.text
  nextTick(() => {
    if (el) {
      el.focus()
      el.setSelectionRange(result.cursor, result.cursor)
    }
  })
}

async function saveForm() {
  if (saving.value) return
  saving.value = true
  formError.value = ''
  try {
    if (activeTab.value === 'email') {
      await call('doublet_crm.api.templates.save_email_template', {
        data: {
          name: editingName.value || undefined,
          ...emailForm,
          is_active: emailForm.is_active ? 1 : 0,
        },
      })
    } else {
      await call('doublet_crm.api.templates.save_quick_reply', {
        data: {
          name: editingName.value || undefined,
          ...qrForm,
          is_active: qrForm.is_active ? 1 : 0,
        },
      })
    }
    formOpen.value = false
    toast.success(__('Template saved.'))
    await loadItems()
  } catch (err) {
    formError.value = message(err) || __('Unable to save template.')
  } finally {
    saving.value = false
  }
}

function confirmDelete(item) {
  deleteTarget.value = item
  deleteOpen.value = true
}

async function executeDelete() {
  if (!deleteTarget.value || deleting.value) return
  deleting.value = true
  try {
    const method = activeTab.value === 'email'
      ? 'doublet_crm.api.templates.delete_email_template'
      : 'doublet_crm.api.templates.delete_quick_reply'
    await call(method, { name: deleteTarget.value.name })
    deleteOpen.value = false
    deleteTarget.value = null
    toast.success(__('Template deleted.'))
    await loadItems()
  } catch (err) {
    toast.error(message(err) || __('Unable to delete template.'))
  } finally {
    deleting.value = false
  }
}

watch(activeTab, () => loadItems())
onMounted(() => loadItems())
</script>
