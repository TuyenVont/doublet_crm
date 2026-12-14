
<template>
  <div class="task-page flex h-full flex-col overflow-hidden bg-gray-50/70">
    <!-- Header -->
    <header class="task-header">
      <div class="min-w-0">
        <h1 class="task-heading">{{ __('Tasks') }}</h1>
        <p class="task-subtitle">
          {{ __('Manage, organize and track your work') }}
        </p>
      </div>
      <Button
        v-if="canCreate && !focusedTask"
        variant="solid"
        iconLeft="plus"
        :label="__('Create Task')"
        @click="startCreate"
      />
    </header>

    <!-- Statistics -->
    <section class="task-stats" :aria-busy="loading && !tasks.length">
      <div class="task-stat-card rounded-xl border border-outline-gray-2 bg-surface-white p-4 shadow-sm">
        <div class="flex items-center justify-between gap-2">
          <span class="stat-label">{{ __('Total tasks') }}</span>
          <span class="inline-flex size-7 items-center justify-center rounded-lg bg-surface-gray-2 text-ink-gray-7">
            <FeatherIcon name="check-square" class="size-4" />
          </span>
        </div>
        <div v-if="loading && !tasks.length" class="h-8 w-16 animate-pulse rounded-md bg-surface-gray-2" />
        <strong v-else class="stat-number tabular-nums">{{ tasks.length }}</strong>
        <span class="stat-hint">{{ __('Currently loaded') }}</span>
      </div>

      <div class="task-stat-card rounded-xl border border-outline-gray-2 bg-surface-white p-4 shadow-sm">
        <div class="flex items-center justify-between gap-2">
          <span class="stat-label">{{ __('In progress') }}</span>
          <span class="inline-flex size-7 items-center justify-center rounded-lg bg-blue-50 text-blue-600">
            <FeatherIcon name="clock" class="size-4" />
          </span>
        </div>
        <div v-if="loading && !tasks.length" class="h-8 w-16 animate-pulse rounded-md bg-surface-gray-2" />
        <strong v-else class="stat-number tabular-nums">
          {{ tasks.filter(t => t.status === 'In Progress').length }}
        </strong>
        <span class="stat-hint">{{ __('Active tasks') }}</span>
      </div>

      <div class="task-stat-card rounded-xl border border-outline-gray-2 bg-surface-white p-4 shadow-sm">
        <div class="flex items-center justify-between gap-2">
          <span class="stat-label">{{ __('Overdue') }}</span>
          <span class="inline-flex size-7 items-center justify-center rounded-lg bg-red-50 text-red-600">
            <FeatherIcon name="alert-circle" class="size-4" />
          </span>
        </div>
        <div v-if="loading && !tasks.length" class="h-8 w-16 animate-pulse rounded-md bg-surface-gray-2" />
        <strong v-else class="stat-number stat-danger tabular-nums">
          {{ tasks.filter(t => isOverdue(t)).length }}
        </strong>
        <span class="stat-hint">{{ __('Need attention') }}</span>
      </div>
    </section>

    <!-- Filters -->
    <section class="task-toolbar rounded-xl border border-outline-gray-2 bg-surface-white shadow-sm">
      <div v-if="focusedTask" class="flex flex-wrap items-center gap-2.5">
        <Button :label="__('All tasks')" icon="arrow-left" @click="clearFocusedTask" />
        <span class="text-sm text-ink-gray-6">{{ __('Task') }} {{ focusedTask }}</span>
      </div>
      <div v-else class="flex min-w-0 flex-1 flex-wrap items-center gap-3">
        <label class="task-check flex h-9 cursor-pointer items-center gap-2 rounded-md border border-outline-gray-2 bg-surface-white px-2.5 text-sm font-medium text-ink-gray-8">
          <input v-model="myTasks" type="checkbox" />
          <span>{{ __('My Tasks') }}</span>
        </label>

        <label class="flex items-center gap-1.5 text-sm text-ink-gray-7">
          <span class="shrink-0 font-medium">{{ __('Status') }}</span>
          <select
            v-model="statusFilter"
            :aria-label="__('Status')"
            class="h-9 rounded-md border border-outline-gray-2 bg-surface-white px-2.5 text-sm text-ink-gray-8 focus:border-outline-gray-4 focus:outline-none"
          >
            <option value="">{{ __('All') }}</option>
            <option
              v-for="status in statuses"
              :key="status"
              :value="status"
            >
              {{ __(status) }}
            </option>
          </select>
        </label>

        <label class="flex items-center gap-1.5 text-sm text-ink-gray-7">
          <span class="shrink-0 font-medium">{{ __('Priority') }}</span>
          <select
            v-model="priorityFilter"
            :aria-label="__('Priority')"
            class="h-9 rounded-md border border-outline-gray-2 bg-surface-white px-2.5 text-sm text-ink-gray-8 focus:border-outline-gray-4 focus:outline-none"
          >
            <option value="">{{ __('All') }}</option>
            <option
              v-for="priority in priorities"
              :key="priority"
              :value="priority"
            >
              {{ __(priority) }}
            </option>
          </select>
        </label>

        <label class="flex items-center gap-1.5 text-sm text-ink-gray-7">
          <span class="shrink-0 font-medium">{{ __('Due Date') }}</span>
          <select
            v-model="dueFilter"
            :aria-label="__('Due Date')"
            class="h-9 rounded-md border border-outline-gray-2 bg-surface-white px-2.5 text-sm text-ink-gray-8 focus:border-outline-gray-4 focus:outline-none"
          >
            <option
              v-for="option in dueFilters"
              :key="option"
              :value="option"
            >
              {{ __(option) }}
            </option>
          </select>
        </label>
      </div>

      <div class="flex shrink-0 items-center gap-2">
        <Button
          v-if="!focusedTask && hasActiveFilters"
          variant="subtle"
          icon="x"
          :label="__('Reset')"
          @click="resetFilters"
        />
        <Button
          variant="subtle"
          icon="refresh-cw"
          :label="__('Refresh')"
          :loading="loading"
          @click="loadTasks"
        />
      </div>
    </section>

    <!-- Content -->
    <main class="task-content rounded-xl border border-outline-gray-2 bg-surface-white shadow-sm">
      <div v-if="loading && !tasks.length" class="divide-y divide-outline-gray-1 p-4" :aria-label="__('Loading tasks...')">
        <div v-for="idx in 5" :key="idx" class="flex items-center justify-between gap-4 py-3.5">
          <div class="min-w-0 flex-1 space-y-2">
            <div class="h-4 w-48 max-w-full animate-pulse rounded bg-surface-gray-2" />
            <div class="h-3 w-72 max-w-full animate-pulse rounded bg-surface-gray-1" />
          </div>
          <div class="hidden h-5 w-20 animate-pulse rounded-full bg-surface-gray-2 sm:block" />
          <div class="hidden h-5 w-16 animate-pulse rounded-full bg-surface-gray-2 md:block" />
          <div class="h-8 w-14 animate-pulse rounded-md bg-surface-gray-2" />
        </div>
      </div>

      <div v-else-if="error" class="task-error">
        <span>{{ error }}</span>
        <Button variant="subtle" :label="__('Retry')" @click="loadTasks" />
      </div>

      <div v-else-if="!tasks.length" class="task-empty">
        <div class="empty-icon">✓</div>
        <h3>{{ __('No tasks found') }}</h3>
        <p v-if="!focusedTask">{{ __('Adjust your filters to see more tasks.') }}</p>
        <Button
          v-if="canCreate && !focusedTask"
          variant="solid"
          iconLeft="plus"
          :label="__('Create Task')"
          @click="startCreate"
        />
      </div>

      <div v-else class="task-list-container">
        <!-- Mobile Card List (< 640px) -->
        <div class="divide-y divide-outline-gray-1 sm:hidden">
          <article
            v-for="task in tasks"
            :key="`mobile-${task.name}`"
            class="space-y-2.5 p-4"
          >
            <div class="flex items-start justify-between gap-2">
              <div class="min-w-0 flex-1">
                <button
                  type="button"
                  class="task-title-button line-clamp-2 break-words text-left"
                  @click="startEdit(task)"
                >
                  {{ task.title }}
                </button>
                <p v-if="task.description" class="mt-1 line-clamp-2 break-words text-xs text-ink-gray-5">
                  {{ task.description }}
                </p>
                <p v-if="task.callback_result" class="mt-1 break-words text-xs text-ink-gray-5">
                  {{ __('Last callback outcome') }} · {{ __(task.callback_result) }}
                </p>
                <p v-if="task.callback_notes" class="mt-1 whitespace-pre-wrap break-words text-xs text-ink-gray-5">
                  {{ task.callback_notes }}
                </p>
              </div>
              <Button
                size="sm"
                variant="subtle"
                class="shrink-0"
                :label="__(task.callback_call_log ? (task.status === 'Done' ? 'View call' : 'Record callback') : 'Edit')"
                @click="startEdit(task)"
              />
            </div>

            <div class="flex flex-wrap items-center gap-2">
              <span
                class="task-status"
                :class="'status-' + task.status.toLowerCase().replaceAll(' ', '-')"
              >
                <span class="status-dot"></span>
                {{ __(task.status) }}
              </span>
              <span
                class="task-priority"
                :class="'priority-' + (task.priority || 'low').toLowerCase()"
              >
                <span class="priority-dot"></span>
                {{ __(task.priority || 'Low') }}
              </span>
              <span
                class="task-due text-xs tabular-nums"
                :class="{ 'task-due-overdue': isOverdue(task) }"
              >
                {{ displayDue(task.due_date) }}
              </span>
            </div>

            <div class="flex flex-wrap items-center justify-between gap-2 text-xs text-ink-gray-6">
              <span class="task-assignee">
                <span class="assignee-avatar">
                  {{ assigneeInitial(task) }}
                </span>
                <span class="truncate">
                  {{ assigneeName(task) }}
                </span>
              </span>
              <button
                v-if="task.reference_docname && routeFor(task)"
                type="button"
                class="task-related-link max-w-full truncate"
                :title="relatedRecordText(task)"
                @click="goToRecord(task)"
              >
                {{ relatedLabel(task.reference_doctype) }}:
                {{ relatedRecordText(task) }}
                ↗
              </button>
            </div>
          </article>
        </div>

        <!-- Desktop Table (>= 640px) -->
        <div class="task-table-wrap hidden sm:block">
        <table class="task-table">
          <thead>
            <tr>
              <th>{{ __('Task') }}</th>
              <th>{{ __('Status') }}</th>
              <th>{{ __('Priority') }}</th>
              <th>{{ __('Due Date') }}</th>
              <th>{{ __('Assigned To') }}</th>
              <th>{{ __('Related Record') }}</th>
              <th></th>
            </tr>
          </thead>

          <tbody>
            <tr v-for="task in tasks" :key="task.name">
              <td class="whitespace-normal">
                <button
                  type="button"
                  class="task-title-button line-clamp-2 max-w-[320px] break-words"
                  @click="startEdit(task)"
                >
                  {{ task.title }}
                </button>
                <div v-if="task.description" class="task-description line-clamp-2 break-words">
                  {{ task.description }}
                </div>
                <div v-if="task.callback_result" class="task-description break-words">
                  {{ __('Last callback outcome') }} · {{ __(task.callback_result) }}
                </div>
                <p v-if="task.callback_notes" class="task-description whitespace-pre-wrap break-words">
                  {{ task.callback_notes }}
                </p>
              </td>

              <td>
                <span
                  class="task-status"
                  :class="'status-' + task.status.toLowerCase().replaceAll(' ', '-')"
                >
                  <span class="status-dot"></span>
                  {{ __(task.status) }}
                </span>
              </td>

              <td>
                <span
                  class="task-priority"
                  :class="'priority-' + (task.priority || 'low').toLowerCase()"
                >
                  <span class="priority-dot"></span>
                  {{ __(task.priority || 'Low') }}
                </span>
              </td>

              <td>
                <span
                  class="task-due tabular-nums"
                  :class="{ 'task-due-overdue': isOverdue(task) }"
                >
                  {{ displayDue(task.due_date) }}
                </span>
              </td>

              <td>
                <span class="task-assignee">
                  <span class="assignee-avatar">
                    {{ assigneeInitial(task) }}
                  </span>
                  <span class="max-w-[160px] truncate">
                    {{ assigneeName(task) }}
                  </span>
                </span>
              </td>

              <td>
                <button
                  v-if="task.reference_docname && routeFor(task)"
                  type="button"
                  class="task-related-link max-w-[220px] truncate"
                  :title="`${relatedLabel(task.reference_doctype)}: ${relatedRecordText(task)} (${task.reference_docname})`"
                  @click="goToRecord(task)"
                >
                  {{ relatedLabel(task.reference_doctype) }}:
                  {{ relatedRecordText(task) }}
                  ↗
                </button>
                <span v-else class="task-muted">—</span>
              </td>

              <td class="task-action-cell">
                <Button
                  size="sm"
                  variant="subtle"
                  :label="__(task.callback_call_log ? (task.status === 'Done' ? 'View call' : 'Record callback') : 'Edit')"
                  @click="startEdit(task)"
                />
              </td>
            </tr>
          </tbody>
        </table>
        </div>

        <div v-if="hasMore" class="task-load-more">
          <Button
            :label="__('Load more')"
            :loading="loadingMore"
            @click="loadMore"
          />
        </div>
      </div>
    </main>

    <!-- Create/Edit modal -->
    <div
      v-if="editorOpen"
      class="task-modal-overlay"
      @click.self="!saving && (editorOpen = false)"
    >
      <div
        class="task-modal"
        role="dialog"
        aria-modal="true"
        :aria-label="editingName ? 'Edit Task' : 'Create Task'"
      >
        <div class="task-modal-header">
          <div>
            <h2>{{ editingName ? __('Edit Task') : __('Create Task') }}</h2>
            <p>Keep your work organized and on track.</p>
          </div>
          <button
            type="button"
            class="task-close"
            :disabled="saving"
            @click="editorOpen = false"
          >
            ✕
          </button>
        </div>

        <form @submit.prevent="saveTask">
          <div class="task-modal-body">
            <label class="task-field">
              <span>{{ __('Title') }} <b>*</b></span>
              <input
                v-model.trim="form.title"
                required
                maxlength="140"
                placeholder="What needs to be done?"
              />
            </label>

            <label class="task-field">
              <span>{{ __('Description') }}</span>
              <textarea
                v-model="form.description"
                rows="3"
                placeholder="Add more details about this task..."
              ></textarea>
            </label>

            <div class="task-form-grid">
              <label class="task-field">
                <span>{{ __('Status') }}</span>
                <select v-model="form.status">
                  <option
                    v-for="value in statuses"
                    :key="value"
                    :value="value"
                  >
                    {{ __(value) }}
                  </option>
                </select>
              </label>

              <label class="task-field">
                <span>{{ __('Priority') }}</span>
                <select v-model="form.priority">
                  <option
                    v-for="value in priorities"
                    :key="value"
                    :value="value"
                  >
                    {{ __(value) }}
                  </option>
                </select>
              </label>
            </div>

            <label class="task-field">
              <span>{{ __('Due Date') }}</span>
              <input
                v-model="form.due_date"
                type="datetime-local"
              />
            </label>

            <label class="task-field">
              <span>{{ __('Assign To') }}</span>
              <select v-model="form.assigned_to">
                <option value="">{{ __('Unassigned') }}</option>
                <option
                  v-for="u in users"
                  :key="u.name"
                  :value="u.name"
                >
                  {{ u.full_name || u.name }}
                </option>
              </select>
            </label>

            <div class="task-section-title">Related record</div>

            <div class="task-form-grid">
              <label class="task-field">
                <span>{{ __('Related Type') }}</span>
                <select
                  v-model="form.reference_doctype"
                  @change="form.reference_docname = ''"
                >
                  <option value="">{{ __('None') }}</option>
                  <option
                    v-for="value in referenceTypes"
                    :key="value"
                    :value="value"
                  >
                    {{ relatedLabel(value) }}
                  </option>
                </select>
              </label>

              <label
                v-if="form.reference_doctype"
                class="task-field"
              >
                <span>{{ __('Related Record') }} <b>*</b></span>
                <select v-model="form.reference_docname" required>
                  <option value="">{{ __('Select record') }}</option>
                  <option
                    v-for="record in relatedRecords"
                    :key="record.name"
                    :value="record.name"
                  >
                    {{ record.label }}
                  </option>
                </select>
              </label>
            </div>

            <p v-if="saveError" class="task-error">
              {{ saveError }}
            </p>
          </div>

          <div class="task-modal-footer">
            <Button
              v-if="editingName"
              variant="subtle"
              :label="__('Delete')"
              :loading="saving"
              @click="deleteTask"
            />

            <div class="task-footer-spacer"></div>

            <Button
              :label="__('Cancel')"
              :disabled="saving"
              @click="editorOpen = false"
            />
            <Button
              variant="solid"
              type="submit"
              :loading="saving"
              :label="editingName ? __('Save Changes') : __('Create Task')"
            />
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { Button, FeatherIcon, call } from 'frappe-ui'
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { sessionStore } from '@/stores/session'
import { getCreatePermission } from '@/utils/permissions'
import {
  TASK_DUE_FILTERS,
  TASK_PRIORITIES,
  TASK_STATUSES,
  buildTaskFilterQuery,
  buildTaskFilters,
  defaultTaskFilterState,
  isDefaultTaskFilter,
  localDate,
  localDateTime,
  parseTaskFilterQuery,
} from '@/utils/taskFilters'

