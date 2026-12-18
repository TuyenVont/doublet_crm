<template>
  <div class="flex min-h-0 flex-1 flex-col overflow-hidden bg-surface-white">
    <!-- Sub-tab Bar & Owner Filter -->
    <div class="flex flex-wrap items-center justify-between gap-2 border-b border-outline-gray-2/60 px-3 py-2.5 sm:px-5">
      <div class="flex items-center gap-1.5">
        <button
          type="button"
          class="inline-flex h-8 items-center gap-1.5 rounded-md border px-3 text-sm font-medium transition-colors"
          :class="
            activeSubTab === 'queue'
              ? 'border-ink-gray-9 bg-ink-gray-9 text-white'
              : 'border-outline-gray-2 bg-surface-white text-ink-gray-7 hover:bg-surface-gray-1'
          "
          @click="activeSubTab = 'queue'"
        >
          <FeatherIcon name="zap" class="size-3.5" />
          <span>{{ __('Triage Queue') }}</span>
          <span
            class="rounded-full px-1.5 py-0.5 text-xs tabular-nums"
            :class="activeSubTab === 'queue' ? 'bg-white/20 text-white' : 'bg-surface-gray-2 text-ink-gray-7'"
          >
            {{ summary.total }}
          </span>
        </button>

        <button
          type="button"
          class="inline-flex h-8 items-center gap-1.5 rounded-md border px-3 text-sm font-medium transition-colors"
          :class="
            activeSubTab === 'deals'
              ? 'border-ink-gray-9 bg-ink-gray-9 text-white'
              : 'border-outline-gray-2 bg-surface-white text-ink-gray-7 hover:bg-surface-gray-1'
          "
          @click="activeSubTab = 'deals'"
        >
          <FeatherIcon name="briefcase" class="size-3.5" />
          <span>{{ __('Deals needing follow-up') }}</span>
          <span
            class="rounded-full px-1.5 py-0.5 text-xs tabular-nums"
            :class="activeSubTab === 'deals' ? 'bg-white/20 text-white' : 'bg-surface-gray-2 text-ink-gray-7'"
          >
            {{ dealsNeedingFollowup.length }}
          </span>
        </button>
      </div>

      <div class="flex items-center gap-2">
        <button
          type="button"
          class="inline-flex h-8 items-center gap-1.5 rounded-md border px-2.5 text-xs font-medium transition-colors"
          :class="
            myOnly
              ? 'border-blue-300 bg-blue-50 text-blue-700'
              : 'border-outline-gray-2 bg-surface-white text-ink-gray-7 hover:bg-surface-gray-1'
          "
          @click="toggleMyOnly"
        >
          <FeatherIcon name="user" class="size-3.5" />
          <span>{{ __('My Tasks') }}</span>
        </button>
        <Button
          variant="subtle"
          icon="refresh-cw"
          :loading="loading"
          :aria-label="__('Refresh')"
          @click="loadQueue"
        />
      </div>
    </div>

    <!-- Loading State -->
    <div
      v-if="loading && !queue.length && !dealsNeedingFollowup.length"
      class="flex flex-1 items-center justify-center p-8 text-sm text-ink-gray-6"
    >
      {{ __('Loading triage queue...') }}
    </div>

    <!-- Error State -->
    <div
      v-else-if="errorMessage"
      class="m-4 flex flex-col items-start gap-2 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700 sm:m-5"
    >
      <div class="font-medium">{{ errorMessage }}</div>
      <Button
        variant="subtle"
        :label="__('Retry')"
        iconLeft="refresh-cw"
        @click="loadQueue"
      />
    </div>

    <!-- Sub-tab 1: Triage Queue -->
    <div
      v-else-if="activeSubTab === 'queue'"
      class="grid min-h-0 flex-1 grid-cols-1 overflow-hidden lg:grid-cols-12"
    >
      <!-- Empty Queue -->
      <div
        v-if="!queue.length"
        class="col-span-full flex flex-col items-center justify-center gap-2 p-8 text-center"
      >
        <FeatherIcon name="check-circle" class="size-8 text-green-600" />
        <div class="text-base font-medium text-ink-gray-9">
          {{ __('All caught up!') }}
        </div>
        <div class="text-sm text-ink-gray-6">
          {{ __('No open tasks need triage right now.') }}
        </div>
      </div>

      <template v-else>
        <!-- Left: Ranked Queue List -->
        <div class="min-h-0 overflow-y-auto border-b border-outline-gray-2/60 lg:col-span-5 lg:border-b-0 lg:border-r">
          <div class="divide-y divide-outline-gray-2/60">
            <button
              v-for="(item, idx) in queue"
              :key="item.name"
              type="button"
              class="flex w-full flex-col gap-1.5 px-4 py-3 text-left transition-colors hover:bg-surface-gray-1/70"
              :class="activeTask && activeTask.name === item.name ? 'bg-blue-50/60 ring-1 ring-inset ring-blue-200' : ''"
              @click="selectTask(item)"
            >
              <div class="flex items-start justify-between gap-2">
                <span class="line-clamp-1 text-sm font-medium text-ink-gray-9">
                  {{ idx + 1 }}. {{ item.title || item.name }}
                </span>
                <span
                  class="shrink-0 rounded border px-1.5 py-0.5 text-[11px] font-medium"
                  :class="getTriageBucketClass(item.triage_bucket)"
                >
                  {{ __(getTriageBucketLabel(item.triage_bucket)) }}
                </span>
              </div>
              <div class="flex flex-wrap items-center gap-2 text-xs text-ink-gray-6">
                <span
                  class="rounded border px-1.5 py-0.5 text-[11px] font-medium"
                  :class="getPriorityBadgeClass(item.priority)"
                >
                  {{ __(item.priority || 'Medium') }}
                </span>
                <span v-if="item.is_callback" class="rounded bg-purple-50 px-1.5 py-0.5 text-[11px] font-medium text-purple-700">
                  {{ __('Callback') }}
                </span>
                <span class="tabular-nums">{{ formatDateDdMmYyyy(item.due_date) }}</span>
                <span v-if="item.reference_title" class="truncate">
                  · {{ item.reference_title }}
                </span>
              </div>
            </button>
          </div>
        </div>

        <!-- Right: Focused Task Card -->
        <div class="flex min-h-0 flex-col justify-between overflow-y-auto p-4 sm:p-6 lg:col-span-7">
          <div v-if="activeTask" class="space-y-4">
            <div class="flex flex-wrap items-start justify-between gap-3">
              <div class="min-w-0 flex-1">
                <div class="flex flex-wrap items-center gap-2">
                  <span
                    class="rounded border px-2 py-0.5 text-xs font-medium"
                    :class="getTriageBucketClass(activeTask.triage_bucket)"
                  >
                    {{ __(getTriageBucketLabel(activeTask.triage_bucket)) }}
                  </span>
                  <span
                    class="rounded border px-2 py-0.5 text-xs font-medium"
                    :class="getPriorityBadgeClass(activeTask.priority)"
                  >
                    {{ __(activeTask.priority || 'Medium') }}
                  </span>
                  <span class="rounded bg-surface-gray-2 px-2 py-0.5 text-xs font-medium text-ink-gray-7">
                    {{ __(activeTask.status) }}
                  </span>
                  <span class="text-xs text-ink-gray-5 tabular-nums">
                    {{ __('Score') }}: {{ activeTask.triage_score }}
                  </span>
                </div>
                <h3 class="mt-2 text-lg font-semibold text-ink-gray-9">
                  {{ activeTask.title || activeTask.name }}
                </h3>
              </div>

              <Button
                variant="subtle"
                iconRight="chevron-right"
                :label="__('Skip to next')"
                @click="advanceToNext(activeTask.name)"
              />
            </div>

            <div class="grid grid-cols-1 gap-3 rounded-lg border border-outline-gray-2 bg-surface-gray-1/40 p-3.5 text-sm sm:grid-cols-2">
              <div>
                <div class="text-xs text-ink-gray-5">{{ __('Due Date') }}</div>
                <div class="mt-0.5 font-medium text-ink-gray-9 tabular-nums">
                  {{ formatDateDdMmYyyy(activeTask.due_date) }}
                </div>
              </div>
              <div>
                <div class="text-xs text-ink-gray-5">{{ __('Assignee') }}</div>
                <div class="mt-0.5 font-medium text-ink-gray-9">
                  {{ activeTask.assigned_to_name || activeTask.assigned_to || __('Unassigned') }}
                </div>
              </div>
              <div v-if="activeTask.reference_doctype">
                <div class="text-xs text-ink-gray-5">{{ __('Related Record') }}</div>
                <div class="mt-0.5 font-medium text-ink-gray-9">
                  {{ activeTask.reference_title || __('Restricted record') }}
                </div>
              </div>
              <div v-if="activeTask.playbook_stage">
                <div class="text-xs text-ink-gray-5">{{ __('Playbook Stage') }}</div>
                <div class="mt-0.5 font-medium text-ink-gray-9">
                  {{ activeTask.playbook_stage }}
                </div>
              </div>
            </div>

            <div v-if="activeTask.description" class="rounded-lg border border-outline-gray-2 p-3.5 text-sm text-ink-gray-8 whitespace-pre-wrap">
              {{ activeTask.description }}
            </div>

            <!-- Callback Outcome Selector -->
            <div
              v-if="activeTask.is_callback"
              class="rounded-lg border border-purple-200 bg-purple-50/50 p-3.5 space-y-2"
            >
              <div class="text-xs font-medium text-purple-800">
                {{ __('Callback Task Outcome (required to complete)') }}
              </div>
              <div class="flex flex-wrap gap-2">
                <button
                  v-for="opt in ['Reached', 'No Answer']"
                  :key="opt"
                  type="button"
                  class="rounded-md border px-3 py-1.5 text-xs font-medium transition-colors"
                  :class="
                    callbackOutcome === opt
                      ? 'border-purple-600 bg-purple-600 text-white'
                      : 'border-purple-200 bg-white text-purple-800 hover:bg-purple-50'
                  "
                  @click="callbackOutcome = opt"
                >
                  {{ __(opt) }}
                </button>
              </div>
            </div>

            <ErrorMessage v-if="actionError" :message="actionError" />
          </div>

          <!-- Action Bar -->
          <div
            v-if="activeTask"
            class="mt-6 flex flex-wrap items-center justify-end gap-2 border-t border-outline-gray-2 pt-4"
          >
            <Button
              v-if="activeTask.status !== 'In Progress'"
              variant="subtle"
              iconLeft="play"
              :loading="submittingAction === 'start'"
              :disabled="Boolean(submittingAction)"
              :label="__('Start')"
              @click="handleAction('start')"
            />
            <Button
              variant="subtle"
              iconLeft="clock"
              :loading="submittingAction === 'snooze'"
              :disabled="Boolean(submittingAction)"
              :label="__('Snooze')"
              @click="openSnoozeModal"
            />
            <Button
              variant="solid"
              iconLeft="check"
              :loading="submittingAction === 'complete'"
              :disabled="Boolean(submittingAction)"
              :label="__('Complete & Next')"
              @click="handleAction('complete')"
            />
          </div>
        </div>
      </template>
    </div>

    <!-- Sub-tab 2: Deals Needing Follow-up (Read-only + Quick Create Task) -->
    <div
      v-else
      class="min-h-0 flex-1 overflow-y-auto p-3 sm:p-5"
    >
      <div
        v-if="!dealsNeedingFollowup.length"
        class="flex flex-col items-center justify-center gap-2 p-8 text-center"
      >
        <FeatherIcon name="check-circle" class="size-8 text-green-600" />
        <div class="text-base font-medium text-ink-gray-9">
          {{ __('All open deals have active follow-up tasks.') }}
        </div>
      </div>

      <div v-else class="divide-y divide-outline-gray-2 rounded-lg border border-outline-gray-2 bg-surface-white">
        <div
          v-for="deal in dealsNeedingFollowup"
          :key="deal.name"
          class="flex flex-wrap items-center justify-between gap-3 px-4 py-3"
        >
          <div class="min-w-0 flex-1">
            <div class="flex flex-wrap items-center gap-2">
              <router-link
                :to="{ name: 'DealDetail', params: { dealId: deal.name } }"
                class="truncate text-sm font-semibold text-ink-gray-9 hover:underline"
              >
                {{ deal.deal_title }}
              </router-link>
              <span
                v-if="deal.overdue_task_count > 0"
                class="rounded bg-red-50 px-2 py-0.5 text-xs font-medium text-red-700"
              >
                {{ deal.overdue_task_count }} {{ __('overdue') }}
              </span>
              <span
                v-else
                class="rounded bg-amber-50 px-2 py-0.5 text-xs font-medium text-amber-700"
              >
                {{ __('No open tasks') }}
              </span>
            </div>
            <div class="mt-1 flex flex-wrap items-center gap-3 text-xs text-ink-gray-6">
              <span v-if="deal.stage">{{ deal.stage }}</span>
              <span v-if="deal.deal_owner_name">{{ deal.deal_owner_name }}</span>
              <span v-if="deal.expected_close_date" class="tabular-nums">
                {{ __('Expected Close') }}: {{ formatDateDdMmYyyy(deal.expected_close_date) }}
              </span>
            </div>
          </div>

          <Button
            variant="subtle"
            size="sm"
            iconLeft="plus"
            :label="__('Create Task')"
            @click="$emit('create-task-for-deal', deal)"
          />
        </div>
      </div>
    </div>

    <!-- Snooze Dialog -->
    <Dialog v-model="showSnoozeDialog" :options="{ title: __('Snooze Task'), size: 'sm' }">
      <template #body-content>
        <div
          class="space-y-3 rounded-lg bg-white p-1"
          style="background-color: #ffffff;"
        >
          <label class="block text-xs font-medium text-ink-gray-7">
            {{ __('New Due Date & Time') }} <span class="text-red-500">*</span>
          </label>
          <input
            v-model="snoozeDueDate"
            type="datetime-local"
            class="w-full rounded-md border border-outline-gray-2 bg-white px-3 py-2 text-sm text-ink-gray-9 focus:border-ink-gray-9 focus:outline-none"
          />
          <ErrorMessage v-if="snoozeError" :message="snoozeError" />
        </div>
      </template>
      <template #actions>
        <div class="flex w-full justify-end gap-2">
          <Button variant="subtle" :label="__('Cancel')" @click="showSnoozeDialog = false" />
          <Button
            variant="solid"
            :loading="submittingAction === 'snooze'"
            :label="__('Save')"
            @click="confirmSnooze"
          />
        </div>
      </template>
    </Dialog>
  </div>
