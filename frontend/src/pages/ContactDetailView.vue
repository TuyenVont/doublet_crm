<template>
  <div class="flex h-full flex-col overflow-hidden bg-surface-white">
    <LayoutHeader stack-on-mobile>
      <template #left-header>
        <div class="flex items-center gap-2">
          <Button variant="ghost" icon="chevron-left" :aria-label="__('Back')" :title="__('Back')" @click="router.push({ name: 'Contacts' })" />

          <div class="flex min-w-0 items-center gap-1 text-lg-medium text-ink-gray-9">
            <button class="shrink-0 text-ink-gray-6 hover:text-ink-gray-9" @click="router.push({ name: 'Contacts' })">
              {{ __('Contacts') }}
            </button>
            <span class="text-ink-gray-4">/</span>
            <span class="max-w-[420px] truncate">{{ isNew ? __('New Contact') : title }}</span>
            <span
              v-if="!isNew && returningBadge.show"
              class="ml-1.5 inline-flex shrink-0 items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-medium text-emerald-800"
              :title="returningBadge.tooltip"
              :aria-label="`${returningBadge.label} (${returningBadge.tooltip})`"
            >
              <FeatherIcon name="repeat" class="size-3 shrink-0" />
              <span>{{ returningBadge.label }}</span>
            </span>
          </div>
        </div>
      </template>

      <template #right-header>
        <div v-if="!isNew && contact" class="flex flex-wrap items-center justify-end gap-2">
          <ProfileExportMenu
            doctype="DoubleT Contact"
            :docname="contact.name"
          />
          <Button
            v-if="canCreateDeal"
            variant="solid"
            icon-left="plus"
            :label="__('Create Deal')"
            @click="createDeal"
          />
          <AssignTo
            v-if="canWrite"
            v-model="assignees"
            doctype="DoubleT Contact"
            :docname="contact.name"
          />
          <Button v-if="canDelete" variant="subtle" icon="trash-2" :label="__('Delete')" @click="remove" />
          <Button variant="subtle" icon="refresh-cw" :loading="loading" @click="reloadContact" />
        </div>
      </template>
    </LayoutHeader>

    <div v-if="loading && !contact" class="flex flex-1 items-center justify-center text-ink-gray-5">
      {{ isNew ? __('Checking Contact permissions...') : __('Loading Contact...') }}
    </div>

    <RecordLoadError
      v-else-if="loadError && !contact"
      :error="loadError"
      entity="Contact"
      list-route="Contacts"
      @retry="reloadContact"
    />

    <div v-else-if="isNew" class="flex min-h-0 flex-1 overflow-hidden">
      <DoubleTContactDataPanel
        :contact="null"
        :is-new="true"
        :can-write="canWrite"
        @saved="onCreated"
      />
    </div>

    <div v-else-if="contact" class="flex min-h-0 flex-1 flex-col overflow-hidden">
      <div
        v-if="contact.merged_into"
        class="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-amber-200 bg-amber-50 px-5 py-2.5 text-sm text-amber-900"
      >
        <span>
          {{ __('This record has been merged into {0}.', [contact.merged_into]) }}
        </span>
        <Button
          variant="outline"
          size="sm"
          icon-right="arrow-right"
          :label="__('Open Primary Record')"
          @click="router.push({ name: 'ContactDetail', params: { contactId: contact.merged_into } })"
        />
      </div>
      <div class="flex min-h-0 flex-1 overflow-hidden">
      <Tabs
        v-model="tabIndex"
        :tabs="tabs"
        class="flex flex-1 flex-col overflow-hidden [&_[role='tab']]:shrink-0 [&_[role='tab']]:px-0 [&_[role='tablist']]:min-h-[45px] [&_[role='tablist']]:gap-7.5 [&_[role='tablist']]:px-5 [&_[role='tabpanel']:not([hidden])]:flex [&_[role='tabpanel']:not([hidden])]:grow [&_[role='tabpanel']]:min-h-0"
      >
        <template #tab-panel>
          <CustomerHistoryOverview
            v-if="activeTabName === 'Overview'"
            doctype="DoubleT Contact"
            :docname="contactId"
            :can-create-deal="canCreateDeal"
            @create-deal="createDeal"
          />

          <CustomerTimelinePanel
            v-else-if="activeTabName === 'Timeline'"
            doctype="DoubleT Contact"
            :docname="contactId"
          />

          <RecordEmailInbox
            v-else-if="activeTabName === 'Emails'"
            doctype="DoubleT Contact"
            :docname="contactId"
          />

          <DoubleTContactDataPanel
            v-else-if="activeTabName === 'Data'"
            :contact="contact"
            :can-write="canWrite"
            @saved="onContactSaved"
          />

          <SharedNotes
            v-else-if="activeTabName === 'Notes'"
            reference-doctype="DoubleT Contact"
            :reference-name="contactId"
          />

          <RecordCallHistory
            v-else-if="activeTabName === 'Calls'"
            reference-doctype="DoubleT Contact"
            :reference-name="contactId"
          />

          <ZaloRecordChat
            v-else-if="activeTabName === 'Zalo OA'"
            reference-doctype="DoubleT Contact"
            :reference-name="contactId"
            :conversation-name="String(route.query.conversation || '')"
          />

          <ContactOrders
            v-else-if="activeTabName === 'Orders'"
            :contact="contactId"
          />

          <AuditLogPanel
            v-else-if="activeTabName === 'Audit Log'"
            doctype="DoubleT Contact"
            :docname="contactId"
          />

          <Activities
            v-else
            ref="activities"
            v-model:reload="reloadActivities"
            v-model:tabIndex="tabIndex"
            doctype="DoubleT Contact"
            :docname="contactId"
            :tabs="tabs"
          />
        </template>
      </Tabs>

      <Resizer side="right" class="hidden flex-col border-l lg:flex">
        <div
          class="flex h-[45px] shrink-0 items-center justify-between gap-2 border-b px-5 py-2.5 text-lg-medium text-ink-gray-9"
        >
          <span class="truncate">{{ title }}</span>
          <Button variant="ghost" icon="copy" :aria-label="__('Copy Contact ID')" :tooltip="__('Copy Contact ID')" @click="copyContactId" />
        </div>

        <div class="flex shrink-0 items-center gap-4 border-b p-5">
          <div class="flex size-12 shrink-0 items-center justify-center rounded-full bg-surface-gray-2 text-xl font-semibold text-ink-gray-7">
            {{ contactInitial }}
          </div>

          <div class="min-w-0 flex-1">
            <div class="truncate text-xl font-semibold text-ink-gray-9" :title="title">{{ title }}</div>
            <div v-if="contact.job_title || companyLabel" class="mt-1 flex min-w-0 items-center gap-1 text-sm text-ink-gray-5">
              <span v-if="contact.job_title" class="truncate">{{ contact.job_title }}</span>
              <span v-if="contact.job_title && companyLabel" class="shrink-0">·</span>
              <button
                v-if="companyLabel && contact.company"
                type="button"
                class="min-w-0 truncate text-left text-blue-600 hover:underline"
                @click="openCompany"
              >
                {{ companyLabel }}
              </button>
              <span v-else-if="companyLabel" class="truncate">{{ companyLabel }}</span>
            </div>
            <div class="mt-2 flex flex-wrap items-center gap-2 text-xs text-ink-gray-5">
              <span v-if="contact.email" class="rounded-full bg-surface-gray-2 px-2 py-1">{{ contact.email }}</span>
              <span v-if="contact.phone" class="rounded-full bg-surface-gray-2 px-2 py-1">{{ contact.phone }}</span>
            </div>
          </div>
        </div>

        <div class="min-h-0 flex-1 overflow-y-auto">
          <DoubleTContactInfoPanel :contact="contact" />
        </div>
      </Resizer>
      </div>
    </div>

    <DealCreateModal v-model="showCreateDeal" :contact-id="contactId" @created="onDealCreated" />
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Button, FeatherIcon, Tabs, call, toast } from 'frappe-ui'

