<template>
  <RecordLoadError
    v-if="loadError"
    :error="loadError"
    entity="n8n integration"
    list-route="Integrations"
    @retry="loadPage"
  />
  <div v-else class="mx-auto flex w-full min-w-0 max-w-6xl flex-col gap-5 p-4 sm:p-6">
    <header>
      <RouterLink :to="{ name: 'Integrations' }" class="text-sm text-[#1D4ED8] hover:underline">
        {{ __('Back to Integrations') }}
      </RouterLink>
      <div class="mt-2 flex flex-wrap items-center gap-3">
        <h1 class="text-xl font-semibold text-ink-gray-9">{{ __('n8n Integration') }}</h1>
        <Badge :label="__(n8nProviderStatus(settings).label)" :theme="n8nProviderStatus(settings).theme" />
      </div>
      <p class="mt-1 text-sm text-ink-gray-6">
        {{ __('Dispatch DoubleT Lead events to an n8n webhook without blocking Lead saves.') }}
      </p>
    </header>

    <p v-if="loading" role="status" class="text-sm text-ink-gray-6">
      {{ __('Loading n8n settings…') }}
    </p>

    <template v-else>
      <section class="min-w-0 rounded-lg border border-outline-gray-2 bg-surface-white p-4">
        <h2 class="mb-4 font-medium text-ink-gray-9">{{ __('Webhook configuration') }}</h2>
        <form class="space-y-4" @submit.prevent="save">
          <ErrorMessage v-if="formError" :message="formError" />
          <div
            v-if="saveMessage"
            role="status"
            class="rounded border border-outline-gray-2 bg-surface-gray-1 p-3 text-sm text-ink-gray-9"
          >
            {{ saveMessage }}
          </div>

          <label class="flex items-center gap-2 text-sm text-ink-gray-9">
            <input v-model="form.enabled" type="checkbox" :disabled="busy" />
            {{ __('Enable n8n webhook') }}
          </label>

          <div class="grid gap-4 sm:grid-cols-2">
            <label class="flex flex-col gap-1 text-sm sm:col-span-2">
              <span>
                {{ __('Webhook URL') }}
                <span v-if="form.enabled">*</span>
              </span>
              <TextInput
                v-model="form.webhookUrl"
                type="url"
                placeholder="https://n8n.example.com/webhook/lead"
                :disabled="busy"
              />
            </label>

            <label class="flex flex-col gap-1 text-sm">
              <span>{{ __('Authentication') }}</span>
              <select
                v-model="form.authMode"
                class="h-8 rounded-md border border-outline-gray-2 bg-surface-gray-2 px-2"
                :disabled="busy"
              >
                <option value="Header">{{ __('Shared secret header') }}</option>
                <option value="HMAC-SHA256">{{ __('Signed request (HMAC-SHA256)') }}</option>
              </select>
            </label>

            <label v-if="form.authMode === 'Header'" class="flex flex-col gap-1 text-sm">
              <span>{{ __('Auth Header Name') }}</span>
              <TextInput
                v-model="form.authHeaderName"
                placeholder="X-DoubleT-Secret"
                :disabled="busy"
              />
            </label>

            <label class="flex flex-col gap-1 text-sm">
              <span>
                {{ settings?.auth_secret_configured ? __('Replace Auth Secret (optional)') : __('Auth Secret') }}
              </span>
              <TextInput
                v-model="form.authSecret"
                type="password"
                autocomplete="new-password"
                :disabled="busy"
              />
              <span class="text-xs text-ink-gray-6">
                {{
                  settings?.auth_secret_configured
                    ? __('A secret is already saved. Leave blank to keep the existing secret.')
                    : __('Required to enable delivery. Select signed requests for the Telegram workflow.')
                }}
              </span>
            </label>
          </div>

          <div class="flex flex-wrap gap-6 pt-1">
            <label class="flex items-center gap-2 text-sm text-ink-gray-9">
              <input v-model="form.triggerOnLeadCreate" type="checkbox" :disabled="busy" />
              {{ __('Trigger on Lead Create') }}
            </label>
            <label class="flex items-center gap-2 text-sm text-ink-gray-9">
              <input v-model="form.triggerOnLeadUpdate" type="checkbox" :disabled="busy" />
              {{ __('Trigger on Lead Update') }}
            </label>
          </div>

          <section class="space-y-3 rounded-lg border border-outline-gray-2 p-3" aria-labelledby="automation-policy-title">
            <div>
              <h3 id="automation-policy-title" class="text-sm font-medium text-ink-gray-9">
                {{ __('Automation Policy') }}
              </h3>
              <p class="text-xs text-ink-gray-6">
                {{ __('The CRM owns these rules and sends them with every signed webhook. n8n only executes them.') }}
              </p>
            </div>
            <div class="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <label class="flex flex-col gap-1 text-sm">
                <span>{{ __('Warm threshold') }}</span>
                <TextInput v-model="form.warmThreshold" type="number" min="0" max="99" :disabled="busy" />
              </label>
              <label class="flex flex-col gap-1 text-sm">
                <span>{{ __('Hot threshold') }}</span>
                <TextInput v-model="form.hotThreshold" type="number" min="1" max="100" :disabled="busy" />
              </label>
              <label class="flex flex-col gap-1 text-sm">
                <span>{{ __('Warm SLA (hours)') }}</span>
                <TextInput v-model="form.warmSlaHours" type="number" min="1" :disabled="busy" />
              </label>
              <label class="flex flex-col gap-1 text-sm">
                <span>{{ __('Hot SLA (hours)') }}</span>
                <TextInput v-model="form.hotSlaHours" type="number" min="1" :disabled="busy" />
              </label>
            </div>
            <p class="text-xs text-ink-gray-6">
              {{ __('Required: 0 ≤ Warm < Hot ≤ 100 and SLA hours greater than 0.') }}
            </p>
            <div class="flex flex-col gap-2">
              <label class="flex items-center gap-2 text-sm text-ink-gray-9">
                <input v-model="form.enableAiCopilot" type="checkbox" :disabled="busy" />
                {{ __('Enable AI Sales Copilot (Draft Tasks)') }}
              </label>
              <label class="flex items-center gap-2 text-sm text-ink-gray-9">
                <input v-model="form.enableTelegramAlert" type="checkbox" :disabled="busy" />
                {{ __('Enable Telegram alert for Managers (optional)') }}
              </label>
              <p class="text-xs text-ink-gray-6">
                {{
                  __('Telegram is an optional out-of-band alert for Managers, off by default. It only carries the Lead code, score tier and a CRM link — never customer personal data. Sales users are notified inside the CRM.')
                }}
              </p>
            </div>
          </section>

          <div
            v-if="testResult"
            role="status"
            class="rounded border border-outline-gray-2 bg-surface-gray-1 p-3 text-sm"
          >
            <div class="flex flex-wrap items-center gap-2">
              <Badge
                :label="testResult.ok ? __('Connection OK') : __('Connection Failed')"
                :theme="testResult.ok ? 'green' : 'red'"
              />
              <span v-if="testResult.http_status" class="text-xs text-ink-gray-6">
                HTTP {{ testResult.http_status }}
              </span>
            </div>
            <p v-if="testResult.error_message" class="mt-1 text-xs text-ink-red-3">
              {{ testResult.error_message }}
            </p>
            <p v-else-if="testResult.response_body" class="mt-1 break-all text-xs text-ink-gray-6">
              {{ testResult.response_body }}
            </p>
          </div>

          <div class="flex flex-wrap justify-end gap-2 border-t border-outline-gray-2 pt-3">
            <Button
              type="button"
              variant="subtle"
              :label="__('Test Connection')"
              :loading="testing"
              :disabled="busy"
              @click="runTestConnection"
            />
            <Button
              type="submit"
              variant="solid"
              :label="__('Save')"
              :loading="saving"
              :disabled="busy"
            />
          </div>
        </form>
      </section>

      <section class="min-w-0 space-y-3 rounded-lg border border-outline-gray-2 bg-surface-white p-4">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 class="font-medium text-ink-gray-9">{{ __('Recent deliveries (last 20)') }}</h2>
            <p class="text-xs text-ink-gray-6">
              {{ __('Failed deliveries can be retried without modifying Lead records.') }}
            </p>
          </div>
          <Button
            variant="subtle"
            :label="__('Refresh')"
            :loading="loadingLogs"
            :disabled="busy"
            @click="loadLogs"
          />
        </div>

        <ErrorMessage v-if="logsError" :message="logsError" />
        <p v-else-if="!logs.length" class="text-sm text-ink-gray-6">
          {{ __('No webhook deliveries recorded yet.') }}
        </p>

        <div v-else class="overflow-x-auto">
          <table class="w-full min-w-[720px] text-left text-sm">
            <thead class="border-b border-outline-gray-2 text-xs text-ink-gray-6">
              <tr>
                <th class="p-2">{{ __('Lead') }}</th>
                <th class="p-2">{{ __('Event') }}</th>
                <th class="p-2">{{ __('Status') }}</th>
                <th class="p-2 text-right">{{ __('HTTP') }}</th>
                <th class="p-2 text-right">{{ __('Retries') }}</th>
                <th class="p-2">{{ __('Details') }}</th>
                <th class="p-2">{{ __('Time') }}</th>
                <th class="p-2 text-right">{{ __('Action') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in logs" :key="row.name" class="border-b border-outline-gray-1">
                <td class="p-2">
                  <RouterLink
                    v-if="row.lead_name"
                    :to="{ name: 'LeadDetail', params: { leadId: row.lead_name } }"
                    class="text-[#1D4ED8] hover:underline"
                  >
                    {{ row.lead_name }}
                  </RouterLink>
                  <span v-else>—</span>
                </td>
                <td class="p-2">{{ row.event || '—' }}</td>
                <td class="p-2">
                  <Badge
                    :label="__(row.status)"
                    :theme="row.status === 'Success' ? 'green' : row.status === 'Failed' ? 'red' : 'gray'"
                  />
                </td>
                <td class="p-2 text-right">{{ row.http_status || '—' }}</td>
                <td class="p-2 text-right">{{ row.retry_count ?? 0 }}</td>
                <td class="max-w-xs truncate p-2 text-xs text-ink-gray-7" :title="row.error_message || row.response_body">
                  <span v-if="row.notification_state === 'Claimed' && row.status === 'Failed'">
                    {{ __('Check Telegram delivery before retrying.') }}
                  </span>
                  <span v-else>{{ row.error_message || row.response_body || '—' }}</span>
                </td>
                <td class="p-2 text-xs text-ink-gray-6">{{ row.creation }}</td>
                <td class="p-2 text-right">
                  <Button
                    v-if="row.can_retry"
                    size="sm"
                    variant="subtle"
                    :label="__('Retry')"
                    :loading="retrying === row.name"
                    :disabled="busy"
                    @click="retry(row.name)"
                  />
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </template>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { Badge, Button, ErrorMessage, TextInput, call } from 'frappe-ui'
import RecordLoadError from '@/components/RecordLoadError.vue'
import { n8nProviderStatus } from '@/utils/integrations'
import { globalStore } from '@/stores/global'

const settings = ref(null)
const logs = ref([])
const loading = ref(true)
const loadingLogs = ref(false)
const saving = ref(false)
const testing = ref(false)
const retrying = ref('')
const loadError = ref(null)
const formError = ref('')
const logsError = ref('')
const saveMessage = ref('')
const testResult = ref(null)

const form = reactive({
  enabled: false,
  webhookUrl: '',
  authMode: 'HMAC-SHA256',
  authHeaderName: 'X-DoubleT-Secret',
  authSecret: '',
  triggerOnLeadCreate: true,
  triggerOnLeadUpdate: false,
  warmThreshold: 40,
  hotThreshold: 70,
  warmSlaHours: 24,
  hotSlaHours: 4,
  enableAiCopilot: true,
  enableTelegramAlert: false,
})
let savedSnapshot = ''

function formSnapshot() {
  return JSON.stringify({ ...form, authSecret: '' })
}

const isDirty = () => Boolean(form.authSecret) || formSnapshot() !== savedSnapshot

const busy = computed(
  () => saving.value || testing.value || loadingLogs.value || Boolean(retrying.value)
)

function applySettings(data) {
  settings.value = data || null
  form.enabled = Boolean(data?.enabled)
  form.webhookUrl = data?.webhook_url || ''
  form.authMode = data?.auth_secret_configured ? data.auth_mode || 'Header' : 'HMAC-SHA256'
  form.authHeaderName = data?.auth_header_name || 'X-DoubleT-Secret'
  form.authSecret = ''
  form.triggerOnLeadCreate = data?.trigger_on_lead_create ?? true
  form.triggerOnLeadUpdate = Boolean(data?.trigger_on_lead_update)
  form.warmThreshold = data?.warm_threshold ?? 40
  form.hotThreshold = data?.hot_threshold ?? 70
  form.warmSlaHours = data?.warm_sla_hours ?? 24
  form.hotSlaHours = data?.hot_sla_hours ?? 4
  form.enableAiCopilot = data?.enable_ai_copilot ?? true
  form.enableTelegramAlert = Boolean(data?.enable_telegram_alert)
  savedSnapshot = formSnapshot()
}

async function loadLogs({ silent = false } = {}) {
  if (!silent) loadingLogs.value = true
  logsError.value = ''
  try {
    logs.value = (await call('doublet_crm.api.n8n.get_logs', { limit: 20 })) || []
  } catch (error) {
    logsError.value = error?.message || 'Unable to load n8n logs.'
  } finally {
    loadingLogs.value = false
  }
}

async function loadPage() {
  loading.value = true
  loadError.value = null
  try {
    const [config, recentLogs] = await Promise.all([
      call('doublet_crm.api.n8n.get_settings'),
      call('doublet_crm.api.n8n.get_logs', { limit: 20 }),
    ])
    applySettings(config)
    logs.value = recentLogs || []
  } catch (error) {
    loadError.value = error
  } finally {
    loading.value = false
  }
}

async function save() {
  return persistSettings()
}

async function persistSettings() {
  saving.value = true
  formError.value = ''
  saveMessage.value = ''
  try {
    const updated = await call('doublet_crm.api.n8n.save_settings', {
      enabled: form.enabled ? 1 : 0,
      webhook_url: form.webhookUrl,
      auth_mode: form.authMode,
      auth_header_name: form.authHeaderName,
      auth_secret: form.authSecret,
      trigger_on_lead_create: form.triggerOnLeadCreate ? 1 : 0,
      trigger_on_lead_update: form.triggerOnLeadUpdate ? 1 : 0,
      warm_threshold: form.warmThreshold,
      hot_threshold: form.hotThreshold,
      warm_sla_hours: form.warmSlaHours,
      hot_sla_hours: form.hotSlaHours,
      enable_ai_copilot: form.enableAiCopilot ? 1 : 0,
      enable_telegram_alert: form.enableTelegramAlert ? 1 : 0,
    })
    applySettings(updated)
    saveMessage.value = __('n8n settings saved.')
    return true
  } catch (error) {
    formError.value = error?.message || 'Unable to save n8n settings.'
    return false
  } finally {
    form.authSecret = ''
    saving.value = false
  }
}

async function runTestConnection() {
  formError.value = ''
  testResult.value = null
  if (isDirty() && !(await persistSettings())) return
  testing.value = true
  try {
    testResult.value = await call('doublet_crm.api.n8n.test_connection')
  } catch (error) {
    formError.value = error?.message || 'Test connection failed.'
  } finally {
    testing.value = false
  }
}

async function retry(logName) {
  retrying.value = logName
  logsError.value = ''
  try {
    const updated = await call('doublet_crm.api.n8n.retry_log', { log_name: logName })
    const idx = logs.value.findIndex((row) => row.name === logName)
    if (idx !== -1 && updated) {
      logs.value[idx] = updated
    } else {
      await loadLogs()
    }
    pollDelivery(logName)
  } catch (error) {
    logsError.value = error?.message || 'Retry failed.'
  } finally {
    retrying.value = ''
  }
}

let refreshTimer
let pollTimer
let disposed = false
const DELIVERY_EVENT = 'doublet_n8n_delivery_updated'
const POLL_MS = 9000
const { $socket } = globalStore()

function onDeliveryUpdated() {
  if (!disposed) loadLogs({ silent: true })
}

function pollDelivery(logName, remaining = 12) {
  window.clearTimeout(refreshTimer)
  const status = logs.value.find((row) => row.name === logName)?.status
  if (disposed || !remaining || !['Queued', 'Sending'].includes(status)) return
  refreshTimer = window.setTimeout(async () => {
    await loadLogs()
    pollDelivery(logName, remaining - 1)
  }, 1000)
}

onMounted(() => {
  loadPage()
  $socket?.on(DELIVERY_EVENT, onDeliveryUpdated)
  pollTimer = window.setInterval(() => {
    if (!document.hidden && !busy.value) loadLogs({ silent: true })
  }, POLL_MS)
})
onBeforeUnmount(() => {
  disposed = true
  window.clearTimeout(refreshTimer)
  window.clearInterval(pollTimer)
  $socket?.off(DELIVERY_EVENT, onDeliveryUpdated)
})
</script>