const TASK_DOCTYPE = 'DoubleT Task'
const statuses = TASK_STATUSES
const priorities = TASK_PRIORITIES
const dueFilters = TASK_DUE_FILTERS
const referenceTypes = ['DoubleT Lead', 'DoubleT Deal', 'DoubleT Contact', 'DoubleT Company']
const referenceRouteNames = {
  'DoubleT Lead': ['LeadDetail', 'leadId'],
  'DoubleT Deal': ['DealDetail', 'dealId'],
  'DoubleT Contact': ['ContactDetail', 'contactId'],
  'DoubleT Company': ['CompanyDetail', 'companyId'],
}
const route = useRoute()
const router = useRouter()
const { user } = sessionStore()
const canCreate = ref(false)
const focusedTask = computed(() => typeof route.query.task === 'string' ? route.query.task : '')
const initialFilters = parseTaskFilterQuery(route.query)
const myTasks = ref(initialFilters.myTasks)
const statusFilter = ref(initialFilters.status)
const priorityFilter = ref(initialFilters.priority)
const dueFilter = ref(initialFilters.due)
const hasActiveFilters = computed(() => !isDefaultTaskFilter({
  myTasks: myTasks.value,
  status: statusFilter.value,
  priority: priorityFilter.value,
  due: dueFilter.value,
}))
const tasks = ref([])
const users = ref([])
const relatedRecords = ref([])
const relatedLabels = ref({})
const usersMap = computed(() => Object.fromEntries(users.value.map((u) => [u.name, u.full_name || u.name])))
function assigneeName(task) {
  if (!task?.assigned_to) return __('Unassigned')
  return usersMap.value[task.assigned_to] || task.assigned_to
}
function assigneeInitial(task) {
  return (assigneeName(task) || '?').charAt(0).toUpperCase()
}
function relatedRecordText(task) {
  if (!task?.reference_docname) return ''
  const key = `${task.reference_doctype}:${task.reference_docname}`
  return relatedLabels.value[key] || task.reference_docname
}
const loading = ref(false)
const loadingMore = ref(false)
const error = ref('')
const editorOpen = ref(false)
const editingName = ref('')
const saving = ref(false)
const saveError = ref('')
const pageSize = 100
const page = ref(0)
const hasMore = ref(false)
const emptyForm = () => ({ title: '', description: '', status: 'Backlog', priority: 'Low', due_date: '', assigned_to: user.value || '', reference_doctype: '', reference_docname: '' })
const form = ref(emptyForm())