import LayoutHeader from '@/components/LayoutHeader.vue'
import Activities from '@/components/Activities/Activities.vue'
import SharedNotes from '@/components/Notes/SharedNotes.vue'
import RecordCallHistory from '@/components/Calls/RecordCallHistory.vue'
import ZaloRecordChat from '@/components/Zalo/ZaloRecordChat.vue'
import Resizer from '@/components/Resizer.vue'
import AssignTo from '@/components/AssignTo.vue'
import DoubleTContactDataPanel from '@/components/Contact/DoubleTContactDataPanel.vue'
import DoubleTContactInfoPanel from '@/components/Contact/DoubleTContactInfoPanel.vue'
import ContactOrders from '@/components/Contact/ContactOrders.vue'
import RecordLoadError from '@/components/RecordLoadError.vue'
import CustomerHistoryOverview from '@/components/History/CustomerHistoryOverview.vue'
import CustomerTimelinePanel from '@/components/History/CustomerTimelinePanel.vue'
import RecordEmailInbox from '@/components/History/RecordEmailInbox.vue'
import DealCreateModal from '@/components/Modals/DealCreateModal.vue'
import ProfileExportMenu from '@/components/ProfileExportMenu.vue'
import AuditLogPanel from '@/components/AuditLogPanel.vue'

