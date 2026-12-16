<template>
  <details open class="border-b">
    <summary
      class="flex cursor-pointer items-center justify-between gap-2 px-5 py-4 text-sm font-semibold text-ink-gray-9"
    >
      <div class="flex min-w-0 items-center gap-2">
        <span class="truncate">{{ __('Stage Playbook') }}</span>
        <span
          v-if="!loading && !loadError && steps.length"
          class="inline-flex shrink-0 items-center rounded-full bg-surface-gray-2 px-2 py-0.5 text-[11px] font-medium tabular-nums text-ink-gray-7"
        >
          {{ progress.completed }}/{{ progress.total }}
        </span>
      </div>

      <button
        v-if="canManagePlaybooks"
        type="button"
        class="shrink-0 rounded-md px-2 py-1 text-xs font-normal text-ink-gray-6 hover:bg-surface-gray-2 hover:text-ink-gray-9"
        @click.prevent.stop="openConfigure"
      >
        {{ __('Configure') }}
      </button>
    </summary>

    <!-- LOADING -->
    <div v-if="loading" class="space-y-2 px-5 pb-5">
      <div class="h-10 animate-pulse rounded-lg bg-surface-gray-2" />
      <div class="h-14 animate-pulse rounded-lg bg-surface-gray-2" />
    </div>

    <!-- ERROR -->
    <div v-else-if="loadError" class="space-y-2 px-5 pb-5">
      <div
        role="alert"
        class="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700"
      >
        {{ loadError }}
      </div>
      <Button
        v-if="!isPermissionError"
        variant="subtle"
        size="sm"
        @click="fetchPlaybook"
      >
        {{ __('Retry') }}
      </Button>
    </div>

    <!-- CONTENT -->
    <div v-else class="space-y-3 px-5 pb-5">
      <div
        v-if="playbookSummary"
        class="rounded-lg border border-blue-100 bg-blue-50/70 px-3 py-2 text-xs text-blue-900"
      >
        {{ playbookSummary }}
      </div>

      <div
        v-if="tasksRestricted"
        class="rounded-md border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800"
      >
        {{ __('Task details are hidden because you do not have permission to read Tasks.') }}
      </div>

      <div v-if="!steps.length" class="text-xs text-ink-gray-5">
        {{ __('No playbook steps configured for this stage yet.') }}
      </div>

      <template v-else>
        <!-- Progress Bar -->
        <div class="space-y-1">
          <div class="flex items-center justify-between text-[11px] text-ink-gray-6">
            <span>{{ stageLabel }}</span>
            <span class="tabular-nums">{{ progress.percent }}%</span>
          </div>
          <div class="h-1.5 w-full overflow-hidden rounded-full bg-surface-gray-2">
            <div
              class="h-full rounded-full bg-gray-900 transition-all duration-200"
              :style="{ width: `${progress.percent}%` }"
            />
          </div>
        </div>

        <!-- Steps -->
        <div class="space-y-2">
          <div
            v-for="step in steps"
            :key="step.step_key"
            class="min-w-0 space-y-1.5 rounded-lg border border-outline-gray-1 bg-gray-50/70 p-3"
          >
            <div class="flex items-start gap-2.5">
              <button
                type="button"
                class="mt-0.5 flex size-4 shrink-0 items-center justify-center rounded border transition-colors"
                :class="
                  step.is_done
                    ? 'border-gray-900 bg-gray-900 text-white'
                    : 'border-outline-gray-3 bg-white text-transparent hover:border-gray-600'
                "
                :disabled="busyStepKey === step.step_key || tasksRestricted"
                :aria-label="
                  step.is_done
                    ? __('Mark step as incomplete')
                    : __('Mark step as complete')
                "
                :aria-pressed="Boolean(step.is_done)"
                @click="toggleStep(step)"
              >
                <FeatherIcon name="check" class="size-3" />
              </button>

              <div class="min-w-0 flex-1 space-y-1">
                <div class="flex flex-wrap items-center justify-between gap-1.5">
                  <span
                    class="break-words text-sm font-medium"
                    :class="step.is_done ? 'line-through text-ink-gray-5' : 'text-ink-gray-9'"
                  >
                    {{ step.step_title }}
                  </span>

                  <div class="flex flex-wrap items-center gap-1">
                    <span
                      v-if="step.is_required"
                      class="inline-flex items-center rounded-full border border-purple-200 bg-purple-50 px-1.5 py-0.5 text-[10px] font-medium text-purple-700"
                    >
                      {{ __('Required') }}
                    </span>
                    <span
                      v-if="step.auto_create_task"
                      class="inline-flex items-center rounded-full border border-emerald-200 bg-emerald-50 px-1.5 py-0.5 text-[10px] font-medium text-emerald-700"
                    >
                      {{ __('Auto-Task') }}
                    </span>
                    <span
                      class="inline-flex items-center rounded-full border px-1.5 py-0.5 text-[10px] font-medium"
                      :class="priorityBadgeClass(step.default_priority)"
                    >
                      {{ __(step.default_priority) }}
                    </span>
                  </div>
                </div>

                <p
                  v-if="step.step_description"
                  class="break-words text-xs text-ink-gray-6"
                >
                  {{ step.step_description }}
                </p>

                <div class="flex flex-wrap items-center justify-between gap-2 pt-0.5 text-[11px] text-ink-gray-6">
                  <div v-if="step.task" class="flex flex-wrap items-center gap-1.5">
                    <span class="rounded bg-surface-gray-2 px-1.5 py-0.5 font-medium text-ink-gray-8">
                      {{ __(step.task.status) }}
                    </span>
                    <span v-if="step.task.due_date" class="tabular-nums">
                      {{ formatDueDate(step.task.due_date) }}
                    </span>
                  </div>
                  <div v-else class="text-ink-gray-5">
                    {{ __('No task created yet') }}
                  </div>

                  <button
                    v-if="!step.task && canCreateTasks"
                    type="button"
                    class="rounded px-1.5 py-0.5 text-[11px] font-medium text-blue-700 hover:bg-blue-50 disabled:opacity-50"
                    :disabled="busyStepKey === step.step_key"
                    @click="createStepTask(step)"
                  >
                    + {{ __('Create Task') }}
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </template>
    </div>
  </details>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Button, FeatherIcon, call, toast } from 'frappe-ui'
