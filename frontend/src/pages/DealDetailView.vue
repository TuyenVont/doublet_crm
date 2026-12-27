<template>
  <div class="flex h-full flex-col overflow-hidden bg-surface-white">

    <!-- HEADER -->
    <LayoutHeader stack-on-mobile>
      <template #left-header>
        <div class="flex items-center gap-2">

          <Button
            variant="ghost"
            icon="chevron-left"
            :aria-label="__('Back')"
            :title="__('Back')"
            @click="router.push({ name: 'Deals' })"
          />

          <div
            class="flex min-w-0 items-center gap-1 text-lg-medium text-ink-gray-9"
          >
            <button
              class="shrink-0 text-ink-gray-6 hover:text-ink-gray-9"
              @click="router.push({ name: 'Deals' })"
            >
              {{ __('Deals') }}
            </button>

            <span class="text-ink-gray-4">
              /
            </span>

            <span class="max-w-[420px] truncate">
              {{ title }}
            </span>
          </div>
        </div>
      </template>

      <template #right-header>
        <div
          v-if="deal"
          class="flex flex-wrap items-center justify-end gap-2"
        >
          <!-- ASSIGN TO = COLLABORATORS -->
          <AssignTo
            v-model="assignees"
            doctype="DoubleT Deal"
            :docname="dealId"
          />

          <!-- PIPELINE BADGE & CHANGE PIPELINE -->
          <span
            v-if="currentPipelineLabel"
            class="inline-flex items-center rounded-full border border-outline-gray-2 bg-surface-gray-1 px-2.5 py-1 text-xs font-medium text-ink-gray-7"
          >
            {{ currentPipelineLabel }}
          </span>
          <Button
            v-if="pipelines.length > 1"
            variant="subtle"
            size="sm"
            :label="__('Change Pipeline')"
            @click="showChangePipelineModal = true"
          />

          <!-- STAGE STATUS (hide if duplicates selected stage name) -->
          <span
            v-if="deal.stage && currentStageType && currentStageType.toLowerCase() !== String(deal.stage).toLowerCase()"
            class="dt-badge inline-flex items-center rounded-full border px-2.5 py-1 text-xs font-semibold"
            :class="stageBadgeClass"
          >
            {{ __(currentStageType) }}
          </span>

          <!-- STAGE -->
          <select
            v-model="selectedStage"
            :disabled="
              stageSaving ||
              stagesLoading
            "
            class="dt-filter-select max-w-[190px] rounded-lg border border-outline-gray-2 bg-white py-1.5 text-sm"
            @change="changeStage"
          >
            <option
              v-for="stage in visibleStageOptions"
              :key="stage.name"
              :value="stage.name"
            >
              {{
                __(stage.stage_name ||
                stage.name)
              }}
            </option>
          </select>

          <Button
            v-if="canCreateOrder && currentStageType !== 'LOST'"
            variant="solid"
            size="sm"
            iconLeft="shopping-cart"
            :label="__('Create Order')"
            @click="createDirectOrder"
          />

          <Button
            variant="subtle"
            icon="refresh-cw"
            :loading="loading"
            @click="reloadDeal"
          />
        </div>
      </template>
    </LayoutHeader>

    <!-- LOADING -->
    <div
      v-if="loading && !deal"
      class="flex flex-1 items-center justify-center text-ink-gray-5"
    >
      {{ __('Loading Deal...') }}
    </div>

    <!-- ERROR -->
    <RecordLoadError
      v-else-if="loadError && !deal"
      :error="loadError"
      entity="Deal"
      list-route="Deals"
      @retry="reloadDeal"
    />

    <!-- SMART INSIGHTS ALERT BANNER -->
    <div
      v-if="deal && dealAlerts.length"
      role="status"
      class="shrink-0 border-b border-amber-300 bg-amber-50 px-4 py-2.5 text-xs text-amber-900 sm:px-5"
    >
      <div class="flex flex-wrap items-center gap-2 font-semibold">
        <span class="inline-flex shrink-0 whitespace-nowrap rounded-full bg-amber-200/80 px-2 py-0.5 text-[11px] font-semibold text-amber-900">
          {{ __('{0} alert reasons', [dealAlerts.length]) }}
        </span>
        <span>{{ __('Needs Attention') }}</span>
      </div>
      <ul class="mt-1.5 space-y-1">
        <li
          v-for="(item, idx) in dealAlerts"
          :key="`${item.type}-${item.source_id}-${idx}`"
          class="flex items-start gap-2"
        >
          <span
            class="mt-1 size-1.5 shrink-0 rounded-full"
            :class="item.severity === 'critical' ? 'bg-red-600' : 'bg-amber-600'"
            aria-hidden="true"
          />
          <span class="min-w-0 break-words">{{ item.reason }}</span>
        </li>
      </ul>
    </div>

    <!-- MAIN -->
    <div
      v-if="deal"
      class="flex min-h-0 flex-1 overflow-hidden"
    >

      <!-- MAIN CONTENT -->
      <Tabs
        v-model="tabIndex"
        :tabs="tabs"
        class="
          flex flex-1 flex-col overflow-hidden
          [&_[role='tab']]:shrink-0
          [&_[role='tab']]:px-0
          [&_[role='tablist']]:min-h-[45px]
          [&_[role='tablist']]:gap-7.5
          [&_[role='tablist']]:px-5
          [&_[role='tabpanel']:not([hidden])]:flex
          [&_[role='tabpanel']:not([hidden])]:grow
          [&_[role='tabpanel']]:min-h-0
        "
      >
        <template #tab-panel>

          <CustomerHistoryOverview
            v-if="activeTabName === 'Overview'"
            doctype="DoubleT Deal"
            :docname="dealId"
            :can-create-quotation="canCreateQuotation"
          />

          <CustomerTimelinePanel
            v-else-if="activeTabName === 'Timeline'"
            doctype="DoubleT Deal"
            :docname="dealId"
          />

          <DoubleTDealDataPanel
            v-else-if="activeTabName === 'Data'"
            :deal="deal"
            @saved="onDealSaved"
          />

          <SharedNotes
            v-else-if="activeTabName === 'Notes'"
            reference-doctype="DoubleT Deal"
            :reference-name="dealId"
          />

          <DealQuotations
            v-else-if="activeTabName === 'Quotations'"
            :deal-id="dealId"
          />

          <DealInterestedProducts
            v-else-if="activeTabName === 'Products'"
            :deal-id="dealId"
          />

          <RecordCallHistory
            v-else-if="activeTabName === 'Calls'"
            reference-doctype="DoubleT Deal"
            :reference-name="dealId"
          />

          <ZaloRecordChat
            v-else-if="activeTabName === 'Zalo OA'"
            reference-doctype="DoubleT Deal"
            :reference-name="dealId"
          />

          <RecordEmailInbox
            v-else-if="activeTabName === 'Emails'"
            doctype="DoubleT Deal"
            :docname="dealId"
          />

          <AuditLogPanel
            v-else-if="activeTabName === 'Audit Log'"
            doctype="DoubleT Deal"
            :docname="dealId"
          />

          <Activities
            v-else
            ref="activities"
            v-model:reload="reloadActivities"
            v-model:tabIndex="tabIndex"
            doctype="DoubleT Deal"
            :docname="dealId"
            :tabs="tabs"
          />

        </template>
      </Tabs>

      <!-- RIGHT SIDEBAR -->
      <Resizer
        side="right"
        class="hidden flex-col border-l lg:flex"
      >

        <!-- RECORD ID -->
        <div
          class="flex h-[45px] shrink-0 items-center justify-between gap-2 border-b px-5 py-2.5 text-lg-medium text-ink-gray-9"
        >
          <span class="truncate">{{ title }}</span>
          <Button variant="ghost" icon="copy" :aria-label="__('Copy Deal ID')" :tooltip="__('Copy Deal ID')" @click="copyDealId" />
        </div>

        <!-- PROFILE -->
        <div
          class="flex shrink-0 items-center gap-4 border-b p-5"
        >
          <div
            class="flex size-11 shrink-0 items-center justify-center rounded-full bg-surface-gray-2 text-lg font-semibold text-ink-gray-7"
          >
            {{ dealInitial }}
          </div>

          <div class="min-w-0 flex-1">
            <div
              class="truncate text-xl font-semibold text-ink-gray-9"
              :title="title"
            >
              {{ title }}
            </div>

            <div
              class="mt-1 flex flex-wrap items-center gap-2"
            >
              <span
                v-if="deal.stage"
                class="inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-semibold"
                :class="stageBadgeClass"
              >
                <span
                  class="size-1.5 rounded-full bg-current opacity-70"
                />

                {{ currentStageLabel }}
                ·
                {{ currentStageType }}
              </span>

              <span
                v-if="displayAmount !== '-'"
                class="text-sm font-medium text-ink-gray-7"
              >
                {{ displayAmount }}
              </span>
            </div>
          </div>
        </div>

        <!-- SIDEBAR CONTENT -->
        <div class="min-h-0 flex-1 overflow-y-auto">
          <DoubleTDealInfoPanel
            :deal="deal"
            :playbook-refresh-key="playbookRefreshKey"
            @saved="onDealSaved"
            @task-updated="onPlaybookTaskUpdated"
          />
        </div>

      </Resizer>
    </div>

    <StageRequiredFieldsModal
      v-model="showRequiredFieldsModal"
      :deal-name="dealId"
      :target-stage="requiredFieldsContext.targetStage"
      :target-stage-name="requiredFieldsContext.targetStageName"
      :missing-fields="requiredFieldsContext.missingFields"
      :show-open-deal-button="false"
      @saved="onRequiredFieldsSaved"
      @cancel="cancelRequiredFieldsStage"
    />

    <ChangePipelineModal
      v-model="showChangePipelineModal"
      :deal="deal"
      :pipelines="pipelines"
      @changed="onPipelineChanged"
    />

    <!-- LOST REASON MODAL -->
    <Teleport to="body">
      <div
        v-if="showLostModal"
        class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
        @click.self="cancelLostStage"
      >
        <div
          class="w-full max-w-md rounded-xl bg-white p-6 shadow-xl"
        >
          <div class="mb-4">
            <h2 class="text-lg font-semibold text-ink-gray-9">
              {{ __('Mark Deal as Lost') }}
            </h2>

            <p class="mt-1 text-sm text-ink-gray-5">
              {{
                __(
                  'Enter a reason before moving this Deal to a Lost stage.'
                )
              }}
            </p>
          </div>

          <label class="space-y-1">
            <span class="text-sm font-medium text-ink-gray-8">
              {{ __('Lost Reason') }} *
            </span>

            <textarea
              v-model="lostReason"
              rows="4"
              autofocus
              class="w-full resize-y rounded-lg border border-outline-gray-2 px-3 py-2 text-sm"
              :placeholder="__('Why was this Deal lost?')"
            />
          </label>

          <p
            v-if="lostError"
            class="mt-3 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-600"
          >
            {{ lostError }}
          </p>

          <div class="mt-5 flex justify-end gap-2">
            <Button
              :label="__('Cancel')"
              :disabled="stageSaving"
              @click="cancelLostStage"
            />

            <Button
              variant="solid"
              :label="
                stageSaving
                  ? __('Saving...')
                  : __('Mark Lost')
              "
              :disabled="stageSaving"
              @click="confirmLostStage"
            />
          </div>
        </div>
      </div>
    </Teleport>

  </div>
