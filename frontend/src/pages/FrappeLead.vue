<template>
  <LayoutHeader stack-on-mobile>
    <template #left-header>
      <Breadcrumbs :items="breadcrumbs">
        <template #prefix="{ item }">
          <Icon
            v-if="item.icon"
            :icon="item.icon"
            class="mr-2 h-4"
          />
        </template>
      </Breadcrumbs>
    </template>

    <template
      v-if="!errorTitle"
      #right-header
    >
      <CustomActions
        v-if="document._actions?.length"
        :actions="document._actions"
      />

      <CustomActions
        v-if="document.actions?.length"
        :actions="document.actions"
      />

      <AssignTo
        v-model="assignees.data"
        doctype="DoubleT Lead"
        :docname="leadId"
      />

      <Dropdown
        v-if="doc && !isConverted"
        :options="statuses"
        placement="right"
      >
        <template #default="{ open }">
          <Button
            v-if="doc.status"
            :label="statusLabel(doc.status)"
            :iconRight="
              open
                ? 'chevron-up'
                : 'chevron-down'
            "
          >
            <template #prefix>
              <IndicatorIcon
                :class="
                  getDoubleTLeadStatus(doc.status).color
                "
              />
            </template>
          </Button>
        </template>
      </Dropdown>

<div class="flex flex-wrap items-center gap-2">

  <div
    v-if="syncStatus?.enabled"
    class="flex items-center gap-2"
    data-testid="lead-ai-sync"
  >
    <StatusDetailPopover
      :label="aiBadge.label"
      :theme="aiBadge.theme"
      :title="__('AI / n8n Sync Status')"
      :timestamp="syncStatus?.last_time || ''"
      :summary="aiBadge.summary"
      :reasons="aiBadge.reasons"
      :action-label="canWriteLead && !isConverted ? aiButtonLabel : ''"
      :action-loading="aiRunning"
      :secondary-label="__('Open n8n Logs')"
      @action="runAiCopilot"
      @secondary="router.push({ name: 'N8nSettings' })"
    />
    <Button
      v-if="canWriteLead && !isConverted"
      :label="aiButtonLabel"
      :loading="aiRunning"
      :disabled="aiRunning"
      @click="runAiCopilot"
    />
  </div>

  <Button
    v-if="canStartQuotation"
    :label="__('Create Quotation')"
    :loading="quotationLoading"
    @click="createQuotation"
  />

  <!-- CHƯA CONVERT -->
  <Button
    v-if="!isConverted"
    :label="__('Convert Lead')"
    variant="solid"
    @click="openConvertToDeal"
  />

  <!-- ĐÃ CONVERT -->
  <template v-else>
    <Button
      :label="__('Converted')"
      variant="subtle"
      disabled
    />

    <Button
      v-if="doc.converted_contact"
      :label="__('Open Contact')"
      variant="subtle"
      iconRight="arrow-up-right"
      @click="openConvertedContact"
    />

    <Button
      v-if="doc.converted_company"
      :label="__('Open Company')"
      variant="subtle"
      iconRight="arrow-up-right"
      @click="openConvertedCompany"
    />

    <Button
      v-if="doc.converted_deal"
      :label="__('Open Deal')"
      variant="solid"
      iconRight="arrow-up-right"
      @click="openConvertedDeal"
    />
  </template>

