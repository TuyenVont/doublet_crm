<template>
  <div class="flex h-full flex-col overflow-hidden bg-surface-white">
    <LayoutHeader>
      <template #left-header>
        <div class="flex items-center gap-2">
          <Button variant="ghost" icon="chevron-left" @click="goBack" />
          <div class="text-lg-medium text-ink-gray-9">{{ __('Deals') }} / {{ __('New Deal') }}</div>
        </div>
      </template>
    </LayoutHeader>

    <div class="min-h-0 flex-1 overflow-y-auto p-4 sm:p-6">
      <section class="mx-auto max-w-3xl rounded-xl border border-outline-gray-2 bg-white p-5 sm:p-6">
        <RecordLoadError
          v-if="loadError"
          :error="loadError"
          entity="Deal context"
          list-route="Deals"
          @retry="load"
        />

        <template v-else>
          <div v-if="loading" class="py-12 text-center text-sm text-ink-gray-5">
            {{ __('Loading Deal context...') }}
          </div>

          <form v-else class="space-y-5" @submit.prevent="save">
            <div v-if="error" role="alert" class="rounded border border-red-200 bg-red-50 p-3 text-sm text-red-700">
              {{ error }}
            </div>

            <label class="block space-y-1">
              <span class="text-sm font-medium text-ink-gray-8">{{ __('Deal Title') }} *</span>
              <input v-model="form.deal_title" class="h-9 w-full rounded-md border border-outline-gray-2 px-3 text-sm leading-normal" maxlength="140" />
            </label>

            <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <label class="block space-y-1">
                <span class="text-sm font-medium text-ink-gray-8">{{ __('Pipeline') }} *</span>
                <select v-model="form.pipeline" class="h-9 w-full rounded-md border border-outline-gray-2 bg-white px-3 text-sm leading-normal" @change="pipelineChanged">
                  <option value="">{{ __('Select Pipeline') }}</option>
                  <option v-for="pl in pipelines" :key="pl.name" :value="pl.name">
                    {{ pl.pipeline_name || pl.name }}
                  </option>
                </select>
              </label>

              <label class="block space-y-1">
                <span class="text-sm font-medium text-ink-gray-8">{{ __('Stage') }} *</span>
                <select v-model="form.stage" class="h-9 w-full rounded-md border border-outline-gray-2 bg-white px-3 text-sm leading-normal">
                  <option value="">{{ __('Select Stage') }}</option>
                  <option v-for="stage in filteredStages" :key="stage.name" :value="stage.name">
                    {{ stage.stage_name || stage.name }}
                  </option>
                </select>
              </label>

              <label class="block space-y-1">
                <span class="text-sm font-medium text-ink-gray-8">{{ __('Currency') }}</span>
                <select v-model="form.currency" class="h-9 w-full rounded-md border border-outline-gray-2 bg-white px-3 text-sm leading-normal">
                  <option v-for="code in supportedCurrencies" :key="code" :value="code">{{ code }}</option>
                </select>
              </label>

              <label class="block space-y-1">
                <span class="text-sm font-medium text-ink-gray-8">{{ __('Amount') }} ({{ form.currency }})</span>
                <input v-model="form.amount" type="number" min="0" :step="amountStep" class="h-9 w-full rounded-md border border-outline-gray-2 px-3 text-sm tabular-nums leading-normal" />
              </label>

              <label class="block space-y-1">
                <span class="text-sm font-medium text-ink-gray-8">{{ __('Customer Type') }} *</span>
                <select v-model="form.deal_type" :disabled="contextLocked" class="h-9 w-full rounded-md border border-outline-gray-2 bg-white px-3 text-sm leading-normal" @change="customerTypeChanged">
                  <option value="">{{ __('Select') }}</option>
                  <option value="PERSONAL">{{ __('Personal') }}</option>
                  <option value="COMPANY">{{ __('Company') }}</option>
                </select>
              </label>

              <label class="block space-y-1">
                <span class="text-sm font-medium text-ink-gray-8">{{ __('Expected Close Date') }}</span>
                <input v-model="form.expected_close_date" type="date" class="h-9 w-full rounded-md border border-outline-gray-2 px-3 text-sm tabular-nums leading-normal" />
              </label>

              <div v-if="form.deal_type === 'PERSONAL'" class="space-y-1 sm:col-span-2">
                <span class="text-sm font-medium text-ink-gray-8">{{ __('Contact') }} *</span>
                <p v-if="sourceContact" class="flex min-h-9 items-center rounded-md bg-surface-gray-1 px-3 py-1.5 text-sm text-ink-gray-8">{{ contactLabel(sourceContact) }}</p>
                <Link v-else paged size="control" :value="form.contact" doctype="DoubleT Contact" :placeholder="__('Select Contact')" @change="value => (form.contact = value || '')" />
              </div>

              <template v-if="form.deal_type === 'COMPANY'">
                <div class="space-y-1">
                  <span class="text-sm font-medium text-ink-gray-8">{{ __('Company') }} *</span>
                  <p v-if="sourceCompany || linkedCompany" class="flex min-h-9 items-center rounded-md bg-surface-gray-1 px-3 py-1.5 text-sm text-ink-gray-8">{{ (sourceCompany || linkedCompany).company_name || (sourceCompany || linkedCompany).name }}</p>
                  <Link v-else paged size="control" :value="form.company" doctype="DoubleT Company" :placeholder="__('Select Company')" @change="companyChanged" />
                </div>

                <label class="block space-y-1">
                  <span class="text-sm font-medium text-ink-gray-8">{{ __('Representative Contact') }}</span>
                  <Link paged size="control" :value="form.contact" doctype="DoubleT Contact" :filters="{ company: form.company }" :disabled="!form.company || contactsLoading" :selected-label="form.contact === sourceContact?.name ? contactLabel(sourceContact) : ''" :placeholder="form.company ? __('Select a representative') : __('Select a Company first')" @change="value => (form.contact = value || '')" />
                  <span v-if="companyContacts.length > 1" class="block text-xs text-ink-gray-5">{{ __('Choose the representative for this Deal.') }}</span>
                  <div v-if="contactsError" role="alert" class="flex items-center justify-between gap-2 rounded border border-red-200 bg-red-50 p-2 text-xs text-red-700">
                    <span>{{ contactsError }}</span>
                    <Button variant="subtle" :label="__('Retry')" :disabled="contactsLoading" @click="retryCompanyContacts" />
                  </div>
                </label>
              </template>
              <div class="space-y-1">
                <span class="block text-sm font-medium text-ink-gray-8">{{ __('Source') }}</span>
                <Link
                  size="control"
                  :value="form.source"
                  doctype="DoubleT Lead Source"
                  :placeholder="__('Select Source')"
                  @change="value => (form.source = value || '')"
                />
              </div>

              <div class="space-y-1">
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

              <div class="sm:col-span-2">
                <UtmFieldsGroup
                  :source="form.source"
                  v-model:utm-source="form.utm_source"
                  v-model:utm-medium="form.utm_medium"
                  v-model:utm-campaign="form.utm_campaign"
                  v-model:utm-content="form.utm_content"
                  v-model:utm-term="form.utm_term"
                />
              </div>
            </div>

            <div class="flex justify-end gap-2 border-t border-outline-gray-2 pt-5">
              <Button variant="subtle" class="active:scale-[0.98] transition-transform duration-150" :label="__('Cancel')" @click="goBack" />
              <Button
                variant="solid"
                class="active:scale-[0.98] transition-transform duration-150"
                type="submit"
                :label="__('Create Deal')"
                :loading="saving"
                :disabled="contactsLoading || Boolean(contactsError)"
              />
            </div>
          </form>
        </template>
      </section>
    </div>
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Button, call, toast } from 'frappe-ui'

