<template>
  <div class="space-y-5">
    <section class="rounded-xl border border-outline-gray-2 bg-surface-white p-4">
      <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4 lg:items-end">
        <label class="block min-w-0"><span class="mb-1.5 block text-sm font-medium">{{ __('As-of Date') }}</span><DoubleTDatePicker v-model="filters.asOfDate" :max="today" /></label>
        <div class="block min-w-0"><span class="mb-1.5 block text-sm font-medium">{{ __('Deal Owner') }}</span><UserPicker v-model="filters.salesperson" :options="salespeople" allow-all :all-label="__('All owners')" /></div>
        <label class="block min-w-0"><span class="mb-1.5 block text-sm font-medium">{{ __('Alert Type') }}</span><select v-model="filters.alertType" class="dt-filter-select h-9 w-full rounded border border-outline-gray-2 text-sm"><option value="">{{ __('All alerts') }}</option><option value="stale_deal">{{ __('Stale Deal') }}</option><option value="prolonged_stage">{{ __('Prolonged Stage') }}</option><option value="past_expected_close">{{ __('Past Expected Close') }}</option><option value="quotation_expiry">{{ __('Quotation Expiry') }}</option><option value="overdue_task">{{ __('Overdue Task') }}</option></select></label>
        <label class="block min-w-0"><span class="mb-1.5 block text-sm font-medium">{{ __('Severity') }}</span><select v-model="filters.severity" class="dt-filter-select h-9 w-full rounded border border-outline-gray-2 text-sm"><option value="">{{ __('Critical and Warning') }}</option><option value="critical">{{ __('Critical') }}</option><option value="warning">{{ __('Warning') }}</option></select></label>
      </div>
      <div class="mt-3 flex gap-2"><Button class="w-24 shrink-0" variant="solid" :label="__('Apply')" :aria-busy="loading" :aria-disabled="loading" @click="load" /><Button class="w-16 shrink-0" :label="__('Reset')" :aria-disabled="loading" @click="reset" /></div>
      <ReportActions class="mt-3" report-key="smart-insights" :filters="appliedFilters || {}" :enabled="Boolean(appliedFilters)" @restore="restoreFilters" />
    </section>

    <div v-if="error" class="rounded-xl border border-red-200 bg-red-50 p-5 text-sm text-red-700" role="alert">
      {{ error }} <Button class="ml-2" :label="__('Try again')" @click="load" />
    </div>
    <div v-else-if="loading && !data" class="grid gap-3 sm:grid-cols-4"><div v-for="index in 4" :key="index" class="h-24 animate-pulse rounded-xl bg-surface-gray-2" /></div>

    <template v-else-if="data">
      <p class="rounded-lg bg-surface-gray-1 px-4 py-3 text-sm text-ink-gray-6">{{ data.semantics }} {{ __('Thresholds: {0} unchanged days; {1} days in current stage; {2} days until quotation expiry.', [data.thresholds.deal_unchanged_days, data.thresholds.stage_aging_days, data.thresholds.quotation_expiry_days]) }}</p>
      <div v-if="data.capabilities?.stage_aging?.available === false" class="rounded-lg border border-outline-gray-2 bg-surface-gray-1 px-4 py-3 text-sm text-ink-gray-6" role="status">{{ data.capabilities.stage_aging.reason || __('Prolonged-stage alerts are unavailable because readable Version history is unavailable.') }}</div>
      <div v-else-if="data.capabilities?.stage_aging?.unknown_count" class="rounded-lg border border-outline-gray-2 bg-surface-gray-1 px-4 py-3 text-sm text-ink-gray-6" role="status">{{ __('Some Deals have incomplete stage history and remain Unknown; they do not generate prolonged-stage alerts.') }}</div>
      <div v-if="data.capabilities?.follow_up_task?.available === false" class="rounded-lg border border-outline-gray-2 bg-surface-gray-1 px-4 py-3 text-sm text-ink-gray-6" role="status">{{ data.capabilities.follow_up_task.reason }}</div>
      <section class="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <Metric label="Alerts" :value="data.summary.total" /><Metric label="Critical" :value="data.summary.critical" /><Metric label="Warnings" :value="data.summary.warning" /><Metric label="Deals with low health score" :value="data.summary.needs_attention" />
      </section>

      <section class="overflow-hidden rounded-xl border border-outline-gray-2 bg-surface-white">
        <div class="p-4"><h2 class="font-semibold">{{ __('Current alerts') }}</h2><p class="mt-1 text-sm text-ink-gray-5">{{ __('Only readable source records are included. Reading this report never creates Tasks.') }}</p></div>
        <p v-if="actionError" class="border-t border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700" role="alert">{{ actionError }}</p>
        <div v-if="actionStatus" class="flex flex-wrap items-center gap-2 border-t border-green-200 bg-green-50 px-4 py-3 text-sm text-green-800" role="status">
          <span>{{ actionStatus }}</span>
          <RouterLink v-if="lastFollowUpTask?.id" :to="lastFollowUpTask.route" class="font-medium text-[#1D4ED8] hover:underline">{{ __('Open Task') }} ({{ lastFollowUpTask.id }})</RouterLink>
        </div>
        <div v-if="!data.alerts.length" class="border-t p-8 text-center text-sm text-ink-gray-5">{{ __('No current alerts match these filters.') }}</div>
        <div v-else class="overflow-x-auto"><table class="min-w-full text-left text-sm"><thead class="border-y bg-surface-gray-1"><tr><th class="px-4 py-3">{{ __('Severity') }}</th><th>{{ __('Source') }}</th><th>{{ __('Reason') }}</th><th>{{ __('Next Step') }}</th><th>{{ __('Owner') }}</th><th>{{ __('Action') }}</th></tr></thead><tbody><tr v-for="alert in data.alerts" :key="`${alert.type}-${alert.source_id}`" class="border-t"><td class="px-4 py-3"><span :class="severityClass(alert.severity)">{{ __(alert.severity) }}</span></td><td><RouterLink :to="alert.route" class="font-medium text-[#1D4ED8] hover:underline">{{ alert.source_label }}</RouterLink></td><td class="max-w-md px-3 py-3">{{ alert.reason }}</td><td class="max-w-xs px-3 py-3 text-ink-gray-7">{{ alert.next_step || '—' }}</td><td>{{ alert.owner ? formatUserName(alert.owner) : __('Unassigned') }}</td><td class="whitespace-nowrap px-3 py-2"><div class="flex items-center gap-2"><Button :label="alert.follow_up?.created || alert.follow_up?.existing_task ? __('Follow-up created') : __('Create follow-up')" :disabled="!alert.follow_up?.available || Boolean(alert.follow_up?.created || alert.follow_up?.existing_task)" :title="alert.follow_up?.reason || ''" :loading="creating === `${alert.type}:${alert.source_id}`" @click="createFollowUp(alert)" /><RouterLink v-if="alert.follow_up?.existing_task" :to="alert.follow_up.existing_task_route || { name: 'Tasks', query: { task: alert.follow_up.existing_task } }" class="text-xs font-medium text-[#1D4ED8] hover:underline">{{ __('Open Task') }}</RouterLink></div></td></tr></tbody></table></div>
        <div v-if="data.alerts.length < data.alert_total" class="border-t p-3 text-center"><Button :label="__('Load more alerts')" :loading="loading" @click="loadMore" /></div>
      </section>

      <section class="overflow-hidden rounded-xl border border-outline-gray-2 bg-surface-white">
        <div class="p-4"><h2 class="font-semibold">{{ __('Deal Health Score') }}</h2><p class="mt-1 text-sm text-ink-gray-5">{{ data.health[0]?.definition || __('No readable open Deals.') }} {{ __('The low-health KPI counts only scores with sufficient evidence; alerts are a separate metric.') }}</p></div>
        <div v-if="!data.health.length" class="border-t p-8 text-center text-sm text-ink-gray-5">{{ __('No readable open Deals.') }}</div>
        <div v-else class="overflow-x-auto"><table class="min-w-full text-left text-sm"><thead class="border-y bg-surface-gray-1"><tr><th class="px-4 py-3">{{ __('Deal') }}</th><th>{{ __('Score') }}</th><th>{{ __('Category') }}</th><th>{{ __('Coverage') }}</th><th>{{ __('Factors') }}</th></tr></thead><tbody><tr v-for="row in data.health" :key="row.deal" class="border-t align-top"><td class="px-4 py-3"><RouterLink :to="row.route" class="font-medium text-[#1D4ED8] hover:underline">{{ row.deal_title }}</RouterLink></td><td>{{ row.score == null ? __('Unknown') : row.coverage.sufficient ? row.score : __('Provisional {0}', [row.score]) }}</td><td>{{ __(row.category) }}</td><td>{{ row.coverage.known_factors }}/{{ row.coverage.total_factors }}</td><td class="min-w-80 px-3 py-3"><details><summary class="cursor-pointer">{{ __('View explanation') }}</summary><ul class="mt-2 space-y-1 text-xs text-ink-gray-6"><li v-for="factor in row.factors" :key="factor.key"><strong>{{ __(factor.label) }}:</strong> {{ factor.points == null ? __('Unknown') : `${factor.points}/${factor.weight}` }} — {{ factor.reason }}</li></ul></details></td></tr></tbody></table></div>
      </section>
    </template>
  </div>