</template>

<script setup>
import {
  computed,
  ref,
  watch,
} from 'vue'

import {
  useRoute,
  useRouter,
} from 'vue-router'

import {
  Button,
  Tabs,
  call,
  toast,
} from 'frappe-ui'
import { appConfirm } from '@/composables/useAppDialog'

import LayoutHeader from '@/components/LayoutHeader.vue'
import StageRequiredFieldsModal from '@/components/Deal/StageRequiredFieldsModal.vue'
import ChangePipelineModal from '@/components/Deal/ChangePipelineModal.vue'
import { filterStagesByPipeline } from '@/utils/pipelines'
import Activities from '@/components/Activities/Activities.vue'
import SharedNotes from '@/components/Notes/SharedNotes.vue'
import ZaloRecordChat from '@/components/Zalo/ZaloRecordChat.vue'
import RecordLoadError from '@/components/RecordLoadError.vue'
import DealQuotations from '@/components/Deal/DealQuotations.vue'
import DealInterestedProducts from '@/components/Deal/DealInterestedProducts.vue'
import RecordCallHistory from '@/components/Calls/RecordCallHistory.vue'
import CustomerHistoryOverview from '@/components/History/CustomerHistoryOverview.vue'
import CustomerTimelinePanel from '@/components/History/CustomerTimelinePanel.vue'
import RecordEmailInbox from '@/components/History/RecordEmailInbox.vue'
import Resizer from '@/components/Resizer.vue'
import AssignTo from '@/components/AssignTo.vue'
import AuditLogPanel from '@/components/AuditLogPanel.vue'