import LayoutHeader from '@/components/LayoutHeader.vue'
import Link from '@/components/Controls/Link.vue'
import UtmFieldsGroup from '@/components/Marketing/UtmFieldsGroup.vue'
import RecordLoadError from '@/components/RecordLoadError.vue'
import { normalizeUtmValue, validateRequiredUtm } from '@/utils/marketingAttribution'
import { getCreatePermission } from '@/utils/permissions'
import { getBaseCurrency, getCurrencyStep, getSupportedCurrencies } from '@/utils/currency'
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

const route = useRoute()
const router = useRouter()
const loading = ref(true)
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

const supportedCurrencies = getSupportedCurrencies()
const form = reactive({
  ...emptyDealForm(),
  pipeline: '',
  currency: getBaseCurrency(),
  source: '',
  campaign: '',
  utm_source: '',
  utm_medium: '',
  utm_campaign: '',
  utm_content: '',
  utm_term: '',
})
const filteredStages = computed(() => filterStagesByPipeline(stages.value, form.pipeline))
const amountStep = computed(() => getCurrencyStep(form.currency))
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
    const res = await call('doublet_crm.api.contact_companies.get_company_contacts', {
      company,
      page_length: 20,
    })
    const rows = res?.contacts || []
    if (!contactRequests.isCurrent(request) || form.company !== company) return
    companyContacts.value = rows
    form.contact = (sourceContact.value?.name === preferredContact && rows.some(row => row.name === preferredContact)) || companyContacts.value.some(row => row.name === preferredContact)
      ? preferredContact : representativeDefault(companyContacts.value)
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
  Object.assign(form, emptyDealForm())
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
    const queryPipeline = Array.isArray(route.query.pipeline) ? '' : String(route.query.pipeline || '')
    const queryStage = Array.isArray(route.query.stage) ? '' : String(route.query.stage || '')
    form.pipeline = pickDefaultPipeline(pipelines.value, queryPipeline || pRes?.default_pipeline)
    if (queryStage && isStageInPipeline(queryStage, stages.value, form.pipeline)) {
      form.stage = queryStage
    } else {
      form.stage = findFirstOpenStage(stages.value, form.pipeline)
    }

    const contactName = Array.isArray(route.query.contact) ? '' : String(route.query.contact || '')
    const companyName = Array.isArray(route.query.company) ? '' : String(route.query.company || '')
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
    } else if (form.company) await loadCompanyContacts(form.company)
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
  } else if (sourceContact.value && form.deal_type === 'PERSONAL') form.contact = sourceContact.value.name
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
  // The server validates Contact–Company membership; lookup results are paged.
  if (form.amount !== '' && (!Number.isFinite(Number(form.amount)) || Number(form.amount) < 0)) return __('Amount must be a non-negative number.')
  const utmError = validateRequiredUtm(form)
  if (utmError) return __(utmError)
  return ''
}