import ActivityIcon from '@/components/Icons/ActivityIcon.vue'
import EmailIcon from '@/components/Icons/EmailIcon.vue'
import CommentIcon from '@/components/Icons/CommentIcon.vue'
import DetailsIcon from '@/components/Icons/DetailsIcon.vue'
import PhoneIcon from '@/components/Icons/PhoneIcon.vue'
import TaskIcon from '@/components/Icons/TaskIcon.vue'
import NoteIcon from '@/components/Icons/NoteIcon.vue'
import AttachmentIcon from '@/components/Icons/AttachmentIcon.vue'
import WhatsAppIcon from '@/components/Icons/WhatsAppIcon.vue'
import { useActiveTabManager } from '@/composables/useActiveTabManager'
import {
  getCreatePermission,
  getDocumentMutationPermissions,
} from '@/utils/permissions'
import { buildReturningBadge } from '@/utils/returningCustomer'
import { appConfirm } from '@/composables/useAppDialog'

const route = useRoute()
const router = useRouter()

const contactId = computed(() => route.params.contactId || '')
const isNew = computed(() => route.name === 'ContactCreate' || !contactId.value)

const contact = ref(null)
const loading = ref(false)
const error = ref('')
const loadError = ref(null)
const reloadActivities = ref(false)
const activities = ref(null)
const assignees = ref([])
const companyLabel = ref('')
const canWrite = ref(false)
const canDelete = ref(false)
const canCreateDeal = ref(false)
const showCreateDeal = ref(false)
const returningStatus = ref(null)
const returningBadge = computed(() => buildReturningBadge(returningStatus.value, __))

const title = computed(() => {
  if (!contact.value) return __('Contact')
  return [contact.value.first_name, contact.value.last_name].filter(Boolean).join(' ') || contact.value.name
})

const contactInitial = computed(() => title.value?.trim()?.charAt(0)?.toUpperCase() || 'C')

const tabs = computed(() => [
  { name: 'Activity', label: __('Activity'), icon: ActivityIcon },
  { name: 'Overview', label: __('Overview'), icon: DetailsIcon },
  { name: 'Timeline', label: __('Timeline'), icon: ActivityIcon },
  { name: 'Emails', label: __('Emails'), icon: EmailIcon },
  { name: 'Comments', label: __('Comments'), icon: CommentIcon },
  { name: 'Data', label: __('Data'), icon: DetailsIcon },
  { name: 'Calls', label: __('Calls'), icon: PhoneIcon },
  { name: 'Orders', label: __('Orders'), icon: DetailsIcon },
  { name: 'Zalo OA', label: __('Zalo OA'), icon: WhatsAppIcon },
  { name: 'Tasks', label: __('Tasks'), icon: TaskIcon },
  { name: 'Notes', label: __('Notes'), icon: NoteIcon },
  { name: 'Attachments', label: __('Attachments'), icon: AttachmentIcon },
  { name: 'Audit Log', label: __('Audit Log'), icon: DetailsIcon },
])

const { tabIndex, changeTabTo } = useActiveTabManager(tabs, 'lastContactTab')
const activeTabName = computed(() => tabs.value?.[tabIndex.value]?.name || 'Activity')