</div>
    </template>
  </LayoutHeader>

  <div
    v-if="doc?.merged_into"
    class="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-amber-200 bg-amber-50 px-5 py-2.5 text-sm text-amber-900"
  >
    <span>
      {{ __('This record has been merged into {0}.', [doc.merged_into]) }}
    </span>
    <Button
      variant="outline"
      size="sm"
      icon-right="arrow-right"
      :label="__('Open Primary Record')"
      @click="router.push({ name: 'LeadDetail', params: { leadId: doc.merged_into } })"
    />
  </div>

  <!-- MAIN CONTENT -->
  <div
    v-if="doc.name"
    class="flex h-full min-w-0 flex-col overflow-y-auto md:flex-row md:overflow-hidden"
  >
    <!-- ACTIVITY AREA -->
    <Tabs
      v-model="tabIndex"
      :tabs="tabs"
      class="flex min-w-0 flex-1 flex-col overflow-hidden max-md:h-full max-md:flex-none
             [&_[role='tab']]:px-0
             [&_[role='tab']]:shrink-0
             [&_[role='tablist']]:px-5
             [&_[role='tablist']]:min-h-[45px]
             [&_[role='tablist']]:gap-7.5
             [&_[role='tabpanel']:not([hidden])]:flex
             [&_[role='tabpanel']:not([hidden])]:grow"
    >
   <template #tab-panel>

  <!-- CUSTOM DATA TAB -->
  <DoubleTLeadDataPanel
    v-if="activeTabName === 'Data'"
    :lead="doc"
    @saved="onLeadDataSaved"
  />

  <SharedNotes
    v-else-if="activeTabName === 'Notes'"
    reference-doctype="DoubleT Lead"
    :reference-name="leadId"
  />

  <RecordCallHistory
    v-else-if="activeTabName === 'Calls'"
    reference-doctype="DoubleT Lead"
    :reference-name="leadId"
  />

  <ZaloRecordChat
    v-else-if="activeTabName === 'Zalo OA'"
    reference-doctype="DoubleT Lead"
    :reference-name="leadId"
  />

  <QuotationEmails
    v-else-if="activeTabName === 'Emails'"
    reference-doctype="DoubleT Lead"
    :reference-name="leadId"
  />

  <AuditLogPanel
    v-else-if="activeTabName === 'Audit Log'"
    doctype="DoubleT Lead"
    :docname="leadId"
  />

  <!-- NORMAL ACTIVITY TABS -->
  <Activities
    v-else
    ref="activities"
    v-model:reload="reload"
    v-model:tabIndex="tabIndex"
    doctype="DoubleT Lead"
    :docname="leadId"
    :tabs="tabs"
    @beforeSave="beforeStatusChange"
    @afterSave="reloadResources"
  />