import DoubleTDealDataPanel from '@/components/Deal/DoubleTDealDataPanel.vue'
import DoubleTDealInfoPanel from '@/components/Deal/DoubleTDealInfoPanel.vue'

import ActivityIcon from '@/components/Icons/ActivityIcon.vue'
import EmailIcon from '@/components/Icons/EmailIcon.vue'
import CommentIcon from '@/components/Icons/CommentIcon.vue'
import DetailsIcon from '@/components/Icons/DetailsIcon.vue'
import PhoneIcon from '@/components/Icons/PhoneIcon.vue'
import TaskIcon from '@/components/Icons/TaskIcon.vue'
import NoteIcon from '@/components/Icons/NoteIcon.vue'
import AttachmentIcon from '@/components/Icons/AttachmentIcon.vue'
import WhatsAppIcon from '@/components/Icons/WhatsAppIcon.vue'

import {
  formatCurrency,
  parseAssignees,
} from '@/utils'
import {
  useActiveTabManager,
} from '@/composables/useActiveTabManager'
import {
  getCreatePermission,
} from '@/utils/permissions'

const route = useRoute()
const router = useRouter()

const props = defineProps({
  dealId: {
    type: String,
    default: '',
  },
})

const dealId = computed(() => {
  return (
    props.dealId ||
    route.params.dealId ||
    ''
  )
})