function applyContactEntryTab() {
  const requestedTab = String(route.query.tab || '').toLowerCase()
  const context = String(route.query.from || route.query.context || '').toLowerCase()
  const hash = decodeURIComponent(route.hash || '').replace(/^#/, '').toLowerCase()
  const fromZalo = Boolean(route.query.conversation) || ['zalo', 'zalo-oa', 'inbox'].includes(context)
  const explicitTab = tabs.value.find(tab => tab.name.toLowerCase() === hash || tab.name.toLowerCase() === requestedTab)
  changeTabTo(explicitTab?.name || (['zalo', 'zalo-oa'].includes(requestedTab) || fromZalo ? 'Zalo OA' : 'Activity'))
}

function apiError(e) {
  return e?.messages?.join?.('; ') || e?._server_messages?.join?.('; ') || e?.message || __('Request failed')
}

function parseAssignees(value) {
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
  return names.map(name => ({ name, label: name }))
}

async function loadCompanyLabel() {
  companyLabel.value = ''
  if (!contact.value?.company) return
  try {
    const company = await call('frappe.client.get', {
      doctype: 'DoubleT Company',
      name: contact.value.company,
    })
    companyLabel.value = company?.company_name || company?.name || contact.value.company
  } catch {
    companyLabel.value = contact.value.company
  }
}


function openCompany() {
  if (!contact.value?.company) return
  router.push({ name: 'CompanyDetail', params: { companyId: contact.value.company } })
}

function createDeal() {
  if (!contact.value?.name) return
  showCreateDeal.value = true
}

function onDealCreated(deal) {
  reloadContact()
  if (deal?.name) {
    router.push({ name: 'DealDetail', params: { dealId: deal.name } })
  }
}

async function loadContact() {
  loading.value = true
  error.value = ''
  loadError.value = null
  canWrite.value = false
  canDelete.value = false
  returningStatus.value = null
  try {
    if (isNew.value) {
      const permission = await getCreatePermission(call, 'DoubleT Contact')
      if (permission.error) throw permission.error
      if (!permission.allowed) {
        throw new Error(__('You do not have permission to create Contacts.'))
      }
      canWrite.value = true
      return null
    }
    if (!contactId.value) return null

    const documentRequest = call('frappe.client.get', {
      doctype: 'DoubleT Contact',
      name: contactId.value,
    })
    const permissionRequest = getDocumentMutationPermissions(
      call,
      'DoubleT Contact',
      contactId.value,
    )
    const dealPermissionRequest = getCreatePermission(call, 'DoubleT Deal')
    const [result, permissions, dealPermission] = await Promise.all([
      documentRequest,
      permissionRequest,
      dealPermissionRequest,
    ])
    contact.value = result
    canWrite.value = permissions.write
    canDelete.value = permissions.delete
    canCreateDeal.value = dealPermission.allowed
    if (permissions.error) console.error('Load Contact permissions failed:', permissions.error)
    assignees.value = parseAssignees(result?._assign)
    await Promise.all([loadCompanyLabel(), loadReturningStatus(contactId.value)])
    return result
  } catch (e) {
    console.error('Load Contact failed:', e)
    error.value = apiError(e)
    loadError.value = e
    contact.value = null
    return null
  } finally {
    loading.value = false
  }
}

let returningRequestId = 0
async function loadReturningStatus(targetContactId) {
  const currentId = ++returningRequestId
  if (!targetContactId) {
    returningStatus.value = null
    return
  }
  try {
    const res = await call('doublet_crm.api.history.get_returning_customer_status', {
      contact: targetContactId,
    })
    if (currentId === returningRequestId && contactId.value === targetContactId) {
      returningStatus.value = res || null
    }
  } catch {
    if (currentId === returningRequestId) {
      returningStatus.value = null
    }
  }
}

async function reloadContact() {
  const result = await loadContact()
  if (result) reloadActivities.value = true
  return result
}

async function onCreated(result) {
  const name = result?.name
  if (!name) {
    toast.error(__('Contact was created but its ID could not be resolved.'))
    return
  }
  await router.replace({ name: 'ContactDetail', params: { contactId: name } })
}

async function onContactSaved(data) {
  if (data && contact.value) Object.assign(contact.value, data)
  await reloadContact()
}

async function remove() {
  if (!canDelete.value || !contact.value?.name) return
  const ok = await appConfirm(__('Delete this contact? This cannot be undone.'))
  if (!ok) return

  try {
    await call('frappe.client.delete', {
      doctype: 'DoubleT Contact',
      name: contact.value.name,
    })
    toast.success(__('Contact deleted'))
    await router.push({ name: 'Contacts' })
  } catch (e) {
    toast.error(apiError(e))
  }
}

async function copyContactId() {
  if (!contactId.value) return
  try {
    await navigator.clipboard.writeText(contactId.value)
    toast.success(__('Contact ID copied'))
  } catch {
    // Clipboard may be unavailable in some local environments.
  }
}

watch(
  [contactId, isNew],
  async () => {
    contact.value = null
    companyLabel.value = ''
    error.value = ''
    loadError.value = null
    applyContactEntryTab()
    await loadContact()
  },
  { immediate: true },
)

watch(
  () => route.query.tab,
  (tab) => {
    if (tab && !isNew.value) applyContactEntryTab()
  },
)
</script>