</template>
    </Tabs>

    <!-- RIGHT SIDEBAR -->
    <Resizer
      class="flex flex-col justify-between border-t max-md:!w-full max-md:shrink-0 max-md:[&>.cursor-col-resize]:hidden md:border-l md:border-t-0"
      side="right"
    >
      <!-- LEAD ID -->
      <div
        class="flex h-[45px] cursor-copy items-center border-b
               px-5 py-2.5 text-lg-medium text-ink-gray-9"
        @click="copyToClipboard(leadId)"
      >
        {{ __(leadId) }}
      </div>

      <!-- PROFILE HEADER -->
      <FileUploader
        :validateFile="validateIsImageFile"
        @success="
          (file) =>
            updateField(
              'image',
              file.file_url
            )
        "
      >
        <template #default="{ openFileSelector }">
          <div
            class="flex items-center justify-start
                   gap-5 border-b p-5"
          >
            <!-- AVATAR -->
            <div class="group relative size-12">
              <Avatar
                size="3xl"
                class="size-12"
                :label="title"
                :image="doc.image"
              />

              <component
                :is="
                  doc.image
                    ? Dropdown
                    : 'div'
                "
                v-bind="
                  doc.image
                    ? {
                        options: [
                          {
                            icon: 'upload',
                            label:
                              doc.image
                                ? __('Change Image')
                                : __('Upload Image'),
                            onClick:
                              openFileSelector,
                          },
                          {
                            icon: 'trash-2',
                            label:
                              __('Remove Image'),
                            onClick:
                              () =>
                                updateField(
                                  'image',
                                  ''
                                ),
                          },
                        ],
                      }
                    : {
                        onClick:
                          openFileSelector,
                      }
                "
                class="!absolute bottom-0 left-0 right-0"
              >
                <div
                  class="z-1 absolute bottom-0.5 left-0 right-0.5
                         flex h-9 cursor-pointer items-center
                         justify-center rounded-b-full
                         bg-black bg-opacity-40 pt-3
                         opacity-0 duration-300 ease-in-out
                         group-hover:opacity-100"
                  style="
                    -webkit-clip-path: inset(12px 0 0 0);
                    clip-path: inset(12px 0 0 0);
                  "
                >
                  <CameraIcon
                    class="size-4 cursor-pointer text-white"
                  />
                </div>
              </component>
            </div>

            <!-- NAME + QUICK ACTIONS -->
            <div
              class="flex flex-col gap-2.5 truncate"
            >
              <Tooltip :text="title">
                <div
                  class="truncate text-3xl-medium
                         text-ink-gray-9"
                >
                  {{ title }}
                </div>
              </Tooltip>

              <div class="flex gap-1.5">
                <!-- CALL -->
                <Button
                  v-if="callEnabled"
                  :tooltip="__('Make a Call')"
                  :icon="PhoneIcon"
                  @click="
                    () =>
                      doc.phone ||
                      doc.mobile_no
                        ? makeCall(
                            doc.phone ||
                              doc.mobile_no
                          )
                        : toast.error(
                            __(
                              'Please set a phone number to make calls'
                            )
                          )
                  "
                />

                <!-- EMAIL -->
                <Button
                  :tooltip="
                    __('Send an Email')
                  "
                  :icon="Email2Icon"
                  @click="
                    doc.email
                      ? openEmailBox()
                      : toast.error(
                          __(
                            'Please set an email address to send emails'
                          )
                        )
                  "
                />

                <!-- WEBSITE -->
                <Button
                  v-if="doc.website"
                  :tooltip="
                    __('Go to Website')
                  "
                  :icon="LinkIcon"
                  @click="
                    openWebsite(
                      doc.website
                    )
                  "
                />

                <!-- ATTACHMENT -->
                <Button
                  :tooltip="
                    __('Attach a File')
                  "
                  :icon="AttachmentIcon"
                  @click="
                    showFilesUploader = true
                  "
                />

                <!-- DELETE -->
                <Button
                  v-if="canDelete"
                  :tooltip="__('Delete')"
                  variant="subtle"
                  theme="red"
                  icon="lucide-trash-2"
                  @click="deleteLead"
                />
              </div>

              <ErrorMessage
                :message="__(error)"
              />
            </div>
          </div>
        </template>
      </FileUploader>

      <!-- SLA -->
      <SLASection
        v-if="doc.sla_status"
        v-model="doc"
        @updateField="updateField"
      />

      <!-- NEW DOUBLET LEAD INFORMATION -->
      <div
        class="flex flex-1 flex-col
               overflow-hidden"
      >
        <DoubleTLeadInfoPanel
          :lead="doc"
          @saved="onLeadSidebarSaved"
        />
      </div>
    </Resizer>
  </div>

  <!-- ERROR -->
  <RecordLoadError
    v-else-if="errorTitle"
    :error="error"
    entity="Lead"
    list-route="Leads"
    @retry="document.reload"
  />

  <!-- CONVERT MODAL -->
  <DoubleTConvertToDealModal
    v-if="doc?.name"
    v-model="showConvertToDealModal"
    :lead="doc"
    @converted="handleConverted"
  />

  <Dialog v-model="showQuotationDealDialog" :options="{ title: __('Select Deal') }">
    <template #body-content>
      <label class="flex flex-col gap-2 text-sm">
        <span>{{ __('This Lead has multiple eligible Deals. Select one for the quotation.') }}</span>
        <Link paged v-model="quotationDeal" doctype="DoubleT Deal" :filters="{ source_lead: props.leadId }" :selected-label="quotationDeals.find(deal => deal.name === quotationDeal)?.label || ''" :placeholder="__('Select Deal')" />
      </label>
    </template>
    <template #actions>
      <Button :label="__('Cancel')" @click="showQuotationDealDialog = false" />
      <Button variant="solid" :label="__('Continue')" :disabled="!quotationDeal" @click="openQuotationDraft(quotationDeal)" />
    </template>
  </Dialog>

  <!-- FILE UPLOADER -->
  <FilesUploader
    v-model="showFilesUploader"
    doctype="DoubleT Lead"
    :docname="leadId"
    @after="
      () => {
        activities?.all_activities?.reload()
        changeTabTo('attachments')
      }
    "
  />

  <!-- DELETE MODAL -->
  <DeleteLinkedDocModal
    v-if="showDeleteLinkedDocModal"
    v-model="showDeleteLinkedDocModal"
    :doctype="'DoubleT Lead'"
    :docname="leadId"
    name="Leads"
  />

</template>

<script setup>
import {
  ref,
  computed,
  watch,
  nextTick,
  onMounted,
  onBeforeUnmount,
} from 'vue'

