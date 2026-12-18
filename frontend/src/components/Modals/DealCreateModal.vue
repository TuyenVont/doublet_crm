<template>
  <Dialog v-model:open="show" :title="__('Create Deal')" size="2xl">
    <template #default>
      <div v-if="loading" class="flex items-center justify-center py-10 text-sm text-ink-gray-5">
        {{ __('Loading Deal context...') }}
      </div>

      <RecordLoadError
        v-else-if="loadError"
        :error="loadError"
        entity="Deal context"
        list-route="Deals"
        @retry="load"
      />

      <form v-else id="deal-create-modal-form" class="grid grid-cols-1 gap-4 md:grid-cols-2" @submit.prevent="save">
        <div v-if="error" role="alert" class="md:col-span-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2.5 text-sm text-red-700">
          {{ error }}
        </div>

        <label class="space-y-1 md:col-span-2">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Deal Title') }} *</span>
          <input
            v-model="form.deal_title"
            type="text"
            maxlength="140"
            :placeholder="__('Deal Title')"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Pipeline') }} *</span>
          <select
            v-model="form.pipeline"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none"
            @change="pipelineChanged"
          >
            <option value="">{{ __('Select Pipeline') }}</option>
            <option v-for="pl in pipelines" :key="pl.name" :value="pl.name">
              {{ pl.pipeline_name || pl.name }}
            </option>
          </select>
        </label>

        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Stage') }} *</span>
          <select
            v-model="form.stage"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none"
          >
            <option value="">{{ __('Select Stage') }}</option>
            <option v-for="stage in filteredStages" :key="stage.name" :value="stage.name">
              {{ stage.stage_name || stage.name }}
            </option>
          </select>
        </label>

        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Currency') }}</span>
          <select
            v-model="form.currency"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none"
          >
            <option v-for="code in supportedCurrencies" :key="code" :value="code">{{ code }}</option>
          </select>
        </label>

        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Amount') }} ({{ form.currency }})</span>
          <input
            v-model="form.amount"
            type="number"
            min="0"
            :step="amountStep"
            :placeholder="amountPlaceholder"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm tabular-nums leading-normal focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Customer Type') }} *</span>
          <select
            v-model="form.deal_type"
            :disabled="contextLocked"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none disabled:bg-surface-gray-1"
            @change="customerTypeChanged"
          >
            <option value="">{{ __('Select') }}</option>
            <option value="PERSONAL">{{ __('Personal') }}</option>
            <option value="COMPANY">{{ __('Company') }}</option>
          </select>
        </label>

        <label class="space-y-1">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Expected Close Date') }}</span>
          <input
            v-model="form.expected_close_date"
            type="date"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm tabular-nums leading-normal focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <div v-if="form.deal_type === 'PERSONAL'" class="space-y-1 md:col-span-2">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Contact') }} *</span>
          <p v-if="sourceContact" class="flex min-h-9 items-center rounded-md bg-surface-gray-1 px-3 py-1.5 text-sm text-ink-gray-8">
            {{ contactLabel(sourceContact) }}
          </p>
          <Link
            v-else
            paged
            size="control"
            :value="form.contact"
            doctype="DoubleT Contact"
            :placeholder="__('Select Contact')"
            @change="value => (form.contact = value || '')"
          />
        </div>

        <template v-if="form.deal_type === 'COMPANY'">
          <div class="space-y-1">
            <span class="block text-sm font-medium text-ink-gray-8">{{ __('Company') }} *</span>
            <p v-if="sourceCompany || linkedCompany" class="flex min-h-9 items-center rounded-md bg-surface-gray-1 px-3 py-1.5 text-sm text-ink-gray-8">
              {{ (sourceCompany || linkedCompany).company_name || (sourceCompany || linkedCompany).name }}
            </p>
            <Link
              v-else
              paged
              size="control"
              :value="form.company"
              doctype="DoubleT Company"
              :placeholder="__('Select Company')"
              @change="companyChanged"
            />
          </div>

          <div class="space-y-1">
            <span class="block text-sm font-medium text-ink-gray-8">{{ __('Representative Contact') }}</span>
            <Link
              paged
              size="control"
              :value="form.contact"
              doctype="DoubleT Contact"
              :filters="{ company: form.company }"
              :disabled="!form.company || contactsLoading"
              :selected-label="form.contact === sourceContact?.name ? contactLabel(sourceContact) : ''"
              :placeholder="form.company ? __('Select a representative') : __('Select a Company first')"
              @change="value => (form.contact = value || '')"
            />
            <span v-if="companyContacts.length > 1" class="block text-xs text-ink-gray-5">
              {{ __('Choose the representative for this Deal.') }}
            </span>
            <div v-if="contactsError" role="alert" class="flex items-center justify-between gap-2 rounded-md border border-red-200 bg-red-50 p-2 text-xs text-red-700">
              <span>{{ contactsError }}</span>
              <Button variant="subtle" :label="__('Retry')" :disabled="contactsLoading" @click="retryCompanyContacts" />
            </div>
          </div>
        </template>

        <div class="space-y-1 md:col-span-2">
          <span class="block text-sm font-medium text-ink-gray-8">{{ __('Campaign') }}</span>
          <Link
            paged
            size="control"
            :value="form.campaign"
            doctype="DoubleT Campaign"
            :placeholder="__('Select Campaign')"
            @change="value => (form.campaign = value || '')"
          />
        </div>

        <details class="md:col-span-2 rounded-lg border border-outline-gray-2 bg-surface-gray-1/40 px-3.5 py-2.5">
          <summary class="cursor-pointer text-sm font-medium text-ink-gray-7">
            {{ __('UTM Tracking (Optional)') }}
          </summary>
          <div class="mt-3 grid grid-cols-1 gap-3 md:grid-cols-2">
            <label class="space-y-1">
              <span class="block text-xs font-medium text-ink-gray-7">{{ __('UTM Source') }}</span>
              <input v-model="form.utm_source" type="text" maxlength="140" class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none" />
            </label>
            <label class="space-y-1">
              <span class="block text-xs font-medium text-ink-gray-7">{{ __('UTM Medium') }}</span>
              <input v-model="form.utm_medium" type="text" maxlength="140" class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none" />
            </label>
            <label class="space-y-1">
              <span class="block text-xs font-medium text-ink-gray-7">{{ __('UTM Campaign') }}</span>
              <input v-model="form.utm_campaign" type="text" maxlength="140" class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none" />
            </label>
            <label class="space-y-1">
              <span class="block text-xs font-medium text-ink-gray-7">{{ __('UTM Content') }}</span>
              <input v-model="form.utm_content" type="text" maxlength="140" class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none" />
            </label>
            <label class="space-y-1 md:col-span-2">
              <span class="block text-xs font-medium text-ink-gray-7">{{ __('UTM Term') }}</span>
              <input v-model="form.utm_term" type="text" maxlength="140" class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm leading-normal focus:border-outline-gray-4 focus:outline-none" />
            </label>
          </div>
        </details>
      </form>
    </template>

    <template #actions>
      <div class="flex justify-end gap-2">
        <Button
          class="active:scale-[0.98] transition-transform duration-150"
          :label="__('Cancel')"
          :disabled="saving"
          @click="show = false"
        />
        <Button
          variant="solid"
          class="active:scale-[0.98] transition-transform duration-150"
          :label="__('Create Deal')"
          :loading="saving"
          :disabled="loading || Boolean(loadError) || contactsLoading || Boolean(contactsError)"
          @click="save"
        />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { Button, Dialog, call, toast } from 'frappe-ui'