function dateValue(value) { return value ? new Date(value.replace(' ', 'T')) : null }
function isOverdue(task) { const value = dateValue(task.due_date); return value && value < new Date() && !['Done', 'Canceled'].includes(task.status) }
function displayDue(value) { const date = dateValue(value); return date && !Number.isNaN(date.getTime()) ? date.toLocaleString() : '—' }
function relatedLabel(value) { return value?.replace('DoubleT ', '') || '' }
function routeFor(task) {
  const target = referenceRouteNames[task.reference_doctype]
  return task.reference_docname && target ? { name: target[0], params: { [target[1]]: task.reference_docname } } : null
}
function goToRecord(task) { const target = routeFor(task); if (target) router.push(target) }

const filters = computed(() => buildTaskFilters({
  focusedTask: focusedTask.value,
  myTasks: myTasks.value,
  user: user.value,
  status: statusFilter.value,
  priority: priorityFilter.value,
  due: dueFilter.value,
}))
const taskFields = ['name', 'title', 'description', 'status', 'priority', 'due_date', 'assigned_to', 'reference_doctype', 'reference_docname', 'modified', 'callback_call_log', 'callback_result', 'callback_notes']
async function fetchPage(index) {
  return call('frappe.client.get_list', { doctype: TASK_DOCTYPE, fields: taskFields, filters: filters.value, order_by: 'modified desc', limit_start: index * pageSize, limit_page_length: pageSize })
}
let fetchId = 0
async function loadTasks() {
  const currentId = ++fetchId
  loading.value = true
  loadingMore.value = false
  error.value = ''
  page.value = 0
  hasMore.value = false
  try {
    const result = await fetchPage(0)
    if (currentId !== fetchId) return
    tasks.value = result || []
    page.value = 1
    hasMore.value = tasks.value.length === pageSize
    loadRelatedLabels(tasks.value)
  } catch (e) { if (currentId === fetchId) error.value = e.message || __('Unable to load tasks') }
  finally { if (currentId === fetchId) loading.value = false }
}
async function loadMore() {
  if (loadingMore.value || loading.value || !hasMore.value) return

  const currentId = ++fetchId
  const currentPage = page.value
  loadingMore.value = true
  error.value = ''
  try {
    const result = await fetchPage(currentPage)
    if (currentId !== fetchId) return

    const nextTasks = result || []
    const loadedNames = new Set(tasks.value.map((task) => task.name))
    tasks.value = [
      ...tasks.value,
      ...nextTasks.filter((task) => !loadedNames.has(task.name)),
    ]
    page.value = currentPage + 1
    hasMore.value = nextTasks.length === pageSize
    loadRelatedLabels(tasks.value)
  } catch (e) {
    if (currentId === fetchId) error.value = e.message || __('Unable to load more tasks')
  } finally {
    if (currentId === fetchId) loadingMore.value = false
  }
}
watch([myTasks, statusFilter, priorityFilter, dueFilter], () => {
  router.replace({
    query: buildTaskFilterQuery(route.query, {
      myTasks: myTasks.value,
      status: statusFilter.value,
      priority: priorityFilter.value,
      due: dueFilter.value,
    }),
  })
  loadTasks()
})
function resetFilters() {
  const defaults = defaultTaskFilterState()
  myTasks.value = defaults.myTasks
  statusFilter.value = defaults.status
  priorityFilter.value = defaults.priority
  dueFilter.value = defaults.due
}
async function loadUsers() {
  try { users.value = await call('frappe.client.get_list', { doctype: 'User', fields: ['name', 'full_name'], filters: [['enabled', '=', 1], ['name', '!=', 'Guest']], limit_page_length: 500 }) || [] }
  catch (e) { users.value = user.value ? [{ name: user.value, full_name: user.value }] : [] }
}
const referenceTitleField = { 'DoubleT Lead': 'first_name', 'DoubleT Deal': 'deal_title', 'DoubleT Contact': 'first_name', 'DoubleT Company': 'company_name' }
let referenceFetchId = 0
watch(() => form.value.reference_doctype, async (doctype) => {
  const currentId = ++referenceFetchId
  relatedRecords.value = []
  if (!doctype) return
  try {
    const titleField = referenceTitleField[doctype]
    const data = await call('frappe.client.get_list', { doctype, fields: ['name', titleField], limit_page_length: 500, order_by: 'modified desc' })
    if (currentId !== referenceFetchId) return
    relatedRecords.value = (data || []).map((item) => ({ name: item.name, label: `${item[titleField] || item.name} (${item.name})` }))
    if (form.value.reference_docname && !relatedRecords.value.some((r) => r.name === form.value.reference_docname)) relatedRecords.value.unshift({ name: form.value.reference_docname, label: form.value.reference_docname })
  } catch (e) { saveError.value = e.message || __('Unable to load related records') }
})
function startCreate() { editingName.value = ''; form.value = emptyForm(); saveError.value = ''; editorOpen.value = true; loadUsers() }
function startEdit(task) {
  if (task.callback_call_log) {
    router.push({ name: 'CallDetail', params: { callId: task.callback_call_log }, query: { from: 'task' } })
    return
  }
  editingName.value = task.name
  form.value = { ...emptyForm(), ...task, due_date: task.due_date ? task.due_date.replace(' ', 'T').slice(0, 16) : '' }
  saveError.value = ''; editorOpen.value = true; loadUsers()
}
async function saveTask() {
  saving.value = true; saveError.value = ''
  try {
    const data = { ...form.value }
    delete data.name; delete data.modified
    delete data.callback_call_log; delete data.callback_result; delete data.callback_notes
    data.due_date = data.due_date ? `${data.due_date.replace('T', ' ')}:00` : null
    if (!data.reference_doctype) data.reference_docname = ''
    if (editingName.value) {
      await call('frappe.client.set_value', { doctype: TASK_DOCTYPE, name: editingName.value, fieldname: data })
    } else {
      await call('frappe.client.insert', { doc: { doctype: TASK_DOCTYPE, ...data } })
    }
    editorOpen.value = false
    await loadTasks()
  } catch (e) { saveError.value = e.message || __('Unable to save task') }
  finally { saving.value = false }
}
async function deleteTask() {
  if (!window.confirm(__('Delete this task?'))) return
  saving.value = true; saveError.value = ''
  try { await call('frappe.client.delete', { doctype: TASK_DOCTYPE, name: editingName.value }); editorOpen.value = false; await loadTasks() }
  catch (e) { saveError.value = e.message || __('Unable to delete task') }
  finally { saving.value = false }
}
function clearFocusedTask() {
  const { task, ...query } = route.query
  return router.push({ name: 'Tasks', query })
}