</template>

<script setup>
import { Button, Dialog, ErrorMessage, FeatherIcon, call } from 'frappe-ui'
import { storeToRefs } from 'pinia'
import { computed, onMounted, ref } from 'vue'
import {
  buildDefaultSnoozeDatetime,
  computeNextTriageIndex,
  fetchTriageQueue,
  formatDateDdMmYyyy,
  getPriorityBadgeClass,
  getTriageBucketClass,
  getTriageBucketLabel,
  performTriageAction,
} from '@/utils/taskTriage'
import { sessionStore } from '@/stores/session'

const emit = defineEmits(['create-task-for-deal', 'task-updated'])

const { user } = storeToRefs(sessionStore())
const activeSubTab = ref('queue')
const myOnly = ref(true)
const loading = ref(false)
const errorMessage = ref('')
const queue = ref([])
const summary = ref({ total: 0, overdue: 0, due_today: 0, upcoming: 0, callback: 0 })
const dealsNeedingFollowup = ref([])
const selectedTaskName = ref('')
const callbackOutcome = ref('')
const submittingAction = ref('')
const actionError = ref('')

const showSnoozeDialog = ref(false)
const snoozeDueDate = ref('')
const snoozeError = ref('')

const activeTask = computed(() => {
  if (!queue.value.length) return null
  return queue.value.find((item) => item.name === selectedTaskName.value) || queue.value[0]
})

