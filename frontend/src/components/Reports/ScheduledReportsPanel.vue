<template>
  <section id="scheduled-reports" class="rounded-xl border border-outline-gray-2 bg-surface-white p-4 sm:p-5">
    <div class="flex flex-wrap items-start justify-between gap-3">
      <div class="min-w-0">
        <h2 class="text-base font-semibold text-ink-gray-9">{{ __('Scheduled Reports') }}</h2>
        <p class="mt-1 text-sm text-ink-gray-5">
          {{ __('Configure automatic daily, weekly, or monthly CRM email digests with Excel, PDF, or CSV attachments.') }}
        </p>
      </div>
      <div v-if="canManage" class="flex flex-wrap items-center gap-2">
        <Button variant="subtle" :label="__('Refresh')" :loading="loading" @click="loadSchedules" />
        <Button variant="solid" :label="__('New Schedule')" @click="openCreate" />
      </div>
    </div>

    <div
      v-if="permissionDenied"
      class="mt-4 rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-4 text-sm text-ink-gray-6"
      role="status"
    >
      {{ __('Only Administrators and Sales Managers can configure or send scheduled email reports.') }}
    </div>

    <div
      v-else-if="errorMessage"
      class="mt-4 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700"
      role="alert"
    >
      <div class="flex flex-wrap items-center justify-between gap-2">
        <span>{{ errorMessage }}</span>
        <Button size="sm" :label="__('Try again')" @click="loadSchedules" />
      </div>
    </div>

    <div v-else-if="loading && !items.length" class="mt-4 space-y-2">
      <div v-for="idx in 3" :key="idx" class="h-14 animate-pulse rounded-lg bg-surface-gray-2" />
    </div>

    <template v-else-if="canManage">
      <p
        v-if="feedbackSuccess"
        class="mt-4 rounded-lg border border-green-200 bg-green-50 px-3 py-2 text-sm text-green-800"
        role="status"
      >
        {{ feedbackSuccess }}
      </p>
      <p
        v-if="feedbackError"
        class="mt-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700"
        role="alert"
      >
        {{ feedbackError }}
      </p>

      <div
        v-if="!items.length"
        class="mt-4 rounded-lg border border-dashed border-outline-gray-3 bg-surface-gray-1 p-6 text-center text-sm text-ink-gray-5"
      >
        {{ __('No scheduled reports configured yet. Click New Schedule to create one.') }}
      </div>

      <div v-else class="mt-4 space-y-3">
        <!-- Mobile / narrow cards (< lg) -->
        <div class="grid gap-3 lg:hidden">
          <article
            v-for="item in items"
            :key="item.name"
            class="min-w-0 space-y-2.5 rounded-lg border border-outline-gray-2 bg-surface-white p-3.5"
          >
            <div class="flex items-start justify-between gap-2">
              <div class="min-w-0">
                <h3 class="truncate font-semibold text-ink-gray-9">{{ item.report_title }}</h3>
                <p class="text-xs text-ink-gray-5">{{ __(item.report_type) }} &middot; {{ item.attachment_format }}</p>
              </div>
              <span
                class="shrink-0 rounded-full border px-2 py-0.5 text-xs font-medium"
                :class="statusBadgeClass(item.last_run_status)"
              >
                {{ __(item.last_run_status) }}
              </span>
            </div>
            <p class="text-xs text-ink-gray-6">
              {{ cadenceSummary(item) }} &middot; {{ item.enabled ? __('Enabled') : __('Disabled') }}
            </p>
            <p class="break-words text-xs text-ink-gray-6">
              {{ __('Recipients') }}: {{ item.recipients }}
            </p>
            <p class="text-xs tabular-nums text-ink-gray-5">
              {{ __('Last sent') }}: {{ formatLastSentAt(item.last_sent_at) }}
            </p>
            <p v-if="item.last_error" class="break-words text-xs text-red-700">
              {{ item.last_error }}
            </p>
            <div class="grid grid-cols-2 gap-1.5 pt-1">
              <Button
                size="sm"
                variant="solid"
                class="dt-sr-btn dt-sr-btn-primary inline-flex h-7 w-full items-center justify-center whitespace-nowrap rounded-md px-2 text-[11px] font-medium transition-colors"
                :label="__('Send Test Now')"
                :title="__('Send Test Now')"
                :aria-label="__('Send Test Now')"
                :loading="busyName === `test:${item.name}`"
                @click="sendTestNow(item)"
              >
                {{ __('Send') }}
              </Button>
              <Button
                size="sm"
                variant="outline"
                class="dt-sr-btn dt-sr-btn-edit inline-flex h-7 w-full items-center justify-center whitespace-nowrap rounded-md px-2 text-[11px] font-medium transition-colors"
                :label="__('Edit')"
                @click="openEdit(item)"
              />
              <Button
                size="sm"
                variant="outline"
                class="dt-sr-btn inline-flex h-7 w-full items-center justify-center whitespace-nowrap rounded-md px-2 text-[11px] font-medium transition-colors"
                :class="item.enabled ? 'dt-sr-btn-disable' : 'dt-sr-btn-enable'"
                :label="item.enabled ? __('Disable') : __('Enable')"
                :loading="busyName === `toggle:${item.name}`"
                @click="toggleSchedule(item)"
              />
              <Button
                size="sm"
                variant="subtle"
                theme="red"
                class="dt-sr-btn dt-sr-btn-delete inline-flex h-7 w-full items-center justify-center whitespace-nowrap rounded-md px-2 text-[11px] font-medium transition-colors"
                :label="__('Delete')"
                @click="confirmDelete(item)"
              />
            </div>
          </article>
        </div>

        <!-- Desktop table (lg+) -->
        <div class="hidden overflow-x-auto rounded-lg border border-outline-gray-2 lg:block lg:overflow-x-visible">
          <table class="w-full lg:table-fixed text-left text-xs text-ink-gray-7">
            <thead class="bg-surface-gray-1 text-[11px] font-semibold text-ink-gray-5">
              <tr>
                <th class="w-[15%] py-2.5 pl-3 pr-2">{{ __('Title') }}</th>
                <th class="w-[12%] py-2.5 pr-2">{{ __('Report') }}</th>
                <th class="w-[15%] py-2.5 pr-2">{{ __('Schedule') }}</th>
                <th class="w-[6%] py-2.5 pr-2">{{ __('Format') }}</th>
                <th class="w-[16%] py-2.5 pr-2">{{ __('Recipients') }}</th>
                <th class="w-[14%] py-2.5 pr-3">{{ __('Last run / Last sent') }}</th>
                <th class="w-[22%] py-2.5 pl-2 pr-3 text-center">{{ __('Actions') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in items" :key="item.name" class="border-t border-outline-gray-1 align-middle">
                <td class="min-w-0 py-2.5 pl-3 pr-2 align-middle">
                  <div class="line-clamp-2 break-words font-medium text-ink-gray-9" :title="item.report_title">{{ item.report_title }}</div>
                  <span
                    class="mt-1 inline-block rounded px-1.5 py-0.5 text-[10px] font-medium"
                    :class="item.enabled ? 'bg-green-50 text-green-700' : 'bg-surface-gray-2 text-ink-gray-6'"
                  >
                    {{ item.enabled ? __('Enabled') : __('Disabled') }}
                  </span>
                </td>
                <td class="min-w-0 break-words py-2.5 pr-2 align-middle leading-snug">{{ __(item.report_type) }}</td>
                <td class="min-w-0 break-words py-2.5 pr-2 align-middle leading-snug">{{ cadenceSummary(item) }}</td>
                <td class="whitespace-nowrap py-2.5 pr-2 align-middle font-medium">{{ item.attachment_format }}</td>
                <td class="min-w-0 py-2.5 pr-2 align-middle">
                  <div class="truncate text-xs" :title="item.recipients">{{ item.recipients }}</div>
                </td>
                <td class="min-w-0 overflow-hidden py-2.5 pr-3 align-middle">
                  <span
                    class="inline-block rounded-full border px-2 py-0.5 text-[11px] font-medium"
                    :class="statusBadgeClass(item.last_run_status)"
                  >
                    {{ __(item.last_run_status) }}
                  </span>
                  <div class="mt-1 truncate whitespace-nowrap text-[11px] tabular-nums text-ink-gray-5" :title="formatLastSentAt(item.last_sent_at)">
                    {{ formatLastSentAt(item.last_sent_at) }}
                  </div>
                  <div v-if="item.last_error" class="mt-1 whitespace-normal break-words text-[11px] text-red-700">
                    {{ item.last_error }}
                  </div>
                </td>
                <td class="py-2.5 pl-2 pr-3 text-center align-middle">
                  <div class="mx-auto grid w-full max-w-[224px] grid-cols-2 gap-1.5">
                    <Button
                      size="sm"
                      variant="solid"
                      class="dt-sr-btn dt-sr-btn-primary inline-flex h-7 w-full items-center justify-center whitespace-nowrap rounded-md px-2 text-[11px] font-medium transition-colors"
                      :label="__('Send Test Now')"
                      :title="__('Send Test Now')"
                      :aria-label="__('Send Test Now')"
                      :loading="busyName === `test:${item.name}`"
                      @click="sendTestNow(item)"
                    >
                      {{ __('Send') }}
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      class="dt-sr-btn dt-sr-btn-edit inline-flex h-7 w-full items-center justify-center whitespace-nowrap rounded-md px-2 text-[11px] font-medium transition-colors"
                      :label="__('Edit')"
                      @click="openEdit(item)"
                    />
                    <Button
                      size="sm"
                      variant="outline"
                      class="dt-sr-btn inline-flex h-7 w-full items-center justify-center whitespace-nowrap rounded-md px-2 text-[11px] font-medium transition-colors"
                      :class="item.enabled ? 'dt-sr-btn-disable' : 'dt-sr-btn-enable'"
                      :label="item.enabled ? __('Disable') : __('Enable')"
                      :loading="busyName === `toggle:${item.name}`"
                      @click="toggleSchedule(item)"
                    />
                    <Button
                      size="sm"
                      variant="subtle"
                      theme="red"
                      class="dt-sr-btn dt-sr-btn-delete inline-flex h-7 w-full items-center justify-center whitespace-nowrap rounded-md px-2 text-[11px] font-medium transition-colors"
                      :label="__('Delete')"
                      @click="confirmDelete(item)"
                    />
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </template>

    <!-- Create / Edit Modal (solid white bg-white + inline #ffffff + z-50 per PR #79) -->
    <div
      v-if="showModal"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
      role="dialog"
      aria-modal="true"
      :aria-labelledby="'scheduled-report-modal-title'"
      @click.self="closeModal"
    >
      <div
        class="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-xl border border-outline-gray-2 bg-white p-5 shadow-xl"
        style="background-color: #ffffff;"
      >
        <div class="flex items-center justify-between gap-3 border-b border-outline-gray-1 pb-3">
          <h3 id="scheduled-report-modal-title" class="text-base font-semibold text-ink-gray-9">
            {{ form.name ? __('Edit Scheduled Report') : __('New Scheduled Report') }}
          </h3>
          <button
            type="button"
            class="rounded p-1 text-ink-gray-5 hover:bg-surface-gray-1 hover:text-ink-gray-9"
            :aria-label="__('Close')"
            @click="closeModal"
          >
            ✕
          </button>
        </div>

        <form class="mt-4 space-y-3.5" @submit.prevent="saveSchedule">
          <div>
            <label class="block text-sm font-medium text-ink-gray-7" for="sr-title">
              {{ __('Report Title') }} <span class="text-red-600">*</span>
            </label>
            <input
              id="sr-title"
              v-model="form.report_title"
              type="text"
              maxlength="140"
              class="mt-1 h-9 w-full rounded border border-outline-gray-2 bg-white px-3 text-sm text-ink-gray-9"
              style="background-color: #ffffff;"
              :placeholder="__('e.g. Weekly Sales Digest')"
            />
          </div>

          <div class="grid gap-3 sm:grid-cols-2">
            <div>
              <label class="block text-sm font-medium text-ink-gray-7" for="sr-type">
                {{ __('Report Type') }} <span class="text-red-600">*</span>
              </label>
              <select
                id="sr-type"
                v-model="form.report_type"
                class="dt-filter-select mt-1 h-9 w-full rounded border border-outline-gray-2 bg-white text-sm text-ink-gray-9"
                style="background-color: #ffffff;"
              >
                <option v-for="rt in reportTypeOptions" :key="rt" :value="rt">{{ __(rt) }}</option>
              </select>
            </div>
            <div>
              <label class="block text-sm font-medium text-ink-gray-7" for="sr-format">
                {{ __('Attachment Format') }} <span class="text-red-600">*</span>
              </label>
              <select
                id="sr-format"
                v-model="form.attachment_format"
                class="dt-filter-select mt-1 h-9 w-full rounded border border-outline-gray-2 bg-white text-sm text-ink-gray-9"
                style="background-color: #ffffff;"
              >
                <option v-for="fmt in formatOptions" :key="fmt" :value="fmt">
                  {{ fmt === 'Excel' ? __('Excel (.xlsx)') : fmt }}
                </option>
              </select>
            </div>
          </div>

          <div class="grid gap-3 sm:grid-cols-2">
            <div>
              <label class="block text-sm font-medium text-ink-gray-7" for="sr-frequency">
                {{ __('Frequency') }} <span class="text-red-600">*</span>
              </label>
              <select
                id="sr-frequency"
                v-model="form.frequency"
                class="dt-filter-select mt-1 w-full text-ink-gray-9"
              >
                <option v-for="fq in frequencyOptions" :key="fq" :value="fq">{{ __(fq) }}</option>
              </select>
            </div>
            <div class="relative">
              <label class="block text-sm font-medium text-ink-gray-7" for="sr-hour">
                {{ __('Send Hour (0-23)') }} <span class="text-red-600">*</span>
              </label>
              <button
                id="sr-hour"
                type="button"
                class="mt-1 flex h-9 w-full items-center justify-between rounded-lg border border-outline-gray-2 bg-surface-white px-3 text-sm tabular-nums text-ink-gray-9 hover:border-[var(--dt-royal)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--dt-royal)]"
                :aria-expanded="hourMenuOpen"
                @click="hourMenuOpen = !hourMenuOpen"
              >
                <span>{{ String(form.send_hour).padStart(2, '0') }}:00</span>
                <span class="lucide-chevron-down h-4 w-4 text-ink-gray-5" aria-hidden="true" />
              </button>
              <div
                v-if="hourMenuOpen"
                class="fixed inset-0 z-40"
                @click="hourMenuOpen = false"
              />
              <div
                v-if="hourMenuOpen"
                class="absolute left-0 right-0 top-full z-50 mt-1 overflow-hidden rounded-lg border border-outline-gray-2 bg-surface-white shadow-lg"
                role="listbox"
                :aria-label="__('Send Hour (0-23)')"
              >
                <div class="flex flex-wrap gap-1 border-b border-outline-gray-2 bg-surface-gray-1 p-1.5">
                  <button
                    v-for="qh in quickHours"
                    :key="qh"
                    type="button"
                    class="rounded px-2 py-0.5 text-[11px] font-medium tabular-nums transition-colors"
                    :class="form.send_hour === qh ? 'bg-[var(--dt-royal)] text-white' : 'bg-surface-white text-ink-gray-7 border border-outline-gray-2 hover:bg-surface-gray-2'"
                    @click="selectSendHour(qh)"
                  >
                    {{ String(qh).padStart(2, '0') }}:00
                  </button>
                </div>
                <div class="max-h-56 overflow-y-auto p-1">
                  <button
                    v-for="hr in hours"
                    :key="hr"
                    type="button"
                    role="option"
                    :aria-selected="form.send_hour === hr"
                    class="flex w-full items-center justify-between rounded px-2.5 py-1.5 text-left text-sm tabular-nums transition-colors"
                    :class="form.send_hour === hr ? 'bg-[#E6ECFF] font-semibold text-[#0B1A5C]' : 'text-ink-gray-8 hover:bg-surface-gray-1'"
                    @click="selectSendHour(hr)"
                  >
                    <span>{{ String(hr).padStart(2, '0') }}:00</span>
                    <span v-if="form.send_hour === hr" class="text-xs text-[var(--dt-royal)]">✓</span>
                  </button>
                </div>
              </div>
            </div>
          </div>

          <div v-if="form.frequency === 'Weekly'">
            <label class="block text-sm font-medium text-ink-gray-7" for="sr-dow">
              {{ __('Day of Week') }}
            </label>
            <select
              id="sr-dow"
              v-model="form.day_of_week"
              class="dt-filter-select mt-1 w-full text-ink-gray-9"
            >
              <option v-for="wd in weekdayOptions" :key="wd" :value="wd">{{ __(wd) }}</option>
            </select>
          </div>

          <div v-if="form.frequency === 'Monthly'">
            <label class="block text-sm font-medium text-ink-gray-7" for="sr-dom">
              {{ __('Day of Month (1-28)') }}
            </label>
            <input
              id="sr-dom"
              v-model.number="form.day_of_month"
              type="number"
              min="1"
              max="28"
              class="mt-1 h-9 w-full rounded border border-outline-gray-2 bg-white px-3 text-sm tabular-nums text-ink-gray-9"
              style="background-color: #ffffff;"
            />
          </div>

          <div>
            <label class="block text-sm font-medium text-ink-gray-7" for="sr-recipients">
              {{ __('Recipients') }} <span class="text-red-600">*</span>
            </label>
            <textarea
              id="sr-recipients"
              v-model="form.recipients"
              rows="2"
              class="mt-1 w-full rounded border border-outline-gray-2 bg-white px-3 py-2 text-sm text-ink-gray-9"
              style="background-color: #ffffff;"
              placeholder="manager@example.com, director@example.com"
            />
            <p class="mt-1 text-xs text-ink-gray-5">
              {{ __('Separate multiple email addresses with commas or new lines.') }}
            </p>
          </div>

          <label class="inline-flex items-center gap-2 text-sm text-ink-gray-7">
            <input v-model="form.enabled" type="checkbox" class="size-4 rounded border-outline-gray-3" />
            <span>{{ __('Enable this schedule') }}</span>
          </label>

          <p v-if="modalError" class="rounded border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700" role="alert">
            {{ modalError }}
          </p>

          <div class="flex items-center justify-between gap-2 border-t border-outline-gray-1 pt-3">
            <Button type="button" :label="__('Cancel')" @click="closeModal" />
            <Button type="submit" variant="solid" :label="__('Save Schedule')" :loading="saving" />
          </div>
        </form>
      </div>
    </div>

    <!-- Delete Confirmation Modal (solid white bg-white + inline #ffffff + z-50 per PR #79 & DLG-01) -->
    <div
      v-if="deleteTarget"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="sr-delete-title"
      @click.self="deleteTarget = null"
    >
      <div
        class="w-full max-w-sm rounded-xl border border-outline-gray-2 bg-white p-5 shadow-xl"
        style="background-color: #ffffff;"
      >
        <h3 id="sr-delete-title" class="text-base font-semibold text-ink-gray-9">{{ __('Delete Scheduled Report') }}</h3>
        <p class="mt-2 text-sm text-ink-gray-6">
          {{ __('Are you sure you want to delete this scheduled report?') }}
          <strong class="font-semibold text-ink-gray-9">{{ deleteTarget.report_title }}</strong>
        </p>
        <div class="mt-4 flex items-center justify-between gap-2">
          <Button :label="__('Cancel')" @click="deleteTarget = null" />
          <Button theme="red" variant="solid" :label="__('Delete')" :loading="deleting" @click="executeDelete" />
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { Button, call, toast } from 'frappe-ui'

import { formatLastSentAt, parseRecipientEmails } from '@/utils/periodComparison'
import { isPermissionError } from '@/utils/reportFilters'
import { message } from '@/utils/quotation'

const hours = Array.from({ length: 24 }, (_, idx) => idx)
const quickHours = [8, 9, 12, 17]
const hourMenuOpen = ref(false)
function selectSendHour(hr) {
  form.send_hour = hr
  hourMenuOpen.value = false
}
const defaultReportTypes = [
  'Sales Performance',
  'Pipeline Analytics',
  'Period Comparison (MoM/QoQ)',
  'Contact Center FRT & CSAT',
]
const defaultFrequencies = ['Daily', 'Weekly', 'Monthly']
const defaultWeekdays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
const defaultFormats = ['Excel', 'PDF', 'CSV']

const items = ref([])
const loading = ref(false)
const canManage = ref(false)
const permissionDenied = ref(false)
const errorMessage = ref('')
const feedbackSuccess = ref('')
const feedbackError = ref('')
const busyName = ref('')

const reportTypeOptions = ref(defaultReportTypes)
const frequencyOptions = ref(defaultFrequencies)
const weekdayOptions = ref(defaultWeekdays)
const formatOptions = ref(defaultFormats)

const showModal = ref(false)
const saving = ref(false)
const modalError = ref('')
const deleteTarget = ref(null)
const deleting = ref(false)

const form = reactive({
  name: '',
  report_title: '',
  report_type: 'Sales Performance',
  frequency: 'Weekly',
  send_hour: 8,
  day_of_week: 'Monday',
  day_of_month: 1,
  attachment_format: 'Excel',
  recipients: '',
  enabled: true,
})

function statusBadgeClass(status) {
  if (status === 'Sent') return 'border-green-200 bg-green-50 text-green-700'
  if (status === 'Failed') return 'border-red-200 bg-red-50 text-red-700'
  if (status === 'Skipped') return 'border-amber-200 bg-amber-50 text-amber-700'
  return 'border-outline-gray-2 bg-surface-gray-1 text-ink-gray-6'
}

function cadenceSummary(item) {
  const hourStr = `${String(Number(item.send_hour) || 0).padStart(2, '0')}:00`
  if (item.frequency === 'Daily') return `${__('Daily')} · ${hourStr}`
  if (item.frequency === 'Weekly') return `${__('Weekly')} (${__(item.day_of_week || 'Monday')}) · ${hourStr}`
  return `${__('Monthly')} (${__('Day')} ${item.day_of_month || 1}) · ${hourStr}`
}

async function loadSchedules() {
  loading.value = true
  errorMessage.value = ''
  permissionDenied.value = false
  try {
    const res = await call('doublet_crm.api.scheduled_reports.list_scheduled_reports')
    canManage.value = Boolean(res?.can_manage)
    items.value = res?.items || []
    if (res?.options?.report_types?.length) reportTypeOptions.value = res.options.report_types
    if (res?.options?.frequencies?.length) frequencyOptions.value = res.options.frequencies
    if (res?.options?.weekdays?.length) weekdayOptions.value = res.options.weekdays
    if (res?.options?.formats?.length) formatOptions.value = res.options.formats
  } catch (error) {
    items.value = []
    if (isPermissionError(error)) {
      canManage.value = false
      permissionDenied.value = true
    } else {
      errorMessage.value = message(error)
    }
  } finally {
    loading.value = false
  }
}

function openCreate() {
  modalError.value = ''
  Object.assign(form, {
    name: '',
    report_title: '',
    report_type: 'Sales Performance',
    frequency: 'Weekly',
    send_hour: 8,
    day_of_week: 'Monday',
    day_of_month: 1,
    attachment_format: 'Excel',
    recipients: '',
    enabled: true,
  })
  showModal.value = true
}

function openEdit(item) {
  modalError.value = ''
  Object.assign(form, {
    name: item.name,
    report_title: item.report_title,
    report_type: item.report_type,
    frequency: item.frequency,
    send_hour: Number(item.send_hour) || 0,
    day_of_week: item.day_of_week || 'Monday',
    day_of_month: Number(item.day_of_month) || 1,
    attachment_format: item.attachment_format || 'Excel',
    recipients: item.recipients || '',
    enabled: Boolean(item.enabled),
  })
  showModal.value = true
}

function closeModal() {
  showModal.value = false
  modalError.value = ''
}

async function saveSchedule() {
  modalError.value = ''
  if (!String(form.report_title || '').trim()) {
    modalError.value = __('Report title is required.')
    return
  }
  const { valid, invalid } = parseRecipientEmails(form.recipients)
  if (!valid.length || invalid.length) {
    modalError.value = invalid.length
      ? __('Invalid email address: {0}').replace('{0}', invalid[0])
      : __('At least one valid recipient email is required.')
    return
  }
  if (form.frequency === 'Monthly' && (Number(form.day_of_month) < 1 || Number(form.day_of_month) > 28)) {
    modalError.value = __('Day of Month must be between 1 and 28.')
    return
  }

  saving.value = true
  feedbackSuccess.value = ''
  feedbackError.value = ''
  try {
    await call('doublet_crm.api.scheduled_reports.save_scheduled_report', {
      data: JSON.stringify({
        name: form.name || undefined,
        report_title: form.report_title.trim(),
        report_type: form.report_type,
        frequency: form.frequency,
        send_hour: Number(form.send_hour),
        day_of_week: form.day_of_week,
        day_of_month: Number(form.day_of_month) || 1,
        attachment_format: form.attachment_format,
        recipients: valid.join(', '),
        enabled: form.enabled ? 1 : 0,
      }),
    })
    closeModal()
    feedbackSuccess.value = __('Scheduled report saved.')
    toast.success(feedbackSuccess.value)
    await loadSchedules()
  } catch (error) {
    modalError.value = message(error)
  } finally {
    saving.value = false
  }
}

async function toggleSchedule(item) {
  busyName.value = `toggle:${item.name}`
  feedbackSuccess.value = ''
  feedbackError.value = ''
  try {
    const updated = await call('doublet_crm.api.scheduled_reports.toggle_scheduled_report', {
      name: item.name,
      enabled: item.enabled ? 0 : 1,
    })
    items.value = items.value.map((row) => (row.name === item.name ? updated : row))
  } catch (error) {
    feedbackError.value = message(error)
  } finally {
    busyName.value = ''
  }
}

function confirmDelete(item) {
  deleteTarget.value = item
}

async function executeDelete() {
  if (!deleteTarget.value) return
  deleting.value = true
  feedbackSuccess.value = ''
  feedbackError.value = ''
  try {
    const targetName = deleteTarget.value.name
    await call('doublet_crm.api.scheduled_reports.delete_scheduled_report', { name: targetName })
    items.value = items.value.filter((row) => row.name !== targetName)
    deleteTarget.value = null
    feedbackSuccess.value = __('Scheduled report deleted.')
  } catch (error) {
    feedbackError.value = message(error)
  } finally {
    deleting.value = false
  }
}

async function sendTestNow(item) {
  busyName.value = `test:${item.name}`
  feedbackSuccess.value = ''
  feedbackError.value = ''
  try {
    const res = await call('doublet_crm.api.scheduled_reports.send_test_now', { name: item.name })
    if (res?.schedule) {
      items.value = items.value.map((row) => (row.name === item.name ? res.schedule : row))
    }
    if (res?.ok) {
      feedbackSuccess.value = __('Test report email sent.')
      toast.success(feedbackSuccess.value)
    } else {
      feedbackError.value = res?.error || __('Failed to send test report email.')
      toast.error(feedbackError.value)
    }
  } catch (error) {
    feedbackError.value = message(error)
    toast.error(feedbackError.value)
  } finally {
    busyName.value = ''
  }
}

onMounted(loadSchedules)
</script>
