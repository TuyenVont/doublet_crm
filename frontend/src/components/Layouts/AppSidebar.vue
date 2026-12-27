<template>
  <div
    ref="sidebarRef"
    class="dt-sidebar relative flex h-full shrink-0 flex-col justify-between bg-surface-gray-1"
    :class="[
      isResizing ? 'transition-none' : 'transition-all duration-300 ease-in-out',
      isSidebarCollapsed ? 'w-12' : '',
    ]"
    :style="{ width: isSidebarCollapsed ? `${COLLAPSED_SIDEBAR_WIDTH}px` : `${sidebarWidth}px` }"
  >
    <div
      class="flex shrink-0 items-center gap-1 px-2 pt-2 pb-1.5"
      :class="isSidebarCollapsed ? 'flex-col justify-center gap-1.5' : 'flex-row'"
    >
      <div class="min-w-0" :class="isSidebarCollapsed ? 'flex justify-center' : 'flex-1'">
        <UserDropdown :isCollapsed="isSidebarCollapsed" />
      </div>
      <Tooltip
        :text="unreadNotificationsCount ? `${__('Notifications')} (${unreadNotificationsCount})` : __('Notifications')"
        placement="right"
      >
        <button
          id="notifications-btn"
          type="button"
          class="dt-sidebar-bell relative flex shrink-0 cursor-pointer items-center justify-center rounded-md transition-colors duration-150 focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--dt-royal)]"
          :class="[
            isSidebarCollapsed ? 'h-8 w-8' : 'h-9 w-9',
            notificationsVisible ? 'dt-sidebar-bell-active' : '',
          ]"
          :aria-label="__('Notifications')"
          :aria-expanded="notificationsVisible"
          @click="notifications.toggle()"
        >
          <NotificationsIcon class="h-4 w-4 shrink-0" />
          <span
            v-if="!isSidebarCollapsed && unreadNotificationsCount"
            class="dt-badge-lime absolute -top-0.5 -right-0.5 inline-flex min-w-[16px] items-center justify-center rounded-full px-1 text-[10px] font-bold leading-[15px] tabular-nums"
          >
            {{ unreadNotificationsCount > 99 ? '99+' : unreadNotificationsCount }}
          </span>
          <span
            v-else-if="unreadNotificationsCount"
            class="absolute right-1.5 top-1.5 z-20 h-[6px] w-[6px] rounded-full bg-surface-gray-9 ring-2 ring-[var(--dt-navy)]"
          />
        </button>
      </Tooltip>
    </div>

    <div class="dt-sidebar-scroll flex-1 overflow-y-auto pb-2">
      <template v-for="(group, groupIndex) in visibleGroups" :key="`${group.key}-${forceCompactRail}`">
        <div
          v-if="isSidebarCollapsed"
          class="dt-sidebar-divider mx-auto my-1.5 h-px w-6"
          aria-hidden="true"
        />
        <Section
          :label="__(group.label)"
          :opened="true"
        >
          <template #header="{ opened, hide, toggle }">
            <div v-if="!hide && !isSidebarCollapsed">
              <button
                type="button"
                class="dt-sidebar-group-header flex w-full cursor-pointer items-center gap-1.5 px-3.5 pt-[10px] pb-1 text-left text-[11px] font-semibold uppercase tracking-[0.04em] transition-colors duration-150"
                :aria-expanded="opened"
                @click="toggle()"
              >
                <span
                  class="lucide-chevron-down h-3.5 w-3.5 shrink-0 transition-transform duration-200 ease-out"
                  :class="{ 'rotate-180': opened }"
                  aria-hidden="true"
                />
                <span class="truncate">{{ __(group.label) }}</span>
              </button>
            </div>
            <span v-else class="sr-only" aria-hidden="true" />
          </template>
          <nav class="flex flex-col" :aria-label="__(group.label)">
            <SidebarLink
              v-for="link in group.items"
              :key="link.to"
              :icon="link.icon"
              :label="__(link.label)"
              :to="link.to"
              :isCollapsed="isSidebarCollapsed"
              class="mx-2 my-[1.5px]"
            />
          </nav>
        </Section>
      </template>
    </div>

    <div v-if="!forceCompactRail" class="dt-sidebar-footer m-2 flex flex-col gap-1 border-t border-[rgba(47,91,255,0.25)] pt-2">
      <SidebarLink
        :label="isSidebarCollapsed ? __('Expand') : __('Collapse')"
        :icon="CollapseSidebar"
        :isCollapsed="isSidebarCollapsed"
        class="mx-0 my-[1.5px]"
        @click="toggleCollapse"
      />
    </div>

    <div
      v-if="!forceCompactRail"
      role="separator"
      aria-orientation="vertical"
      aria-label="Resize sidebar"
      class="dt-sidebar-resizer group absolute inset-y-0 right-0 z-30 hidden w-[6px] translate-x-1/2 cursor-col-resize items-center justify-center lg:flex"
      @pointerdown="startResize"
      @dblclick="resetSidebarWidth"
    >
      <div
        class="h-8 w-[3px] rounded-full bg-transparent transition-colors group-hover:bg-[var(--dt-royal)]"
        :class="isResizing ? '!bg-[var(--dt-lime)]' : ''"
      />
    </div>
  </div>