import {
  useRouter,
  useRoute,
} from 'vue-router'

import {
  FileUploader,
  Dropdown,
  Tooltip,
  Avatar,
  Tabs,
  Breadcrumbs,
  Dialog,
  Badge,
  call,
  usePageMeta,
  toast,
} from 'frappe-ui'

import DeleteLinkedDocModal from '@/components/DeleteLinkedDocModal.vue'
import StatusDetailPopover from '@/components/Common/StatusDetailPopover.vue'
import RecordLoadError from '@/components/RecordLoadError.vue'
import Icon from '@/components/Icon.vue'
import Resizer from '@/components/Resizer.vue'

import ActivityIcon from '@/components/Icons/ActivityIcon.vue'
import EmailIcon from '@/components/Icons/EmailIcon.vue'
import Email2Icon from '@/components/Icons/Email2Icon.vue'
import CommentIcon from '@/components/Icons/CommentIcon.vue'
import DetailsIcon from '@/components/Icons/DetailsIcon.vue'
import PhoneIcon from '@/components/Icons/PhoneIcon.vue'
import TaskIcon from '@/components/Icons/TaskIcon.vue'
import NoteIcon from '@/components/Icons/NoteIcon.vue'
import WhatsAppIcon from '@/components/Icons/WhatsAppIcon.vue'
import IndicatorIcon from '@/components/Icons/IndicatorIcon.vue'
import CameraIcon from '@/components/Icons/CameraIcon.vue'
import LinkIcon from '@/components/Icons/LinkIcon.vue'
import AttachmentIcon from '@/components/Icons/AttachmentIcon.vue'

import DoubleTConvertToDealModal from '@/components/Modals/DoubleTConvertToDealModal.vue'
import Link from '@/components/Controls/Link.vue'

import DoubleTLeadInfoPanel from '@/components/Lead/DoubleTLeadInfoPanel.vue'
import DoubleTLeadDataPanel from '@/components/Lead/DoubleTLeadDataPanel.vue'
import LayoutHeader from '@/components/LayoutHeader.vue'
import Activities from '@/components/Activities/Activities.vue'
import SharedNotes from '@/components/Notes/SharedNotes.vue'
import RecordCallHistory from '@/components/Calls/RecordCallHistory.vue'
import ZaloRecordChat from '@/components/Zalo/ZaloRecordChat.vue'
import QuotationEmails from '@/components/QuotationEmails.vue'
import AssignTo from '@/components/AssignTo.vue'
import FilesUploader from '@/components/FilesUploader/FilesUploader.vue'
import SLASection from '@/components/SLASection.vue'
import CustomActions from '@/components/CustomActions.vue'
import AuditLogPanel from '@/components/AuditLogPanel.vue'

import {
  openWebsite,
  setupCustomizations,
  copyToClipboard,
  validateIsImageFile,
} from '@/utils'

import { getView } from '@/utils/view'
import { getSettings } from '@/stores/settings'
import { globalStore } from '@/stores/global'
import { getMeta } from '@/stores/meta'
import { useDocument } from '@/data/document'
import { whatsappEnabled } from '@/composables/whatsapp'
import { callEnabled } from '@/composables/telephony'
import { useActiveTabManager } from '@/composables/useActiveTabManager'
import { message } from '@/utils/quotation'


const { brand } = getSettings()

const {
  $dialog,
  $socket,
  makeCall,
} = globalStore()

const {
  doctypeMeta,
} = getMeta('DoubleT Lead')

const route = useRoute()
const router = useRouter()


const props = defineProps({
  leadId: {
    type: String,
    required: true,
  },
})
function openConvertedDeal() {
  if (!doc.value?.converted_deal) {
    return
  }

  router.push({
    name: 'DealDetail',
    params: {
      dealId:
        doc.value.converted_deal,
    },
  })
}

function openConvertedContact() {
  if (!doc.value?.converted_contact) return
  router.push({
    name: 'ContactDetail',
    params: { contactId: doc.value.converted_contact },
  })
}

function openConvertedCompany() {
  if (!doc.value?.converted_company) return
  router.push({
    name: 'CompanyDetail',
    params: { companyId: doc.value.converted_company },
  })
}