import Link from '@/components/Controls/Link.vue'
import RecordLoadError from '@/components/RecordLoadError.vue'
import { getCreatePermission } from '@/utils/permissions'
import { getBaseCurrency, getCurrencyPrecision, getCurrencyStep, getSupportedCurrencies } from '@/utils/currency'
import {
  filterStagesByPipeline,
  findFirstOpenStage,
  isStageInPipeline,
  pickDefaultPipeline,
} from '@/utils/pipelines'
import {
  createLatestRequestGate,
  contactCompanyDealContext,
  customerContextFromSource,
  emptyDealForm,
  representativeDefault,
} from '@/utils/dealContext'

const show = defineModel({ type: Boolean, default: false })
const props = defineProps({
  contactId: { type: String, default: '' },
  companyId: { type: String, default: '' },
  initialPipeline: { type: String, default: '' },
  initialStage: { type: String, default: '' },
})
const emit = defineEmits(['created'])

const loading = ref(false)
const saving = ref(false)
const contactsLoading = ref(false)
const contactsError = ref('')
const error = ref('')
const loadError = ref(null)
const pipelines = ref([])
const stages = ref([])
const sourceContact = ref(null)
const sourceCompany = ref(null)
const linkedCompany = ref(null)
const companyContacts = ref([])

function emptyModalDealForm() {
  return {
    ...emptyDealForm(),
    pipeline: '',
    currency: getBaseCurrency(),
    campaign: '',
    utm_source: '',
    utm_medium: '',
    utm_campaign: '',
    utm_content: '',
    utm_term: '',
  }
}

