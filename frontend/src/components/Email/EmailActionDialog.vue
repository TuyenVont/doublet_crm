<template>
  <Dialog v-model:open="open" :title="title" size="lg" :dismissible="!busy" :showCloseButton="!busy">
    <div class="max-h-[70vh] space-y-4 overflow-y-auto p-1">
      <p v-if="error" role="alert" class="text-sm text-red-700">{{ error }}</p>
      <template v-if="mode === 'settings'">
        <p v-if="!settings.accounts.length" class="text-sm">{{ __('No CRM mailboxes are assigned to you.') }}</p>
        <section v-for="account in settings.accounts" :key="account.name" class="space-y-2 rounded-md border border-outline-gray-2 p-3">
          <h3 class="break-words text-sm font-semibold">{{ account.name }}</h3>
          <p class="break-all text-sm">{{ account.email_id }}</p>
          <div class="flex flex-wrap gap-2 text-xs">
            <Badge :label="__('Incoming') + ' · ' + __(configured(account.enable_incoming))" />
            <Badge :label="__('Outgoing') + ' · ' + __(configured(account.enable_outgoing))" />
          </div>
          <p v-if="account.awaiting_password || account.no_failed" class="text-sm text-red-700">{{ __('Check mailbox credentials and the incoming server in Email Account.') }}</p>
          <Button v-if="settings.can_configure" type="button" :label="__('Test connection')" :disabled="busy"
            :loading="checking === account.name" @click="check(account.name)" />
          <div role="status" aria-live="polite" aria-atomic="true" class="text-sm">
            <p v-if="checking === account.name">{{ __('Checking incoming and outgoing connections…') }}</p>
            <p v-else-if="results[account.name]?.error" class="text-ink-red-3">{{ results[account.name].error }}</p>
            <p v-else-if="results[account.name]">
              {{ __('Incoming') }} · {{ __(results[account.name].incoming) }} /
              {{ __('Outgoing') }} · {{ __(results[account.name].outgoing) }}
            </p>
          </div>
        </section>
        <div v-if="settings.can_configure" class="space-y-2 text-sm">
          <p>{{ __('Enable incoming and outgoing in Email Account. Set Append To to Communication on the account and IMAP folder. Configure the CRM mailbox and Sales owner on the site, assign User Emails, and enable the scheduler and short worker.') }}</p>
          <a href="/app/email-account" class="text-ink-blue-4 underline">{{ __('Manage Email Accounts') }}</a>
        </div>
        <p v-else class="text-sm text-ink-gray-6">{{ __('Ask your system administrator to configure or assign a mailbox.') }}</p>
      </template>
      <form v-else class="space-y-3" @submit.prevent="submit">
        <FormControl v-if="compose" v-model="mailbox" type="select" :label="__('From mailbox')" :options="outgoing" :disabled="busy" />
        <FormControl v-model="doctype" type="select" :label="__('Record type')" :options="['DoubleT Lead', 'DoubleT Contact']" :disabled="busy" />
        <Link :key="doctype" v-model="record" paged :doctype="doctype" :label="__('Customer record')" :placeholder="__('Select customer')" :disabled="busy" />
        <p v-if="record" class="break-all text-sm" aria-live="polite">
          {{ loadingAddress ? __('Loading email address…') : address || __('No available email address.') }}
        </p>
        <template v-if="compose">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <EmailTemplatePicker
              :reference-doctype="doctype"
              :reference-name="record"
              :current-subject="subject"
              :current-body="body"
              :disabled="busy"
              @apply="applyTemplate"
            />
          </div>
          <FormControl v-model="subject" :label="__('Subject')" maxlength="140" :disabled="busy" />
          <label class="block space-y-1 text-sm">
            <span>{{ __('Message') }}</span>
            <textarea v-model="body" required rows="5" maxlength="10000" :disabled="busy"
              class="block w-full rounded-md border border-outline-gray-3 px-3 py-2" />
          </label>
        </template>
        <p v-else class="text-sm text-ink-gray-6">{{ __('This links all messages in the thread to the selected record. Its email must match the sender.') }}</p>
        <div class="flex flex-wrap justify-end gap-2">
          <Button type="button" :label="__('Cancel')" :disabled="busy" @click="open = false" />
          <Button type="submit" variant="solid" :label="compose ? __('Send email') : __('Link thread')" :disabled="!valid" :loading="busy" />
        </div>
      </form>
    </div>
  </Dialog>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { Badge, Button, Dialog, FormControl, call } from 'frappe-ui'
import Link from '@/components/Controls/Link.vue'
import EmailTemplatePicker from '@/components/Templates/EmailTemplatePicker.vue'
import { message } from '@/utils/quotation'
import { emailRequestId } from '@/utils/emailInbox'

const props = defineProps({ mode: String, thread: String, settings: Object })
const emit = defineEmits(['close', 'saved'])
const api = 'doublet_crm.email_inbox'
const busy = ref(false)
const open = computed({ get: () => true, set: value => { if (!value && !busy.value) emit('close') } })
const compose = computed(() => props.mode === 'compose')
const title = computed(() => compose.value ? __('New email') : props.mode === 'link' ? __('Link customer record') : __('Email settings'))
const outgoing = computed(() => props.settings.accounts.filter(a => a.enable_outgoing).map(a => ({ label: a.email_id, value: a.name })))
const mailbox = ref(outgoing.value[0]?.value || '')
const doctype = ref('DoubleT Lead')
const record = ref('')
const address = ref('')
const subject = ref('')
const body = ref('')
const error = ref('')
const checking = ref('')
const results = ref({})
const loadingAddress = ref(false)
const requestId = emailRequestId()
const valid = computed(() => address.value && !loadingAddress.value && (!compose.value || (mailbox.value && subject.value.trim() && body.value.trim())))

watch(doctype, () => { record.value = '' }, { flush: 'sync' })
watch([doctype, record], async ([reference_doctype, reference_name], _, onCleanup) => {
  let current = true
  onCleanup(() => { current = false })
  address.value = ''
  error.value = ''
  loadingAddress.value = Boolean(reference_name)
  if (!reference_name) return
  try {
    const value = await call(api + '.customer_address', { reference_doctype, reference_name })
    if (current) address.value = value
  } catch (e) {
    if (current) error.value = message(e)
  } finally {
    if (current) loadingAddress.value = false
  }
})

function applyTemplate(result) {
  subject.value = result.subject
  body.value = result.body
}

function configured(enabled) {
  return enabled ? 'Enabled' : 'Disabled'
}

async function check(name) {
  if (busy.value) return
  busy.value = true
  checking.value = name
  try {
    const result = await call(api + '.check_connection', { mailbox: name })
    if (!result?.incoming || !result?.outgoing) throw new Error(__('No connection result was returned.'))
    results.value[name] = result
  } catch (e) {
    results.value[name] = { error: message(e) }
  } finally {
    checking.value = ''
    busy.value = false
  }
}

async function submit() {
  if (!valid.value || busy.value) return
  busy.value = true
  error.value = ''
  const target = { reference_doctype: doctype.value, reference_name: record.value }
  try {
    let thread = props.thread
    if (compose.value) {
      const sent = await call(api + '.compose', { ...target, mailbox: mailbox.value, recipient: address.value,
        subject: subject.value, body: body.value, request_id: requestId })
      thread = sent.communication
    } else {
      await call(api + '.link_record', { thread, ...target })
    }
    emit('saved', thread)
  } catch (e) {
    error.value = message(e)
  } finally {
    busy.value = false
  }
}
</script>