watch(focusedTask, () => loadTasks())
const referenceTitleFields = {
  'DoubleT Lead': ['first_name', 'last_name', 'company_name'],
  'DoubleT Deal': ['deal_title'],
  'DoubleT Contact': ['first_name', 'last_name'],
  'DoubleT Company': ['company_name'],
}
function formatReferenceLabel(doctype, row) {
  if (!row) return ''
  if (doctype === 'DoubleT Deal') return row.deal_title || row.name
  if (doctype === 'DoubleT Company') return row.company_name || row.name
  return [row.first_name, row.last_name].filter(Boolean).join(' ') || row.company_name || row.name
}
let relatedLabelsFetchId = 0
async function loadRelatedLabels(taskRows) {
  const currentId = ++relatedLabelsFetchId
  const grouped = {}
  for (const task of taskRows || []) {
    if (!task?.reference_doctype || !task?.reference_docname) continue
    if (!referenceTitleFields[task.reference_doctype]) continue
    const key = `${task.reference_doctype}:${task.reference_docname}`
    if (relatedLabels.value[key]) continue
    if (!grouped[task.reference_doctype]) grouped[task.reference_doctype] = new Set()
    grouped[task.reference_doctype].add(task.reference_docname)
  }
  const entries = Object.entries(grouped)
  if (!entries.length) return
  const updates = {}
  await Promise.all(entries.map(async ([doctype, nameSet]) => {
    const names = [...nameSet]
    try {
      const rows = await call('frappe.client.get_list', {
        doctype,
        fields: ['name', ...referenceTitleFields[doctype]],
        filters: { name: ['in', names] },
        limit_page_length: names.length,
      })
      for (const row of rows || []) {
        updates[`${doctype}:${row.name}`] = formatReferenceLabel(doctype, row) || row.name
      }
    } catch {
      // Restricted records fall back to their ID without blocking the task list.
    }
  }))
  if (currentId === relatedLabelsFetchId && Object.keys(updates).length) {
    relatedLabels.value = { ...relatedLabels.value, ...updates }
  }
}