</template>

<script setup>
import { computed, defineComponent, h, onMounted, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { call, toast } from 'frappe-ui'

import ReportActions from '@/components/Reports/ReportActions.vue'
import { usersStore } from '@/stores/users'
import { formatInputDate } from '@/utils/reportFilters'
import { message } from '@/utils/quotation'

const { getUser } = usersStore()
const formatUserName = (id) => {
  if (!id) return ''
  const u = getUser(id)
  return (u?.full_name && u.full_name !== id) ? u.full_name : (u?.full_name || id)
}

const route = useRoute()
const today = formatInputDate(new Date())
const queryValue = value => typeof value === 'string' ? value : ''
const filters = reactive({
  asOfDate: today,
  salesperson: queryValue(route.query.salesperson),
  alertType: queryValue(route.query.alert_type),
  severity: queryValue(route.query.severity),
})
const data = ref(null), loading = ref(false), error = ref(''), creating = ref(''), actionStatus = ref(''), actionError = ref('')
const lastFollowUpTask = ref(null)
const alertLimit = ref(50)
const appliedFilters = ref(null)
const salespeople = computed(() => data.value?.salespeople || [])
const actionFilters = computed(() => ({ as_of_date: filters.asOfDate, salesperson: filters.salesperson || null, alert_type: filters.alertType || null, severity: filters.severity || null }))
const Metric = defineComponent({ props: { label: String, value: Number }, setup: props => () => h('article', { class: 'rounded-xl border border-outline-gray-2 p-4' }, [h('p', { class: 'text-sm text-ink-gray-5' }, props.label ? __(props.label) : ''), h('p', { class: 'mt-1 text-2xl font-semibold' }, String(props.value ?? 0))]) })
const severityClass = value => ({ critical: 'inline-flex whitespace-nowrap shrink-0 rounded-full bg-red-100 px-2.5 py-0.5 text-xs font-medium text-red-700', warning: 'inline-flex whitespace-nowrap shrink-0 rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-medium text-amber-800' }[value] || 'inline-flex whitespace-nowrap shrink-0 rounded-full bg-surface-gray-2 px-2.5 py-0.5 text-xs font-medium text-ink-gray-7')

async function load() {
  if (loading.value) return
  loading.value = true; error.value = ''; actionError.value = ''
  try { const request = { ...actionFilters.value, limit: alertLimit.value }; data.value = await call('doublet_crm.smart_insights.get_smart_insights', request); appliedFilters.value = actionFilters.value }
  catch (requestError) { data.value = null; error.value = message(requestError) }
  finally { loading.value = false }
}
function reset() { if (loading.value) return; alertLimit.value = 50; actionStatus.value = ''; actionError.value = ''; lastFollowUpTask.value = null; Object.assign(filters, { asOfDate: today, salesperson: '', alertType: '', severity: '' }); load() }
function restoreFilters(saved) { alertLimit.value = 50; actionStatus.value = ''; actionError.value = ''; lastFollowUpTask.value = null; Object.assign(filters, { asOfDate: saved.as_of_date || today, salesperson: saved.salesperson || '', alertType: saved.alert_type || '', severity: saved.severity || '' }); load() }
function loadMore() { alertLimit.value = Math.min(500, alertLimit.value + 50); load() }
async function createFollowUp(alert) {
  if (!alert.follow_up?.available) {
    const deniedReason = alert.follow_up?.reason || __('Task creation permission or a readable supported reference is unavailable.')
    actionError.value = deniedReason
    toast.error(deniedReason)
    return
  }
  creating.value = `${alert.type}:${alert.source_id}`; actionStatus.value = ''; actionError.value = ''; lastFollowUpTask.value = null
  try {
    const result = await call('doublet_crm.smart_insights.create_follow_up_task', { alert_type: alert.type, source_id: alert.source_id })
    const taskId = result.task || null
    const taskRoute = result.task_route || (taskId ? { name: 'Tasks', query: { task: taskId } } : null)
    for (const row of data.value?.alerts || []) {
      if (row.source_doctype === alert.source_doctype && row.source_id === alert.source_id) {
        row.follow_up = {
          ...(row.follow_up || {}),
          available: false,
          created: true,
          existing_task: taskId,
          existing_task_route: taskRoute,
          reason: __('An active follow-up Task already exists.'),
        }
      }
    }
    actionStatus.value = result.duplicate ? __('An active follow-up Task already exists.') : __('Follow-up Task created.')
    lastFollowUpTask.value = taskId ? { id: taskId, route: taskRoute } : null
    toast.success(actionStatus.value)
  } catch (requestError) {
    const errMsg = message(requestError) || __('Unable to create follow-up Task.')
    actionError.value = errMsg
    toast.error(errMsg)
  } finally { creating.value = '' }
}
watch(
  () => [route.query.severity, route.query.alert_type, route.query.salesperson],
  ([severity, alertType, salesperson]) => {
    const nextSeverity = queryValue(severity)
    const nextAlertType = queryValue(alertType)
    const nextSalesperson = queryValue(salesperson)
    if (nextSeverity === filters.severity && nextAlertType === filters.alertType && nextSalesperson === filters.salesperson) return
    if (!nextSeverity && !nextAlertType && !nextSalesperson) return
    filters.severity = nextSeverity
    filters.alertType = nextAlertType
    filters.salesperson = nextSalesperson
    alertLimit.value = 50
    load()
  },
)
onMounted(load)
</script>