import { isRecordPermissionError, recordErrorText } from '@/utils/recordErrors'
import { computePlaybookProgress, priorityBadgeClass } from '@/utils/stagePlaybook'

const props = defineProps({
  deal: {
    type: Object,
    required: true,
  },
  refreshKey: {
    type: Number,
    default: 0,
  },
})

const emit = defineEmits(['task-updated'])

const router = useRouter()
const loading = ref(false)
const loadError = ref('')
const isPermissionError = ref(false)
const playbookSummary = ref('')
const stageLabel = ref('')
const steps = ref([])
const canManagePlaybooks = ref(false)
const canCreateTasks = ref(false)
const tasksRestricted = ref(false)
const busyStepKey = ref('')
let activeRequestId = 0

const progress = computed(() => computePlaybookProgress(steps.value))

function applyPayload(data) {
  playbookSummary.value = data?.playbook_summary || ''
  stageLabel.value = data?.stage_name || data?.stage || ''
  steps.value = Array.isArray(data?.steps) ? data.steps : []
  canManagePlaybooks.value = Boolean(data?.can_manage_playbooks)
  canCreateTasks.value = Boolean(data?.can_create_tasks)
  tasksRestricted.value = Boolean(data?.tasks_restricted)
}

async function fetchPlaybook() {
  if (!props.deal?.name) return
  const reqId = ++activeRequestId
  loading.value = true
  loadError.value = ''
  isPermissionError.value = false
  try {
    const res = await call('doublet_crm.api.stage_playbook.get_deal_playbook', {
      deal: props.deal.name,
    })
    if (reqId !== activeRequestId) return
    applyPayload(res)
  } catch (e) {
    if (reqId !== activeRequestId) return
    isPermissionError.value = isRecordPermissionError(e)
    loadError.value = recordErrorText(e) || __('Unable to load Stage Playbook.')
  } finally {
    if (reqId === activeRequestId) {
      loading.value = false
    }
  }
}

async function toggleStep(step) {
  if (!props.deal?.name || busyStepKey.value) return
  busyStepKey.value = step.step_key
  try {
    const res = await call('doublet_crm.api.stage_playbook.toggle_playbook_step', {
      deal: props.deal.name,
      step_key: step.step_key,
      done: step.is_done ? 0 : 1,
    })
    applyPayload(res)
    emit('task-updated')
  } catch (e) {
    toast.error(recordErrorText(e) || __('Action failed.'))
  } finally {
    busyStepKey.value = ''
  }
}

async function createStepTask(step) {
  if (!props.deal?.name || busyStepKey.value) return
  busyStepKey.value = step.step_key
  try {
    const res = await call('doublet_crm.api.stage_playbook.create_playbook_task', {
      deal: props.deal.name,
      step_key: step.step_key,
    })
    applyPayload(res)
    toast.success(__('Task created'))
    emit('task-updated')
  } catch (e) {
    toast.error(recordErrorText(e) || __('Action failed.'))
  } finally {
    busyStepKey.value = ''
  }
}

function formatDueDate(value) {
  if (!value) return ''
  return String(value).slice(0, 10)
}

function openConfigure() {
  router.push({
    name: 'StagePlaybooks',
    query: props.deal?.stage ? { stage: props.deal.stage } : undefined,
  })
}

watch(
  () => [props.deal?.name, props.deal?.stage, props.deal?.stage_entered_on, props.refreshKey],
  () => {
    fetchPlaybook()
  },
  { immediate: true }
)
</script>