onMounted(async () => {
  loadUsers()
  loadTasks()
  canCreate.value = (await getCreatePermission(call, TASK_DOCTYPE)).allowed
})
</script>

<style scoped>
.task-page {
  color: #172033;
}

.task-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  padding: 24px 30px;
  background: #fff;
  border-bottom: 1px solid #e9edf3;
}

.task-heading {
  font-size: 24px;
  font-weight: 700;
  letter-spacing: -0.7px;
}

.task-subtitle {
  margin-top: 4px;
  color: #8893a3;
  font-size: 13px;
}

.task-stats {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  padding: 20px 30px 16px;
}

.task-stat-card {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.stat-label {
  font-size: 13px;
  color: #778397;
}

.stat-number {
  font-size: 29px;
  font-weight: 700;
  letter-spacing: -1px;
}

.stat-danger {
  color: #dc4545;
}

.stat-hint {
  font-size: 12px;
  color: #a0a8b6;
}

.task-toolbar {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin: 0 30px 16px;
  padding: 12px 16px;
}

.task-toolbar-left {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 20px;
}

.task-check,
.task-filter {
  display: flex;
  align-items: center;
  gap: 9px;
  font-size: 13px;
  font-weight: 500;
}

.task-check input {
  width: 15px;
  height: 15px;
  accent-color: #4f46e5;
}

.task-filter select {
  padding: 8px 30px 8px 12px;
  background: #fff;
  border: 1px solid #e1e6ee;
  border-radius: 8px;
  outline: none;
}

.task-filter select:focus {
  border-color: #818cf8;
}

.task-content {
  margin: 0 30px 24px;
  overflow: auto;
  min-height: 0;
  background: #fff;
  border: 1px solid #e9edf3;
  border-radius: 12px;
  flex: 1;
}

.task-table-wrap {
  overflow-x: auto;
}

.task-table {
  width: 100%;
  border-collapse: collapse;
  text-align: left;
  font-size: 13px;
  white-space: nowrap;
}

.task-table th {
  padding: 17px 20px;
  background: #fafbfc;
  color: #8490a2;
  font-weight: 600;
  border-bottom: 1px solid #edf0f5;
}

.task-table td {
  padding: 18px 20px;
  border-bottom: 1px solid #f0f2f6;
}

.task-table tbody tr:hover {
  background: #f8faff;
}

.task-title-button {
  font-weight: 600;
  color: #253047;
  text-align: left;
}

.task-title-button:hover {
  color: #4f46e5;
}

.task-description {
  margin-top: 4px;
  color: #98a2b3;
  font-size: 12px;
  max-width: 320px;
}

.task-status,
.task-priority {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  font-size: 12px;
  font-weight: 600;
}

.task-status {
  padding: 6px 10px;
  border-radius: 20px;
  background: #f1f3f6;
  color: #64748b;
}

.status-dot,
.priority-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: currentColor;
}