const reload = ref(false)
const activities = ref(null)

const errorTitle = ref('')
const errorMessage = ref('')

const showDeleteLinkedDocModal =
  ref(false)

const showConvertToDealModal =
  ref(false)

const quotationLoading = ref(false)
const showQuotationDealDialog = ref(false)
const quotationDeals = ref([])
const quotationDeal = ref('')

const showFilesUploader =
  ref(false)


const {
  triggerOnChange,
  triggerOnRender,
  assignees,
  permissions,
  document,
  scripts,
  error,
} = useDocument(
  'DoubleT Lead',
  props.leadId,
  { suppressPermissionErrorToast: true },
)


const canDelete = computed(() => {
  return (
    permissions.data
      ?.permissions
      ?.delete ||
    false
  )
})


const doc = computed(() => {
  return document.doc || {}
})


const isConverted = computed(() => {
  return (
    doc.value?.status ===
      'CONVERTED' ||
    Boolean(
      doc.value?.converted_contact
    )
  )
})

const canStartQuotation = computed(() => {
  return ['QUALIFIED', 'CONVERTED'].includes(doc.value?.status)
})

function openQuotationDraft(deal) {
  showQuotationDealDialog.value = false
  router.push({
    name: 'QuotationCreate',
    query: { lead: props.leadId, deal },
  })
}

async function createQuotation() {
  if (!canStartQuotation.value || quotationLoading.value) return
  quotationLoading.value = true
  try {
    const result = await call('doublet_crm.sales_completion.get_quotation_draft_context', {
      lead_name: props.leadId,
    })
    if (result?.conversion_required) {
      toast.error(result.message || __('Convert this Lead before creating a quotation.'))
      return
    }
    if (result?.deal_required) {
      toast.error(result.message || __('Create or link a Deal before creating a quotation.'))
      return
    }
    if (result?.requires_deal_selection) {
      quotationDeals.value = result.deals || []
      quotationDeal.value = ''
      showQuotationDealDialog.value = true
      return
    }
    if (result?.deal) openQuotationDraft(result.deal)
  } catch (exception) {
    toast.error(message(exception) || __('Unable to create a quotation from this Lead.'))
  } finally {
    quotationLoading.value = false
  }
}
async function onLeadSidebarSaved(data) {
  if (
    data &&
    document.doc
  ) {
    Object.assign(
      document.doc,
      data
    )
  }

  if (
    typeof document.reload ===
    'function'
  ) {
    await document.reload()
  }

  reload.value = true
  startSyncPolling()
}

/* --------------------------------
 * INITIAL RENDER
 * -------------------------------- */

onMounted(async () => {
  if (document.doc) {
    await triggerOnRender()
  }
  $socket?.on(AI_EVENT, onLeadAiUpdated)
  loadSyncStatus()
})

onBeforeUnmount(() => {
  $socket?.off(AI_EVENT, onLeadAiUpdated)
  stopSyncPolling()
})

watch(
  () => props.leadId,
  () => {
    knownOpenTasks = null
    syncStatus.value = null
    stopSyncPolling()
    loadSyncStatus()
  }
)

/* --------------------------------
 * AI / n8n STATUS (realtime + short polling)
 * -------------------------------- */

const AI_EVENT = 'doublet_lead_ai_updated'
const SYNC_POLL_MS = 3500
const SYNC_POLL_BEATS = 4

const syncStatus = ref(null)
const aiRunning = ref(false)
let syncPollTimer = null
let knownOpenTasks = null

const canWriteLead = computed(() => Boolean(permissions.data?.permissions?.write))