const deal = ref(null)
const dealAlerts = ref([])

async function loadDealAlerts(id) {
  dealAlerts.value = []
  if (!id) return
  try {
    const res = await call('doublet_crm.smart_insights.get_smart_insights', { limit: 100 })
    if (dealId.value !== id) return
    const list = Array.isArray(res?.alerts) ? res.alerts : []
    dealAlerts.value = list.filter(
      (alert) => alert.source_id === id || alert.linked_deal === id,
    )
  } catch {
    dealAlerts.value = []
  }
}
const canCreateQuotation = ref(false)
const canCreateOrder = ref(false)

const loading = ref(false)
const error = ref('')
const loadError = ref(null)

const activities = ref(null)
const reloadActivities = ref(false)
const playbookRefreshKey = ref(0)

/*
 * AssignTo chỉ quản lý collaborators.
 * Primary Owner nằm ở deal_owner.
 */
const assignees = ref([])

function parseAssigneesFromJson(value) {
  if (!value) return []
  let names = value
  if (typeof value === 'string') {
    try {
      names = JSON.parse(value)
    } catch {
      names = []
    }
  }
  if (!Array.isArray(names)) return []
  return parseAssignees(names)
}

/* =====================================================
 * DEAL STAGE
 * ===================================================== */

const pipelines = ref([])
const showChangePipelineModal = ref(false)
const stageOptions = ref([])

const currentPipelineLabel = computed(() => {
  const pid = deal.value?.pipeline
  if (!pid) return ''
  const found = pipelines.value.find((p) => p.name === pid)
  return found?.pipeline_name || pid
})