.status-todo {
  background: #eff6ff;
  color: #2563eb;
}

.status-in-progress {
  background: #fff7ed;
  color: #ea580c;
}

.status-done {
  background: #ecfdf5;
  color: #059669;
}

.status-canceled {
  background: #fef2f2;
  color: #dc2626;
}

.priority-low {
  color: #64748b;
}

.priority-medium {
  color: #2563eb;
}

.priority-high {
  color: #ea580c;
}

.priority-urgent {
  color: #dc2626;
}

.task-due {
  color: #68758a;
  font-size: 12px;
}

.task-due-overdue {
  color: #dc2626;
  font-weight: 600;
}

.task-assignee {
  display: inline-flex;
  align-items: center;
  gap: 9px;
}

.assignee-avatar {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 29px;
  height: 29px;
  border-radius: 50%;
  background: #eef2ff;
  color: #4f46e5;
  font-weight: 700;
  flex-shrink: 0;
}

.task-related-link {
  color: #4f46e5;
  font-weight: 500;
}

.task-related-link:hover {
  text-decoration: underline;
}

.task-muted {
  color: #a0a8b6;
}

.task-action-cell {
  text-align: right;
}

.task-load-more {
  display: flex;
  justify-content: center;
  padding: 18px;
}

.task-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  min-height: 340px;
  color: #8993a3;
}