const aiBadge = computed(() => {
  const s = syncStatus.value || {}
  const tasks = s.open_ai_tasks_count
    ? ' · ' + __('{0} open task(s)', [s.open_ai_tasks_count])
    : ''
  const map = {
    Success: { label: __('AI / n8n: Synced'), theme: 'green' },
    Failed: { label: __('AI / n8n: Failed'), theme: 'red' },
    Queued: { label: __('AI / n8n: Processing'), theme: 'blue' },
    Sending: { label: __('AI / n8n: Processing'), theme: 'blue' },
  }
  const item = map[s.last_status] || { label: __('AI / n8n: Not run'), theme: 'gray' }
  const reasons = []
  if (s.last_error) reasons.push(String(s.last_error))
  if (s.last_event) reasons.push(`${__('Event')}: ${s.last_event}`)
  return {
    ...item,
    label: item.label + tasks,
    title: s.last_time ? `${s.last_event || ''} ${s.last_time}`.trim() : '',
    summary: s.last_status === 'Failed'
      ? (s.last_error || __('The last AI / n8n sync failed. Retry or inspect n8n logs for details.'))
      : s.last_status === 'Success'
        ? __('The last AI / n8n sync completed successfully.')
        : __('No completed AI / n8n sync recorded yet.'),
    reasons,
  }
})

const aiButtonLabel = computed(() =>
  syncStatus.value?.last_status === 'Failed'
    ? __('Retry n8n')
    : __('Run AI / n8n')
)

async function loadSyncStatus() {
  try {
    const next = await call('doublet_crm.api.n8n.get_lead_sync_status', {
      lead_name: props.leadId,
    })
    const count = next?.open_ai_tasks_count ?? 0
    if (knownOpenTasks !== null && count > knownOpenTasks) {
      toast.success(__('A new Draft Task was created for this Lead.'))
      reload.value = true
    }
    knownOpenTasks = count
    syncStatus.value = next
  } catch (exception) {
    // Status is advisory; never disturb the Lead page.
    syncStatus.value = null
  }
}

function stopSyncPolling() {
  window.clearTimeout(syncPollTimer)
  syncPollTimer = null
}

function startSyncPolling(beats = SYNC_POLL_BEATS) {
  stopSyncPolling()
  if (!syncStatus.value?.enabled || beats <= 0) return
  syncPollTimer = window.setTimeout(async () => {
    await loadSyncStatus()
    startSyncPolling(beats - 1)
  }, SYNC_POLL_MS)
}

function onLeadAiUpdated(data) {
  if (data?.lead_name && data.lead_name !== props.leadId) return
  loadSyncStatus()
  reload.value = true
}

async function runAiCopilot() {
  if (aiRunning.value) return
  aiRunning.value = true
  try {
    await call('doublet_crm.api.n8n.trigger_lead_copilot', { lead_name: props.leadId })
    toast.success(__('AI / n8n run queued.'))
    await loadSyncStatus()
    startSyncPolling()
  } catch (exception) {
    toast.error(message(exception) || __('Unable to start the AI / n8n run.'))
  } finally {
    aiRunning.value = false
  }
}


/* --------------------------------
 * DOCUMENT ERROR
 * -------------------------------- */

watch(
  error,
  (err) => {
    if (err) {
      errorTitle.value = __(
        err.exc_type ===
          'DoesNotExistError'
          ? 'Document not found'
          : 'Error occurred'
      )

      errorMessage.value = __(
        err.messages?.[0] ||
          'An error occurred'
      )
    } else {
      errorTitle.value = ''
      errorMessage.value = ''
    }
  }
)


/* --------------------------------
 * CUSTOM SCRIPTS
 * -------------------------------- */

watch(
  () => document.doc,

  async (_doc) => {
    if (scripts.data?.length) {
      const s =
        await setupCustomizations(
          scripts.data,
          {
            doc: _doc,

            $dialog,
            $socket,

            router,
            toast,

            updateField,

            createToast:
              toast.create,

            deleteDoc:
              deleteLead,

            call,
          }
        )

      document._actions =
        s.actions || []

      document._statuses =
        s.statuses || []
    }
  },

  {
    once: true,
  }
)


/* --------------------------------
 * BREADCRUMBS
 * -------------------------------- */

const breadcrumbs = computed(() => {
  const items = [
    {
      label: __('Leads'),
      route: {
        name: 'Leads',
      },
    },
  ]

  if (
    route.query.view ||
    route.query.viewType
  ) {
    const view = getView(
      route.query.view,
      route.query.viewType,
      'DoubleT Lead'
    )

    if (view) {
      items.push({
        label: __(view.label),
        icon: view.icon,

        route: {
          name: 'Leads',

          params: {
            viewType:
              route.query.viewType,
          },

          query: {
            view:
              route.query.view,
          },
        },
      })
    }
  }

  items.push({
    label: title.value,

    route: {
      name: 'LeadDetail',

      params: {
        leadId:
          props.leadId,
      },
    },
  })

  return items
})