</template>

<script setup>
import { computed, getCurrentInstance, onBeforeUnmount, onMounted, ref } from 'vue'
import { useMediaQuery } from '@vueuse/core'
import { useRoute } from 'vue-router'
import { Tooltip, call } from 'frappe-ui'
import {
  notificationsStore,
  unreadNotificationsCount,
  visible as notificationsVisible,
} from '@/stores/notifications'
import UserDropdown from '@/components/UserDropdown.vue'
import SidebarLink from '@/components/SidebarLink.vue'
import Section from '@/components/CollapsibleSection.vue'
import DashboardIcon from '@/components/Icons/DashboardIcon.vue'
import LeadsIcon from '@/components/Icons/LeadsIcon.vue'
import DealsIcon from '@/components/Icons/DealsIcon.vue'
import ContactsIcon from '@/components/Icons/ContactsIcon.vue'
import OrganizationsIcon from '@/components/Icons/OrganizationsIcon.vue'
import CalendarIcon from '@/components/Icons/CalendarIcon.vue'
import NoteIcon from '@/components/Icons/NoteIcon.vue'
import TaskIcon from '@/components/Icons/TaskIcon.vue'
import FileTextIcon from '@/components/Icons/FileTextIcon.vue'
import EmailTemplateIcon from '@/components/Icons/EmailTemplateIcon.vue'
import ListIcon from '@/components/Icons/ListIcon.vue'
import PhoneIcon from '@/components/Icons/PhoneIcon.vue'
import CollapseSidebar from '@/components/Icons/CollapseSidebar.vue'
import NotificationsIcon from '@/components/Icons/NotificationsIcon.vue'
import { REPORTS_HOME_ROUTE } from '@/utils/reports'
import {
  COLLAPSED_SIDEBAR_WIDTH,
  DEFAULT_SIDEBAR_WIDTH,
  clampSidebarWidth,
  loadSidebarWidth,
  saveSidebarWidth,
  shouldAutoCollapseSidebar,
} from '@/utils/sidebarWidth'

const route = useRoute()
const narrow = useMediaQuery('(max-width: 1023px)')
const isMobile = useMediaQuery('(max-width: 767px)')
const compactRoutes = new Set(['Inbox', 'Calls', 'Call Logs', 'LeadDetail'])
const forceCompactRail = computed(() => isMobile.value || (narrow.value && route.matched.some((record) => compactRoutes.has(record.name))))
const collapsedPreference = ref(localStorage.getItem('isSidebarCollapsed') === 'true')
const isSidebarCollapsed = computed(() => collapsedPreference.value || forceCompactRail.value)
const sidebarRef = ref(null)
const sidebarWidth = ref(loadSidebarWidth())
const isResizing = ref(false)
let activeResizeCleanup = null
const notifications = notificationsStore()
const socket = getCurrentInstance()?.appContext?.config?.globalProperties?.$socket

function toggleCollapse() {
  collapsedPreference.value = !collapsedPreference.value
  localStorage.setItem('isSidebarCollapsed', String(collapsedPreference.value))
}

function stopResize() {
  if (activeResizeCleanup) {
    activeResizeCleanup()
    activeResizeCleanup = null
  }
}

function startResize(event) {
  if (forceCompactRail.value || event.button !== 0) return
  event.preventDefault()
  stopResize()

  isResizing.value = true
  const prevUserSelect = document.body.style.userSelect
  const prevCursor = document.body.style.cursor
  document.body.style.userSelect = 'none'
  document.body.style.cursor = 'col-resize'

  const sidebarLeft = sidebarRef.value?.getBoundingClientRect?.().left ?? 0

  const onPointerMove = (moveEvent) => {
    const nextX = moveEvent.clientX - sidebarLeft
    if (shouldAutoCollapseSidebar(nextX)) {
      if (!collapsedPreference.value) {
        collapsedPreference.value = true
        localStorage.setItem('isSidebarCollapsed', 'true')
      }
      return
    }
    if (collapsedPreference.value) {
      collapsedPreference.value = false
      localStorage.setItem('isSidebarCollapsed', 'false')
    }
    sidebarWidth.value = clampSidebarWidth(nextX)
  }

  const onPointerUp = () => {
    stopResize()
    if (!collapsedPreference.value) {
      sidebarWidth.value = saveSidebarWidth(sidebarWidth.value)
    }
  }

  window.addEventListener('pointermove', onPointerMove)
  window.addEventListener('pointerup', onPointerUp)

  activeResizeCleanup = () => {
    window.removeEventListener('pointermove', onPointerMove)
    window.removeEventListener('pointerup', onPointerUp)
    isResizing.value = false
    document.body.style.userSelect = prevUserSelect
    document.body.style.cursor = prevCursor
  }
}

function resetSidebarWidth() {
  stopResize()
  collapsedPreference.value = false
  localStorage.setItem('isSidebarCollapsed', 'false')
  sidebarWidth.value = saveSidebarWidth(DEFAULT_SIDEBAR_WIDTH)
}