const visibleStageOptions = computed(() =>
  filterStagesByPipeline(stageOptions.value, deal.value?.pipeline || '')
)
const stagesLoading = ref(false)
const stageSaving = ref(false)

const selectedStage = ref('')
const previousStage = ref('')

const pendingLostStage = ref('')

const showLostModal = ref(false)
const showRequiredFieldsModal = ref(false)
const requiredFieldsContext = ref({
  targetStage: '',
  targetStageName: '',
  missingFields: [],
})
const lostReason = ref('')
const lostError = ref('')

/* =====================================================
 * DISPLAY
 * ===================================================== */

const title = computed(() => {
  return (
    deal.value?.deal_title ||
    deal.value?.name ||
    dealId.value ||
    __('Deal')
  )
})

const dealInitial = computed(() => {
  const value =
    title.value
      ?.trim()
      ?.charAt(0)
      ?.toUpperCase()

  return value || 'D'
})

const displayAmount = computed(() => {
  const amount =
    deal.value?.amount

  if (
    amount === null ||
    amount === undefined ||
    amount === ''
  ) {
    return '-'
  }

  try {
    return formatCurrency(amount, deal.value?.currency)
  } catch {
    return String(amount)
  }
})

/* =====================================================
 * STAGE DISPLAY
 * ===================================================== */

const currentStage = computed(() => {
  return stageOptions.value.find(
    stage =>
      stage.name ===
      deal.value?.stage
  )
})

const currentStageLabel =
  computed(() => {
    return (
      currentStage.value?.stage_name ||
      deal.value?.stage ||
      __('No Stage')
    )
  })

const currentStageType =
  computed(() => {
    return (
      currentStage.value?.stage_type ||
      'OPEN'
    )
  })

const stageBadgeClass =
  computed(() => {
    if (
      currentStageType.value ===
      'WON'
    ) {
      return 'border-green-200 bg-green-50 text-green-700'
    }

    if (
      currentStageType.value ===
      'LOST'
    ) {
      return 'border-red-200 bg-red-50 text-red-700'
    }

    return 'border-blue-200 bg-blue-50 text-blue-700'
  })

/* =====================================================
 * TABS
 * ===================================================== */

const tabs = computed(() => {
  return [
    {
      name: 'Activity',
      label: __('Activity'),
      icon: ActivityIcon,
    },

    {
      name: 'Overview',
      label: __('Overview'),
      icon: DetailsIcon,
    },

    {
      name: 'Timeline',
      label: __('Timeline'),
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
      name: 'Products',
      label: __('Products'),
      icon: DetailsIcon,
    },

    {
      name: 'Quotations',
      label: __('Quotations'),
      icon: DetailsIcon,
    },

    {
      name: 'Attachments',
      label: __('Attachments'),
      icon: AttachmentIcon,
    },

    {
      name: 'Audit Log',
      label: __('Audit Log'),
      icon: DetailsIcon,
    },
  ]
})

const {
  tabIndex,
  changeTabTo,
} = useActiveTabManager(
  tabs,
  'lastDealTab'
)

const activeTabName =
  computed(() => {
    return (
      tabs.value?.[
        tabIndex.value
      ]?.name ||
      'Activity'
    )
  })

/* =====================================================
 * ERROR
 * ===================================================== */

function getApiError(e) {
  if (
    Array.isArray(
      e?._server_messages
    )
  ) {
    return e._server_messages.join(', ')
  }

  if (
    Array.isArray(
      e?.messages
    )
  ) {
    return e.messages.join(', ')
  }

  return (
    e?.message ||
    'Unknown server error'
  )
}

/* =====================================================
 * LOAD DEAL
 * ===================================================== */

