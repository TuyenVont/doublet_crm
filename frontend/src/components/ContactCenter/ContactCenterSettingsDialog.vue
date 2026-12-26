<template>
  <Dialog v-model="open" :options="{ title: __('Queue, SLA & Business Hours'), size: 'xl' }">
    <template #body-content>
      <div class="space-y-4 text-sm">
        <div class="flex flex-wrap items-center justify-between gap-2 border-b border-outline-gray-2 pb-2">
          <nav class="flex flex-wrap gap-1.5" :aria-label="__('Contact Center configuration sections')">
            <button
              v-for="tab in tabs"
              :key="tab.key"
              type="button"
              class="rounded-md px-3 py-1.5 text-xs font-medium transition-colors"
              :class="activeTab === tab.key ? 'bg-surface-gray-3 text-ink-gray-9' : 'text-ink-gray-6 hover:bg-surface-gray-1'"
              :aria-pressed="activeTab === tab.key"
              @click="activeTab = tab.key"
            >
              {{ tab.label }}
            </button>
          </nav>
          <Badge
            v-if="!loading && !canManage"
            :label="__('View only')"
            theme="gray"
          />
        </div>

        <p v-if="loading" class="py-6 text-center text-ink-gray-5" role="status">
          {{ __('Loading Contact Center settings…') }}
        </p>
        <div v-else-if="loadError" class="space-y-3 rounded-lg border border-red-200 bg-red-50 p-3">
          <p class="text-red-700" role="alert">{{ loadError }}</p>
          <Button :label="__('Retry')" @click="loadSettings" />
        </div>

        <div v-else class="max-h-[65dvh] space-y-4 overflow-y-auto pr-1">
          <!-- Tab 1: EXT-21 & CC-07 SLA / FRT -->
          <section v-if="activeTab === 'sla'" class="space-y-4">
            <label class="flex items-start gap-2.5">
              <input v-model="form.sla_enabled" type="checkbox" :disabled="!canManage" class="mt-0.5 rounded border-outline-gray-3" />
              <span>
                <span class="block font-medium text-ink-gray-9">{{ __('Enable SLA / FRT Tracking') }}</span>
                <span class="block text-xs text-ink-gray-6">{{ __('Track waiting time against Warning and Breach thresholds on unanswered conversations.') }}</span>
              </span>
            </label>

            <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <label class="block space-y-1">
                <span class="text-xs font-medium text-ink-gray-7">{{ __('Warning threshold (minutes)') }} *</span>
                <input
                  v-model.number="form.frt_warning_minutes"
                  type="number"
                  min="1"
                  max="10080"
                  :disabled="!canManage"
                  class="block h-9 w-full rounded-md border border-outline-gray-3 bg-surface-white px-3 text-sm tabular-nums"
                />
              </label>
              <label class="block space-y-1">
                <span class="text-xs font-medium text-ink-gray-7">{{ __('Breach threshold (minutes)') }} *</span>
                <input
                  v-model.number="form.frt_breach_minutes"
                  type="number"
                  min="2"
                  max="10080"
                  :disabled="!canManage"
                  class="block h-9 w-full rounded-md border border-outline-gray-3 bg-surface-white px-3 text-sm tabular-nums"
                />
              </label>
            </div>

            <label class="flex items-start gap-2.5">
              <input v-model="form.enable_sla_notifications" type="checkbox" :disabled="!canManage" class="mt-0.5 rounded border-outline-gray-3" />
              <span>
                <span class="block font-medium text-ink-gray-9">{{ __('Enable Overdue SLA Notifications') }}</span>
                <span class="block text-xs text-ink-gray-6">{{ __('Send one deduplicated in-app alert per milestone (Warning and Breached) to the assigned agent and managers.') }}</span>
              </span>
            </label>

            <div v-if="canManage" class="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-3">
              <span class="text-xs text-ink-gray-7">{{ __('Trigger an immediate SLA scan across active waiting threads.') }}</span>
              <Button size="sm" variant="subtle" :loading="checkingAlerts" :label="__('Check SLA Alerts Now')" @click="runSlaAlertScan" />
            </div>
          </section>

          <!-- Tab 2: CC-05 Business Hours & Out-of-Hours Auto-Reply -->
          <section v-else-if="activeTab === 'hours'" class="space-y-4">
            <div class="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-outline-gray-2 bg-surface-gray-1 px-3 py-2">
              <span class="text-xs text-ink-gray-7">{{ __('Current schedule status') }}</span>
              <Badge
                :label="inBusinessHours ? __('Within business hours') : __('Outside business hours')"
                :theme="inBusinessHours ? 'green' : 'orange'"
              />
            </div>

            <label class="block space-y-1">
              <span class="text-xs font-medium text-ink-gray-7">{{ __('Timezone') }} *</span>
              <input
                v-model="form.business_hours_timezone"
                type="text"
                :disabled="!canManage"
                placeholder="Asia/Ho_Chi_Minh"
                class="block h-9 w-full rounded-md border border-outline-gray-3 bg-surface-white px-3 text-sm"
              />
            </label>

            <div class="space-y-1.5">
              <span class="block text-xs font-medium text-ink-gray-7">{{ __('Working days') }}</span>
              <div class="flex flex-wrap gap-1.5">
                <button
                  v-for="day in weekdayOptions"
                  :key="day.code"
                  type="button"
                  :disabled="!canManage"
                  :aria-pressed="form.working_days_list.includes(day.code)"
                  class="min-h-[36px] rounded-md border px-2.5 py-1 text-xs font-medium transition-colors"
                  :class="form.working_days_list.includes(day.code)
                    ? 'border-ink-gray-9 bg-ink-gray-9 text-white'
                    : 'border-outline-gray-3 bg-surface-white text-ink-gray-7 hover:bg-surface-gray-1'"
                  @click="onToggleDay(day.code)"
                >
                  {{ day.label }}
                </button>
              </div>
            </div>

            <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <label class="block space-y-1">
                <span class="text-xs font-medium text-ink-gray-7">{{ __('Start time') }} *</span>
                <input
                  v-model="form.work_start_time"
                  type="time"
                  :disabled="!canManage"
                  class="block h-9 w-full rounded-md border border-outline-gray-3 bg-surface-white px-3 text-sm tabular-nums"
                />
              </label>
              <label class="block space-y-1">
                <span class="text-xs font-medium text-ink-gray-7">{{ __('End time') }} *</span>
                <input
                  v-model="form.work_end_time"
                  type="time"
                  :disabled="!canManage"
                  class="block h-9 w-full rounded-md border border-outline-gray-3 bg-surface-white px-3 text-sm tabular-nums"
                />
              </label>
            </div>

            <label class="flex items-start gap-2.5">
              <input v-model="form.enable_auto_reply" type="checkbox" :disabled="!canManage" class="mt-0.5 rounded border-outline-gray-3" />
              <span>
                <span class="block font-medium text-ink-gray-9">{{ __('Enable Out-of-Hours Auto-Reply') }}</span>
                <span class="block text-xs text-ink-gray-6">{{ __('Automatically send one response per off-hours window for inbound customer messages while keeping the thread in Needs reply.') }}</span>
              </span>
            </label>

            <label class="block space-y-1">
              <span class="text-xs font-medium text-ink-gray-7">{{ __('Out-of-hours message') }}</span>
              <textarea
                v-model="form.auto_reply_message"
                rows="3"
                maxlength="2000"
                :disabled="!canManage"
                class="block w-full rounded-md border border-outline-gray-3 bg-surface-white px-3 py-2 text-sm"
              />
            </label>
          </section>

          <!-- Tab 3: CC-04 Queue Round-Robin -->
          <section v-else class="space-y-4">
            <label class="flex items-start gap-2.5">
              <input v-model="form.enable_auto_assignment" type="checkbox" :disabled="!canManage" class="mt-0.5 rounded border-outline-gray-3" />
              <span>
                <span class="block font-medium text-ink-gray-9">{{ __('Enable Round-Robin Auto-Assignment') }}</span>
                <span class="block text-xs text-ink-gray-6">{{ __('Assign new unassigned conversations evenly across active Sales User / Sales Manager queue members without overwriting existing assignees.') }}</span>
              </span>
            </label>

            <div class="rounded-lg border border-outline-gray-2 bg-surface-gray-1 px-3 py-2 text-xs text-ink-gray-7">
              <span>{{ __('Active queue agents: {0}', [activeQueueCount]) }}</span>
              <span v-if="canManage && lastAssignedUser" class="ml-2">· {{ __('Last assigned: {0}', [lastAssignedUser]) }}</span>
            </div>

            <div v-if="canManage" class="flex flex-wrap gap-2">
              <select
                v-model="selectedAgent"
                :aria-label="__('Add agent to queue')"
                class="dt-filter-select h-9 min-w-0 flex-1 rounded-md border border-outline-gray-3 bg-surface-white text-sm"
              >
                <option value="">{{ __('Select active Sales agent to add…') }}</option>
                <option v-for="agent in availableAgentsToAdd" :key="agent.name" :value="agent.name">
                  {{ agent.full_name }} · {{ agent.name }}
                </option>
              </select>
              <Button :disabled="!selectedAgent" :label="__('Add Agent')" @click="addQueueAgent" />
            </div>

            <div v-if="form.queue_members.length" class="divide-y divide-outline-gray-1 rounded-lg border border-outline-gray-2">
              <div
                v-for="(member, index) in form.queue_members"
                :key="member.user"
                class="flex flex-wrap items-center justify-between gap-2 px-3 py-2.5"
              >
                <div class="min-w-0 flex-1">
                  <p class="truncate font-medium text-ink-gray-9">{{ member.full_name || member.user }}</p>
                  <p class="truncate text-xs text-ink-gray-5">{{ member.user }}</p>
                </div>
                <div class="flex items-center gap-2">
                  <label class="flex items-center gap-1.5 text-xs text-ink-gray-7">
                    <input v-model="member.is_active" type="checkbox" :disabled="!canManage" class="rounded border-outline-gray-3" />
                    <span>{{ __('Active') }}</span>
                  </label>
                  <Button
                    v-if="canManage"
                    size="sm"
                    variant="ghost"
                    :aria-label="__('Remove {0}', [member.user])"
                    :label="__('Remove')"
                    @click="form.queue_members.splice(index, 1)"
                  />
                </div>
              </div>
            </div>
            <p v-else class="rounded-lg border border-dashed border-outline-gray-3 p-4 text-center text-xs text-ink-gray-5">
              {{ canManage ? __('No agents in the Round-Robin queue yet.') : __('You are not currently enrolled in the Round-Robin queue.') }}
            </p>
          </section>

          <p v-if="saveError" class="text-sm text-red-700" role="alert">{{ saveError }}</p>
        </div>

        <div class="flex flex-wrap items-center justify-end gap-2 border-t border-outline-gray-2 pt-3">
          <Button :label="canManage ? __('Cancel') : __('Close')" :disabled="saving" @click="open = false" />
          <Button
            v-if="canManage && !loading && !loadError"
            variant="solid"
            :loading="saving"
            :label="__('Save Settings')"
            @click="save"
          />
        </div>
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { Badge, Button, Dialog, call, toast } from 'frappe-ui'
import { WEEKDAY_CODES, toggleWeekday, validateContactCenterSettingsDraft } from '@/utils/contactCenterQueueSla'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
})
const emit = defineEmits(['update:modelValue', 'saved'])