.task-empty h3 {
  font-size: 17px;
  font-weight: 600;
  color: #344054;
}

.task-empty p {
  font-size: 13px;
}

.empty-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 58px;
  height: 58px;
  border-radius: 16px;
  background: #eef2ff;
  color: #4f46e5;
  font-size: 28px;
}

/* Modal */
.task-modal-overlay {
  position: fixed;
  inset: 0;
  z-index: 50;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
  background: rgba(15, 23, 42, .48);
  backdrop-filter: blur(3px);
}

.task-modal {
  width: 100%;
  max-width: 580px;
  max-height: 90vh;
  overflow-y: auto;
  background: #fff;
  border-radius: 16px;
  box-shadow: 0 25px 70px rgba(0, 0, 0, .16);
}

.task-modal-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  padding: 24px 26px 20px;
  border-bottom: 1px solid #edf0f4;
}

.task-modal-header h2 {
  font-size: 19px;
  font-weight: 700;
}

.task-modal-header p {
  margin-top: 5px;
  font-size: 12px;
  color: #98a2b3;
}

.task-close {
  border: none;
  background: #f3f5f8;
  border-radius: 8px;
  width: 30px;
  height: 30px;
  cursor: pointer;
}

.task-modal-body {
  display: grid;
  gap: 18px;
  padding: 24px 26px;
}