/* --------------------------------
 * TITLE
 * -------------------------------- */

const title = computed(() => {
  const firstName =
    doc.value?.first_name || ''

  const lastName =
    doc.value?.last_name || ''

  const fullName =
    [
      firstName,
      lastName,
    ]
      .filter(Boolean)
      .join(' ')
      .trim()

  if (fullName) {
    return fullName
  }

  const titleField =
    doctypeMeta.value
      ?.title_field

  if (
    titleField &&
    doc.value?.[titleField]
  ) {
    return doc.value[
      titleField
    ]
  }

  return props.leadId
})


/* --------------------------------
 * STATUS
 * -------------------------------- */

const DOUBLET_LEAD_STATUSES = [
  { name: 'NEW', color: 'text-blue-500' },
  { name: 'CONTACTED', color: 'text-cyan-500' },
  { name: 'NURTURE', color: 'text-orange-500' },
  { name: 'QUALIFIED', color: 'text-green-500' },
  { name: 'CONVERTED', color: 'text-green-600' },
  { name: 'UNQUALIFIED', color: 'text-gray-500' },
  { name: 'JUNK', color: 'text-red-500' },
]

function getDoubleTLeadStatus(status) {
  return (
    DOUBLET_LEAD_STATUSES.find((item) => item.name === status) ||
    { name: status || 'NEW', color: 'text-gray-500' }
  )
}

const statuses = computed(() =>
  DOUBLET_LEAD_STATUSES
    .filter((status) => status.name !== 'CONVERTED')
    .map((status) => ({
      label: __(status.name),
      value: status.name,
      onClick: () => triggerStatusChange(status.name),
    }))
)


/* --------------------------------
 * PAGE META
 * -------------------------------- */

usePageMeta(() => {
  return {
    title: title.value,
    icon: brand.favicon,
  }
})


/* --------------------------------
 * ACTIVITY TABS
 * -------------------------------- */

const tabs = computed(() => {
  const tabOptions = [
    {
      name: 'Activity',
      label: __('Activity'),
      icon: ActivityIcon,
    },

    {
      name: 'Emails',
      label: __('Emails'),
      icon: EmailIcon,
    },

    {
      name: 'Comments',
      label: __('Comments'),
      icon: CommentIcon,
    },

    {
      name: 'Data',
      label: __('Data'),
      icon: DetailsIcon,
    },

    {
      name: 'Calls',
      label: __('Calls'),
      icon: PhoneIcon,
    },

    {
      name: 'Zalo OA',
      label: __('Zalo OA'),
      icon: WhatsAppIcon,
    },

    {
      name: 'Tasks',
      label: __('Tasks'),
      icon: TaskIcon,
    },

    {
      name: 'Notes',
      label: __('Notes'),
      icon: NoteIcon,
    },

    {
      name: 'Attachments',
      label:
        __('Attachments'),
      icon:
        AttachmentIcon,
    },

    {
      name: 'Audit Log',
      label: __('Audit Log'),
      icon: DetailsIcon,
    },

    {
      name: 'WhatsApp',
      label: __('WhatsApp'),
      icon: WhatsAppIcon,

      condition: () =>
        whatsappEnabled.value,
    },
  ]

  return tabOptions.filter(
    (tab) =>
      tab.condition
        ? tab.condition()
        : true
  )
})


const {
  tabIndex,
  changeTabTo,
} = useActiveTabManager(
  tabs,
  'lastLeadTab'
)
const activeTabName = computed(() => {
  return (
    tabs.value?.[
      tabIndex.value
    ]?.name || ''
  )
})
async function onLeadDataSaved(data) {
  if (
    data &&
    document.doc
  ) {
    Object.assign(
      document.doc,
      data
    )
  }

  if (
    typeof document.reload ===
    'function'
  ) {
    await document.reload()
  }

  reload.value = true
  startSyncPolling()
}
/* --------------------------------
 * STATUS CHANGE
 * -------------------------------- */