const open = computed({
  get: () => props.modelValue,
  set: value => emit('update:modelValue', value),
})

const activeTab = ref('sla')
const loading = ref(false)
const saving = ref(false)
const checkingAlerts = ref(false)
const loadError = ref('')
const saveError = ref('')
const canManage = ref(false)
const inBusinessHours = ref(true)
const eligibleAgents = ref([])
const lastAssignedUser = ref('')
const serverActiveQueueCount = ref(0)
const selectedAgent = ref('')

const form = reactive({
  sla_enabled: true,
  enable_sla_notifications: true,
  frt_warning_minutes: 15,
  frt_breach_minutes: 30,
  business_hours_timezone: 'Asia/Ho_Chi_Minh',
  working_days_list: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri'],
  work_start_time: '08:30',
  work_end_time: '17:30',
  enable_auto_reply: false,
  auto_reply_message: '',
  enable_auto_assignment: false,
  queue_members: [],
})

const tabs = computed(() => [
  { key: 'sla', label: __('SLA & Alerts') },
  { key: 'hours', label: __('Business Hours') },
  { key: 'queue', label: __('Auto-Assignment') },
])

const weekdayOptions = computed(() => WEEKDAY_CODES.map(code => ({ code, label: __(code) })))

const availableAgentsToAdd = computed(() => {
  const existing = new Set(form.queue_members.map(m => m.user))
  return eligibleAgents.value.filter(a => !existing.has(a.name))
})