function selectTask(item) {
  selectedTaskName.value = item.name
  callbackOutcome.value = item.callback_result || ''
  actionError.value = ''
}

function advanceToNext(currentName) {
  if (!queue.value.length) {
    selectedTaskName.value = ''
    return
  }
  const nextIdx = computeNextTriageIndex(queue.value, currentName)
  if (nextIdx >= 0 && queue.value[nextIdx]) {
    selectTask(queue.value[nextIdx])
  }
}

async function loadQueue() {
  loading.value = true
  errorMessage.value = ''
  try {
    const res = await fetchTriageQueue(call, {
      owner: myOnly.value ? user.value : '',
      includeDeals: 1,
      limit: 50,
    })
    queue.value = res?.queue || []
    summary.value = res?.summary || { total: queue.value.length, overdue: 0, due_today: 0, upcoming: 0, callback: 0 }
    dealsNeedingFollowup.value = res?.deals_needing_followup || []
    if (queue.value.length && (!selectedTaskName.value || !queue.value.some((t) => t.name === selectedTaskName.value))) {
      selectTask(queue.value[0])
    }
  } catch (err) {
    errorMessage.value = err?.messages?.[0] || err?.message || __('Unable to load triage queue.')
  } finally {
    loading.value = false
  }
}

function toggleMyOnly() {
  myOnly.value = !myOnly.value
  loadQueue()
}