const supportedCurrencies = getSupportedCurrencies()
const form = reactive(emptyModalDealForm())
const filteredStages = computed(() => filterStagesByPipeline(stages.value, form.pipeline))
const amountStep = computed(() => getCurrencyStep(form.currency))
const amountPlaceholder = computed(() => getCurrencyPrecision(form.currency) === 0 ? '0' : '0.00')
const contextRequests = createLatestRequestGate()
const contactRequests = createLatestRequestGate()

const contextLocked = computed(() => Boolean(sourceCompany.value || (sourceContact.value && !linkedCompany.value)))

function apiError(exception) {
  return exception?.messages?.join?.('; ') || exception?.message || __('Request failed')
}

function contactLabel(contact) {
  return [contact?.first_name, contact?.last_name].filter(Boolean).join(' ') || contact?.name || ''
}

async function loadCompanyContacts(company, preferredContact = '') {
  const request = contactRequests.next()
  companyContacts.value = []
  form.contact = ''
  contactsError.value = ''
  if (!company) {
    contactsLoading.value = false
    return
  }
  contactsLoading.value = true
  try {
    const rows = await call('frappe.client.get_list', {
      doctype: 'DoubleT Contact',
      filters: { company },
      fields: ['name', 'first_name', 'last_name', 'company'],
      order_by: 'first_name asc, last_name asc',
      limit_page_length: 2,
    })
    if (!contactRequests.isCurrent(request) || form.company !== company) return
    companyContacts.value = rows || []
    form.contact = (sourceContact.value?.name === preferredContact && sourceContact.value?.company === company) || companyContacts.value.some(row => row.name === preferredContact)
      ? preferredContact
      : representativeDefault(companyContacts.value)
  } catch (exception) {
    if (!contactRequests.isCurrent(request) || form.company !== company) return
    companyContacts.value = []
    form.contact = ''
    contactsError.value = apiError(exception)
  } finally {
    if (contactRequests.isCurrent(request)) contactsLoading.value = false
  }
}

async function load() {
  const request = contextRequests.next()
  contactRequests.invalidate()
  loading.value = true
  error.value = ''
  loadError.value = null
  sourceContact.value = null
  sourceCompany.value = null
  linkedCompany.value = null
  companyContacts.value = []
  contactsLoading.value = false
  contactsError.value = ''
  Object.assign(form, emptyModalDealForm())
  try {
    const permission = await getCreatePermission(call, 'DoubleT Deal')
    if (permission.error) throw permission.error
    if (!permission.allowed) throw new Error(__('You do not have permission to create Deals.'))

    const [pRes, loadedStages] = await Promise.all([
      call('doublet_crm.api.pipelines.list_pipelines', { include_disabled: 0 }).catch(() => null),
      call('frappe.client.get_list', {
        doctype: 'DoubleT Deal Stage',
        filters: { enabled: 1 },
        fields: ['name', 'stage_name', 'pipeline', 'stage_type', 'sort_order'],
        order_by: 'sort_order asc',
        limit_page_length: 200,
      }),
    ])
    if (!contextRequests.isCurrent(request)) return
    pipelines.value = pRes?.pipelines || []
    stages.value = loadedStages || []
    form.pipeline = pickDefaultPipeline(pipelines.value, props.initialPipeline || pRes?.default_pipeline)
    if (props.initialStage && isStageInPipeline(props.initialStage, stages.value, form.pipeline)) {
      form.stage = props.initialStage
    } else {
      form.stage = findFirstOpenStage(stages.value, form.pipeline)
    }

    const contactName = String(props.contactId || '')
    const companyName = String(props.companyId || '')
    if (contactName && companyName) throw new Error(__('Deal context must contain either a Contact or a Company, not both.'))

    let loadedContact = null
    let loadedCompany = null
    let loadedLinkedCompany = null
    if (contactName) {
      loadedContact = await call('frappe.client.get', { doctype: 'DoubleT Contact', name: contactName })
      if (loadedContact.company) {
        try {
          loadedLinkedCompany = await call('frappe.client.get', { doctype: 'DoubleT Company', name: loadedContact.company })
        } catch { /* Personal Deal remains available when Company is unreadable. */ }
      }
    } else if (companyName) {
      loadedCompany = await call('frappe.client.get', { doctype: 'DoubleT Company', name: companyName })
    }
    if (!contextRequests.isCurrent(request)) return
    sourceContact.value = loadedContact
    sourceCompany.value = loadedCompany
    linkedCompany.value = loadedLinkedCompany
    Object.assign(form, customerContextFromSource({ contact: sourceContact.value, company: sourceCompany.value }))
    if (sourceContact.value && linkedCompany.value) {
      Object.assign(form, contactCompanyDealContext(sourceContact.value, linkedCompany.value))
      await loadCompanyContacts(form.company, sourceContact.value.name)
    } else if (form.company) {
      await loadCompanyContacts(form.company)
    }
  } catch (exception) {
    if (contextRequests.isCurrent(request)) loadError.value = exception
  } finally {
    if (contextRequests.isCurrent(request)) loading.value = false
  }
}