async function loadDeal() {
  if (!dealId.value) {
    return null
  }

  loading.value = true
  error.value = ''
  loadError.value = null
  canCreateQuotation.value = false
  canCreateOrder.value = false

  try {
    const [result, quotationPerm, orderPerm] = await Promise.all([
      call(
        'frappe.client.get',
        {
          doctype:
            'DoubleT Deal',

          name:
            dealId.value,
        }
      ),
      getCreatePermission(call, 'DoubleT Quotation'),
      getCreatePermission(call, 'DoubleT Order'),
    ])

    deal.value = result
    canCreateQuotation.value = quotationPerm.allowed
    canCreateOrder.value = orderPerm.allowed
    assignees.value = parseAssigneesFromJson(
      result?._assign
    )

    selectedStage.value =
      result?.stage ||
      ''

    previousStage.value =
      result?.stage ||
      ''

    return result
  } catch (e) {
    console.error(
      'Load Deal failed:',
      e
    )

    error.value =
      getApiError(e)
    loadError.value = e

    deal.value = null

    return null
  } finally {
    loading.value = false
  }
}

/* =====================================================
 * LOAD STAGES
 * ===================================================== */

async function loadStages() {
  stagesLoading.value = true

  try {
    const [pRes, result] = await Promise.all([
      call('doublet_crm.api.pipelines.list_pipelines', { include_disabled: 0 }).catch(() => null),
      call(
        'frappe.client.get_list',
        {
          doctype:
            'DoubleT Deal Stage',

          fields: [
            'name',
            'stage_name',
            'pipeline',
            'stage_type',
            'sort_order',
            'enabled',
          ],

          filters: {
            enabled: 1,
          },

          order_by:
            'sort_order asc',

          limit_page_length:
            200,
        }
      ),
    ])

    pipelines.value = pRes?.pipelines || []
    stageOptions.value =
      Array.isArray(result)
        ? result
        : []
  } catch (e) {
    console.error(
      'Load Deal Stages failed:',
      e
    )

    toast.error(
      getApiError(e)
    )
  } finally {
    stagesLoading.value =
      false
  }
}

async function onPipelineChanged() {
  playbookRefreshKey.value += 1
  toast.success(__('Pipeline updated'))
  await reloadDeal()
}

function getStage(
  stageName
) {
  return stageOptions.value.find(
    item =>
      item.name ===
      stageName
  )
}

/* =====================================================
 * HEADER STAGE CHANGE
 * ===================================================== */

async function changeStage() {
  if (
    !deal.value?.name ||
    stageSaving.value
  ) {
    return
  }

  const nextStageName =
    selectedStage.value

  if (
    !nextStageName ||
    nextStageName ===
      deal.value.stage
  ) {
    return
  }

  const nextStage =
    getStage(
      nextStageName
    )

  if (!nextStage) {
    selectedStage.value =
      deal.value.stage

    return
  }

  try {
    const reqCheck = await call(
      'doublet_crm.api.stage_rules.check_deal_stage_requirements',
      {
        deal: deal.value.name,
        target_stage: nextStageName,
      }
    )
    if (reqCheck && !reqCheck.eligible) {
      requiredFieldsContext.value = {
        targetStage: nextStageName,
        targetStageName:
          reqCheck.target_stage_name ||
          nextStage.stage_name ||
          nextStageName,
        missingFields: reqCheck.missing_fields || [],
      }
      showRequiredFieldsModal.value = true
      return
    }
  } catch (e) {
    selectedStage.value = deal.value.stage
    error.value = getApiError(e)
    toast.error(error.value)
    return
  }

  /*
   * LOST
   */
  if (
    nextStage.stage_type ===
    'LOST'
  ) {
    pendingLostStage.value =
      nextStageName

    lostReason.value =
      deal.value.lost_reason ||
      ''

    lostError.value = ''

    showLostModal.value =
      true

    return
  }

  /*
   * WON
   */
  if (
    nextStage.stage_type ===
    'WON'
  ) {
    const confirmed =
      await appConfirm(
        __(
          'Mark this Deal as Won?'
        ),
        { theme: 'gray', confirmLabel: __('Confirm') }
      )

    if (!confirmed) {
      selectedStage.value =
        deal.value.stage

      return
    }
  }

  await saveStage(
    nextStageName,
    null
  )
}

async function onRequiredFieldsSaved() {
  showRequiredFieldsModal.value = false
  await reloadDeal()
  playbookRefreshKey.value += 1
  toast.success(__('Deal stage updated'))
}