async function triggerStatusChange(
  value
) {
  if (
    isConverted.value ||
    value === 'CONVERTED' ||
    value === doc.value?.status
  ) {
    return
  }

  const oldStatus = doc.value?.status

  try {
    await triggerOnChange(
      'status',
      value
    )

    document.save.submit(
      null,
      {
        onSuccess: () => {
          reload.value = true
        },

        onError: () => {
          if (document.doc) {
            document.doc.status =
              oldStatus
          }
        },
      }
    )
  } catch (e) {
    if (document.doc) {
      document.doc.status =
        oldStatus
    }

    toast.error(
      e?.message ||
        __(
          'Unable to update Lead status'
        )
    )
  }
}


/* --------------------------------
 * UPDATE FIELD
 * -------------------------------- */

function updateField(
  name,
  value
) {
  value =
    Array.isArray(name)
      ? ''
      : value

  const oldValues =
    Array.isArray(name)
      ? {}
      : doc.value[name]

  if (Array.isArray(name)) {
    name.forEach(
      (field) => {
        oldValues[field] =
          doc.value[field]

        doc.value[field] =
          value
      }
    )
  } else {
    doc.value[name] =
      value
  }

  document.save.submit(
    null,
    {
      onSuccess: () => {
        reload.value = true
      },

      onError: (err) => {
        if (
          Array.isArray(name)
        ) {
          name.forEach(
            (field) => {
              doc.value[field] =
                oldValues[field]
            }
          )
        } else {
          doc.value[name] =
            oldValues
        }

        toast.error(
          err.messages?.[0] ||
            __(
              'Error updating field'
            )
        )
      },
    }
  )
}


/* --------------------------------
 * DELETE LEAD
 * -------------------------------- */

function deleteLead() {
  showDeleteLinkedDocModal.value =
    true
}


/* --------------------------------
 * EMAIL
 * -------------------------------- */

function openEmailBox() {
  const currentTab =
    tabs.value[
      tabIndex.value
    ]

  if (
    ![
      'Emails',
      'Comments',
      'Activities',
    ].includes(
      currentTab.name
    )
  ) {
    activities.value
      ?.changeTabTo(
        'emails'
      )
  }

  nextTick(() => {
    if (
      activities.value
        ?.emailBox
    ) {
      activities.value
        .emailBox
        .show = true
    }
  })
}


/* --------------------------------
 * CONVERT
 * -------------------------------- */

function openConvertToDeal() {
  if (isConverted.value) {
    return
  }

  showConvertToDealModal.value =
    true
}


async function handleConverted(result) {
  showConvertToDealModal.value = false

  try {
    // -----------------------------------------
    // Reload Lead document từ DB
    // -----------------------------------------
    await document.reload()

    // -----------------------------------------
    // Reload activity/timeline
    // -----------------------------------------
    reload.value = true

    // -----------------------------------------
    // Reload assignees nếu cần
    // -----------------------------------------
    if (
      typeof assignees.reload === 'function'
    ) {
      assignees.reload()
    }

    // -----------------------------------------
    // Thông báo thành công
    // -----------------------------------------
    toast.success(
      result?.deal
        ? __('Lead converted and Deal created successfully')
        : __('Lead converted successfully')
    )

  } catch (e) {
    console.error(
      'Reload converted Lead failed:',
      e
    )

    // Fallback:
    // backend đã convert thành công nên cập nhật local
    // để UI vẫn phản ánh ngay.
    if (result) {
      document.doc.status =
        'CONVERTED'

      document.doc.converted_contact =
        result.contact || null

      document.doc.converted_company =
        result.company || null

      document.doc.converted_deal =
        result.deal || null
    }

    reload.value = true
  }
}

/* --------------------------------
 * STATUS LABEL
 * -------------------------------- */

function statusLabel(status) {
  return __(status)
}


/* --------------------------------
 * BEFORE STATUS CHANGE
 * -------------------------------- */

function beforeStatusChange(
  data
) {
  document.save.submit(
    null,
    {
      onSuccess: () =>
        reloadResources(
          data
        ),
    }
  )
}


/* --------------------------------
 * RELOAD RESOURCES
 * -------------------------------- */

function reloadResources(
  data
) {
  if (
    Object.hasOwn(
      data ?? {},
      'lead_owner'
    )
  ) {
    assignees.reload()
  }

  reload.value = true
  startSyncPolling()
}
</script>