const activeQueueCount = computed(() => {
  if (!canManage.value) return serverActiveQueueCount.value
  return form.queue_members.filter(m => m.is_active).length
})

function applyPayload(data) {
  canManage.value = Boolean(data.can_manage)
  inBusinessHours.value = Boolean(data.in_business_hours)
  form.sla_enabled = Boolean(data.sla_enabled)
  form.enable_sla_notifications = Boolean(data.enable_sla_notifications)
  form.frt_warning_minutes = Number(data.frt_warning_minutes || 15)
  form.frt_breach_minutes = Number(data.frt_breach_minutes || 30)
  form.business_hours_timezone = data.business_hours_timezone || 'Asia/Ho_Chi_Minh'
  form.working_days_list = Array.isArray(data.working_days_list) ? [...data.working_days_list] : ['Mon', 'Tue', 'Wed', 'Thu', 'Fri']
  form.work_start_time = data.work_start_time || '08:30'
  form.work_end_time = data.work_end_time || '17:30'
  form.enable_auto_reply = Boolean(data.enable_auto_reply)
  form.auto_reply_message = data.auto_reply_message || ''
  form.enable_auto_assignment = Boolean(data.enable_auto_assignment)
  form.queue_members = (data.queue_members || []).map(item => ({
    user: item.user,
    full_name: item.full_name || item.user,
    is_active: Boolean(item.is_active),
  }))
  eligibleAgents.value = data.eligible_agents || []
  lastAssignedUser.value = data.last_assigned_user || ''
  serverActiveQueueCount.value = Number(data.active_queue_count || 0)
  selectedAgent.value = ''
}