function cancelRequiredFieldsStage() {
  showRequiredFieldsModal.value = false
  selectedStage.value = deal.value?.stage || previousStage.value || ''
}

/* =====================================================
 * SAVE STAGE
 * ===================================================== */

async function saveStage(
  stageName,
  reason = null
) {
  if (
    !deal.value?.name ||
    !stageName
  ) {
    return
  }

  stageSaving.value = true
  error.value = ''

  const oldStage =
    deal.value.stage

  try {
    const values = {
      stage:
        stageName,
    }

    const stage =
      getStage(
        stageName
      )

    if (
      stage?.stage_type ===
      'LOST'
    ) {
      values.lost_reason =
        reason
    }

    await call(
      'frappe.client.set_value',
      {
        doctype:
          'DoubleT Deal',

        name:
          deal.value.name,

        fieldname:
          values,
      }
    )

    await reloadDeal()
    playbookRefreshKey.value += 1

    toast.success(
      __('Deal stage updated')
    )
  } catch (e) {
    console.error(
      'Change Deal Stage failed:',
      e
    )

    selectedStage.value =
      oldStage

    error.value =
      getApiError(e)

    toast.error(
      error.value
    )
  } finally {
    stageSaving.value =
      false
  }
}

/* =====================================================
 * LOST STAGE
 * ===================================================== */

function cancelLostStage() {
  if (
    stageSaving.value
  ) {
    return
  }

  showLostModal.value =
    false

  lostReason.value = ''
  lostError.value = ''
  pendingLostStage.value = ''

  selectedStage.value =
    deal.value?.stage ||
    previousStage.value ||
    ''
}

async function confirmLostStage() {
  const reason =
    lostReason.value.trim()

  if (!reason) {
    lostError.value =
      __(
        'Lost Reason is required.'
      )

    return
  }

  if (
    !pendingLostStage.value
  ) {
    return
  }

  lostError.value = ''

  const targetStage =
    pendingLostStage.value

  await saveStage(
    targetStage,
    reason
  )

  if (
    deal.value?.stage ===
    targetStage
  ) {
    showLostModal.value =
      false

    lostReason.value = ''

    pendingLostStage.value =
      ''
  }
}

/* =====================================================
 * CHILD SAVED
 * ===================================================== */

async function onDealSaved(
  data
) {
  if (
    data &&
    deal.value
  ) {
    Object.assign(
      deal.value,
      data
    )
  }

  await reloadDeal()
  playbookRefreshKey.value += 1

  reloadActivities.value =
    true
}

function onPlaybookTaskUpdated() {
  reloadActivities.value = true
}

/* =====================================================
 * RELOAD
 * ===================================================== */

function createDirectOrder() {
  if (!dealId.value || !canCreateOrder.value || currentStageType.value === 'LOST') return
  router.push({ name: 'OrderCreate', query: { deal: dealId.value } })
}

async function reloadDeal() {
  const result =
    await loadDeal()

  if (result) {
    reloadActivities.value =
      true
  }

  return result
}

/* =====================================================
 * COPY ID
 * ===================================================== */

async function copyDealId() {
  if (!dealId.value) {
    return
  }

  try {
    await navigator.clipboard.writeText(
      dealId.value
    )

    toast.success(
      __('Deal ID copied')
    )
  } catch {
    // ignore clipboard failure
  }
}

/* =====================================================
 * ROUTE WATCH
 * ===================================================== */

watch(
  dealId,

  async newId => {
    if (!newId) {
      return
    }

    deal.value = null
    error.value = ''
    const requestedTab = String(
      route.query.tab || decodeURIComponent(route.hash || '').replace(/^#/, '')
    ).toLowerCase()
    changeTabTo(tabs.value.find(tab => tab.name.toLowerCase() === requestedTab)?.name || 'Activity')

    await Promise.all([
      loadStages(),
      loadDeal(),
    ])
    void loadDealAlerts(newId)
  },

  {
    immediate: true,
  }
)
</script>