const canReadOrders = ref(false)
const canReadAppointments = ref(false)
const canReadCampaigns = ref(false)
const canManageIntegrations = ref(false)
const canManageCustomFields = ref(false)
const canViewTeamsSettings = ref(false)
onMounted(() => {
  notifications.load()
  notifications.bindSocket(socket)
  call('frappe.client.has_permission', { doctype: 'DoubleT Order', docname: '', perm_type: 'read' })
    .then((res) => { canReadOrders.value = Boolean(res?.has_permission) })
    .catch(() => { canReadOrders.value = false })
  call('frappe.client.has_permission', { doctype: 'DoubleT Appointment', docname: '', perm_type: 'read' })
    .then((res) => { canReadAppointments.value = Boolean(res?.has_permission) })
    .catch(() => { canReadAppointments.value = false })
  call('frappe.client.has_permission', { doctype: 'DoubleT Campaign', docname: '', perm_type: 'read' })
    .then((res) => { canReadCampaigns.value = Boolean(res?.has_permission) })
    .catch(() => { canReadCampaigns.value = false })
  call('frappe.client.has_permission', { doctype: 'DoubleT WooCommerce Connection', docname: '', perm_type: 'read' })
    .then((res) => { canManageIntegrations.value = Boolean(res?.has_permission) })
    .catch(() => { canManageIntegrations.value = false })
  call('doublet_crm.api.custom_fields.get_custom_fields_schema', { doctype: 'DoubleT Lead' })
    .then((res) => { canManageCustomFields.value = Boolean(res?.can_manage_schema) })
    .catch(() => { canManageCustomFields.value = false })
  call('doublet_crm.api.team_scope.get_my_team_scope')
    .then((res) => { canViewTeamsSettings.value = Boolean(res?.can_manage || res?.is_team_manager) })
    .catch(() => { canViewTeamsSettings.value = false })
})

onBeforeUnmount(() => {
  stopResize()
  notifications.unbindSocket()
})

const contactCenterLinks = [
  { label: 'Inbox', icon: 'inbox', to: 'Inbox' },
  { label: 'Message Templates', icon: EmailTemplateIcon, to: 'MessageTemplates' },
  { label: 'Calls', icon: PhoneIcon, to: 'Calls' },
  { label: 'Call Logs', icon: ListIcon, to: 'Call Logs' },
]

const navigationGroups = computed(() => [
  {
    key: 'overview',
    label: 'Overview',
    items: [
      { label: 'Dashboard', icon: DashboardIcon, to: 'Dashboard' },
      { label: 'Reports', icon: 'bar-chart-2', to: REPORTS_HOME_ROUTE },
      { label: 'Sales Targets', icon: 'crosshair', to: 'SalesTargets' },
    ],
  },
  {
    key: 'sales-crm',
    label: 'Sales & CRM',
    items: [
      { label: 'Leads', icon: LeadsIcon, to: 'Leads' },
      { label: 'Deals', icon: DealsIcon, to: 'Deals' },
      ...(canReadCampaigns.value ? [{ label: 'Campaigns', icon: 'volume-2', to: 'Campaigns' }] : []),
      { label: 'Contacts', icon: ContactsIcon, to: 'Contacts' },
      { label: 'Companies', icon: OrganizationsIcon, to: 'Companies' },
      ...(canReadAppointments.value ? [{ label: 'Appointments', icon: CalendarIcon, to: 'Appointments' }] : []),
      { label: 'Notes', icon: NoteIcon, to: 'Notes' },
      { label: 'Tasks', icon: TaskIcon, to: 'Tasks' },
    ],
  },
  {
    key: 'commerce',
    label: 'Commerce',
    items: [
      { label: 'Products', icon: 'box', to: 'Products' },
      { label: 'Price Lists', icon: 'tag', to: 'PriceLists' },
      { label: 'Quotations', icon: FileTextIcon, to: 'Quotations' },
      { label: 'Quotation Templates', icon: 'layers', to: 'QuotationTemplates' },
      ...(canReadOrders.value ? [{ label: 'Orders', icon: 'shopping-cart', to: 'Orders' }] : []),
    ],
  },
  {
    key: 'system',
    label: 'System',
    items: [
      { label: 'Data Hygiene', icon: 'shield', to: 'DataHygiene' },
      ...(canManageIntegrations.value ? [{ label: 'Integrations', icon: 'cpu', to: 'Integrations' }] : []),
      ...(canManageCustomFields.value ? [{ label: 'Custom Fields', icon: 'sliders', to: 'CustomFieldsSettings' }] : []),
      ...(canViewTeamsSettings.value ? [{ label: 'Teams & Regions', icon: 'users', to: 'TeamsSettings' }] : []),
    ],
  },
  {
    key: 'contact-center',
    label: 'Contact Center',
    items: contactCenterLinks,
  },
])

const visibleGroups = computed(() =>
  navigationGroups.value.filter((group) => group.items.length > 0),
)
</script>