async function loadSettings() {
  loading.value = true
  loadError.value = ''
  saveError.value = ''
  try {
    const data = await call('doublet_crm.api.contact_center.get_settings')
    applyPayload(data)
  } catch (err) {
    loadError.value = err?.messages?.[0] || __('Could not load Contact Center settings.')
  } finally {
    loading.value = false
  }
}

function onToggleDay(dayCode) {
  if (!canManage.value) return
  form.working_days_list = toggleWeekday(form.working_days_list, dayCode)
}

function addQueueAgent() {
  if (!selectedAgent.value) return
  const profile = eligibleAgents.value.find(a => a.name === selectedAgent.value)
  form.queue_members.push({
    user: selectedAgent.value,
    full_name: profile?.full_name || selectedAgent.value,
    is_active: true,
  })
  selectedAgent.value = ''
}

async function runSlaAlertScan() {
  checkingAlerts.value = true
  saveError.value = ''
  try {
    const res = await call('doublet_crm.api.contact_center.check_sla_alerts')
    toast.success(__('SLA scan complete: {0} new alert(s) sent.', [res?.count || 0]))
    emit('saved')
  } catch (err) {
    saveError.value = err?.messages?.[0] || __('Could not run SLA alert scan.')
  } finally {
    checkingAlerts.value = false
  }
}

async function save() {
  if (!canManage.value || saving.value) return
  const clientErr = validateContactCenterSettingsDraft(form)
  if (clientErr) {
    saveError.value = __(clientErr)
    return
  }
  saving.value = true
  saveError.value = ''
  try {
    const updated = await call('doublet_crm.api.contact_center.save_settings', {
      settings: {
        sla_enabled: form.sla_enabled ? 1 : 0,
        enable_sla_notifications: form.enable_sla_notifications ? 1 : 0,
        frt_warning_minutes: Number(form.frt_warning_minutes),
        frt_breach_minutes: Number(form.frt_breach_minutes),
        business_hours_timezone: form.business_hours_timezone.trim(),
        working_days_list: form.working_days_list,
        work_start_time: form.work_start_time,
        work_end_time: form.work_end_time,
        enable_auto_reply: form.enable_auto_reply ? 1 : 0,
        auto_reply_message: form.auto_reply_message.trim(),
        enable_auto_assignment: form.enable_auto_assignment ? 1 : 0,
        queue_members: form.queue_members.map(m => ({
          user: m.user,
          is_active: m.is_active ? 1 : 0,
        })),
      },
    })
    applyPayload(updated)
    toast.success(__('Contact Center settings saved.'))
    emit('saved')
    open.value = false
  } catch (err) {
    saveError.value = err?.messages?.[0] || __('Could not save Contact Center settings.')
  } finally {
    saving.value = false
  }
}

watch(open, (isOpen) => {
  if (isOpen) loadSettings()
})
</script>