async function save() {
  if (saving.value) return
  error.value = validate()
  if (error.value) return
  saving.value = true
  try {
    const saved = await call('frappe.client.insert', {
      doc: {
        doctype: 'DoubleT Deal',
        deal_title: form.deal_title.trim(),
        amount: form.amount === '' ? 0 : Number(form.amount),
        currency: form.currency || getBaseCurrency(),
        pipeline: form.pipeline || null,
        stage: form.stage,
        deal_type: form.deal_type,
        contact: form.contact || null,
        company: form.company || null,
        expected_close_date: form.expected_close_date || null,
        source: form.source || null,
        campaign: form.campaign || null,
        utm_source: normalizeUtmValue(form.utm_source) || null,
        utm_medium: normalizeUtmValue(form.utm_medium) || null,
        utm_campaign: normalizeUtmValue(form.utm_campaign) || null,
        utm_content: normalizeUtmValue(form.utm_content) || null,
        utm_term: normalizeUtmValue(form.utm_term) || null,
      },
    })
    toast.success(__('Deal created'))
    await router.replace({ name: 'DealDetail', params: { dealId: saved.name } })
  } catch (exception) {
    error.value = apiError(exception)
  } finally {
    saving.value = false
  }
}

function goBack() {
  if (sourceContact.value) return router.push({ name: 'ContactDetail', params: { contactId: sourceContact.value.name } })
  if (sourceCompany.value) return router.push({ name: 'CompanyDetail', params: { companyId: sourceCompany.value.name } })
  return router.push({ name: 'Deals' })
}

watch(() => route.fullPath, load, { immediate: true })
</script>