.task-field {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.task-field > span {
  font-size: 12px;
  font-weight: 600;
  color: #475467;
}

.task-field b {
  color: #ef4444;
}

.task-field input,
.task-field select,
.task-field textarea {
  width: 100%;
  min-width: 0;
  padding: 11px 13px;
  border: 1px solid #dfe4ec;
  border-radius: 9px;
  background: #fff;
  color: #253047;
  font-size: 13px;
  outline: none;
  transition: border-color .15s, box-shadow .15s;
}

.task-field textarea {
  resize: vertical;
}

.task-field input:focus,
.task-field select:focus,
.task-field textarea:focus {
  border-color: #818cf8;
  box-shadow: 0 0 0 3px rgba(99,102,241,.1);
}

.task-form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}

.task-section-title {
  padding-top: 10px;
  border-top: 1px solid #edf0f4;
  font-size: 13px;
  font-weight: 700;
  color: #344054;
}

.task-modal-footer {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 17px 26px;
  background: #fafbfc;
  border-top: 1px solid #edf0f4;
}

.task-footer-spacer {
  flex: 1;
}

.task-error {
  margin: 12px 0;
  padding: 12px;
  background: #fef2f2;
  border-radius: 8px;
  color: #dc2626;
  font-size: 12px;
}

@media (max-width: 768px) {
  .task-header {
    padding: 18px;
  }

  .task-stats {
    padding: 16px;
    gap: 8px;
  }

  .task-stat-card {
    padding: 12px;
  }

  .stat-number {
    font-size: 23px;
  }

  .task-toolbar {
    margin: 0 16px 16px;
  }

  .task-content {
    margin: 0 16px 16px;
  }

  .task-form-grid {
    grid-template-columns: 1fr;
  }
}
</style>