async function handleAction(action) {
  if (!activeTask.value) return
  const taskName = activeTask.value.name
  actionError.value = ''

  if (action === 'complete' && activeTask.value.is_callback && !callbackOutcome.value) {
    actionError.value = __('Select a callback outcome before completing this task.')
    return
  }

  submittingAction.value = action
  try {
    await performTriageAction(call, {
      taskName,
      action,
      callbackResult: action === 'complete' && activeTask.value.is_callback ? callbackOutcome.value : null,
    })
    emit('task-updated')
    if (action === 'complete') {
      const nextIdx = computeNextTriageIndex(queue.value, taskName)
      const nextCandidate = queue.value[nextIdx]?.name !== taskName ? queue.value[nextIdx]?.name : ''
      await loadQueue()
      if (nextCandidate && queue.value.some((t) => t.name === nextCandidate)) {
        const nextItem = queue.value.find((t) => t.name === nextCandidate)
        if (nextItem) selectTask(nextItem)
      }
    } else {
      await loadQueue()
    }
  } catch (err) {
    actionError.value = err?.messages?.[0] || err?.message || __('Unable to update task.')
  } finally {
    submittingAction.value = ''
  }
}

function openSnoozeModal() {
  snoozeError.value = ''
  snoozeDueDate.value = buildDefaultSnoozeDatetime(24)
  showSnoozeDialog.value = true
}

async function confirmSnooze() {
  if (!activeTask.value) return
  if (!snoozeDueDate.value) {
    snoozeError.value = __('Select a new due date and time.')
    return
  }
  snoozeError.value = ''
  submittingAction.value = 'snooze'
  try {
    const taskName = activeTask.value.name
    await performTriageAction(call, {
      taskName,
      action: 'snooze',
      dueDate: snoozeDueDate.value.replace('T', ' ') + ':00',
    })
    showSnoozeDialog.value = false
    emit('task-updated')
    const nextIdx = computeNextTriageIndex(queue.value, taskName)
    const nextCandidate = queue.value[nextIdx]?.name !== taskName ? queue.value[nextIdx]?.name : ''
    await loadQueue()
    if (nextCandidate && queue.value.some((t) => t.name === nextCandidate)) {
      const nextItem = queue.value.find((t) => t.name === nextCandidate)
      if (nextItem) selectTask(nextItem)
    }
  } catch (err) {
    snoozeError.value = err?.messages?.[0] || err?.message || __('Unable to snooze task.')
  } finally {
    submittingAction.value = ''
  }
}

defineExpose({ reload: loadQueue })

onMounted(() => {
  loadQueue()
})
</script>