function customerTypeChanged() {
  contactRequests.invalidate()
  form.contact = ''
  form.company = ''
  companyContacts.value = []
  contactsLoading.value = false
  contactsError.value = ''
  if (sourceContact.value && linkedCompany.value) {
    const context = contactCompanyDealContext(sourceContact.value, linkedCompany.value, form.deal_type)
    form.company = context.company
    form.contact = context.contact
  } else if (sourceContact.value && form.deal_type === 'PERSONAL') {
    form.contact = sourceContact.value.name
  }
  if (linkedCompany.value && form.deal_type === 'COMPANY') {
    void loadCompanyContacts(form.company, sourceContact.value.name)
  }
}

async function companyChanged(value) {
  form.company = value || ''
  await loadCompanyContacts(form.company)
}

async function retryCompanyContacts() {
  await loadCompanyContacts(form.company)
}

function pipelineChanged() {
  if (!isStageInPipeline(form.stage, stages.value, form.pipeline)) {
    form.stage = findFirstOpenStage(stages.value, form.pipeline)
  }
}

function validate() {
  if (contactsLoading.value) return __('Wait for Company Contacts to finish loading.')
  if (contactsError.value) return __('Retry loading Company Contacts before creating the Deal.')
  if (!form.deal_title.trim()) return __('Deal Title is required.')
  if (pipelines.value.length && !form.pipeline) return __('Pipeline is required.')
  if (!form.stage) return __('Stage is required.')
  if (!['PERSONAL', 'COMPANY'].includes(form.deal_type)) return __('Customer Type is required.')
  if (form.deal_type === 'PERSONAL' && !form.contact) return __('Contact is required for a Personal Deal.')
  if (form.deal_type === 'COMPANY' && !form.company) return __('Company is required for a Company Deal.')
  if (form.amount !== '' && (!Number.isFinite(Number(form.amount)) || Number(form.amount) < 0)) return __('Amount must be zero or positive.')
  return ''
}

async function save() {
  if (saving.value || loading.value) return
  error.value = validate()
  if (error.value) return

  saving.value = true
  try {
    const deal = await call('frappe.client.insert', {
      doc: {
        doctype: 'DoubleT Deal',
        deal_title: form.deal_title.trim(),
        pipeline: form.pipeline || null,
        stage: form.stage,
        deal_type: form.deal_type,
        contact: form.contact || null,
        company: form.deal_type === 'COMPANY' ? form.company || null : null,
        amount: form.amount === '' ? 0 : Number(form.amount),
        currency: form.currency || getBaseCurrency(),
        expected_close_date: form.expected_close_date || null,
        campaign: form.campaign || null,
        utm_source: form.utm_source?.trim() || null,
        utm_medium: form.utm_medium?.trim() || null,
        utm_campaign: form.utm_campaign?.trim() || null,
        utm_content: form.utm_content?.trim() || null,
        utm_term: form.utm_term?.trim() || null,
      },
    })
    toast.success(__('Deal created'))
    show.value = false
    emit('created', deal)
  } catch (exception) {
    error.value = apiError(exception)
  } finally {
    saving.value = false
  }
}

watch(show, (open) => {
  if (open) load()
})
</script>
