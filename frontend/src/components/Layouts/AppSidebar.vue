<template>
  <div
    ref="sidebarRef"
    class="relative flex h-full shrink-0 flex-col justify-between bg-surface-gray-1"
    :class="[
      isResizing ? 'transition-none' : 'transition-all duration-300 ease-in-out',
      isSidebarCollapsed ? 'w-12' : '',
    ]"
    :style="{ width: isSidebarCollapsed ? `${COLLAPSED_SIDEBAR_WIDTH}px` : `${sidebarWidth}px` }"
  >
    <div class="p-2">
      <UserDropdown :isCollapsed="isSidebarCollapsed" />
    </div>

    <div class="flex-1 overflow-y-auto">
      <div class="flex flex-col">
        <SidebarLink
          id="notifications-btn"
          :label="__('Notifications')"
          :icon="NotificationsIcon"
          :isCollapsed="isSidebarCollapsed"
          :aria-expanded="notificationsVisible"
          class="relative mx-2 my-[1.5px]"
          @click="notifications.toggle()"
        >
          <template #right>
            <Badge
              v-if="!isSidebarCollapsed && unreadNotificationsCount"
              :label="unreadNotificationsCount"
              variant="subtle"
            />
            <div
              v-else-if="unreadNotificationsCount"
              class="absolute -left-1.5 top-1 z-20 h-[5px] w-[5px] translate-x-6 translate-y-1 rounded-full bg-surface-gray-9 ring-1 ring-white"
            />
          </template>
        </SidebarLink>
      </div>

      <div class="mx-2 my-1.5" />
      <Section
        :label="__('All Views')"
        :hideLabel="false"
        :opened="true"
      >
        <template #header="{ opened, hide, toggle }">
          <div
            v-if="!hide"
            class="flex items-center cursor-pointer gap-1.5 text-base text-ink-gray-5 transition-all duration-300 ease-in-out"
            :class="
              isSidebarCollapsed
                ? 'h-0 overflow-hidden opacity-0'
                : 'px-4 pt-[11px] pb-2.5 w-auto opacity-100'
            "
            @click="toggle()"
          >
            <span
              class="lucide-chevron-right h-4 text-ink-gray-9 transition-all duration-300 ease-in-out"
              :class="{ 'rotate-90': opened }"
              aria-hidden="true"
            />
            <span>{{ __('All Views') }}</span>
          </div>
        </template>
        <nav class="flex flex-col">
          <SidebarLink
            v-for="link in links"
            :key="link.label"
            :icon="link.icon"
            :label="__(link.label)"
            :to="link.to"
            :isCollapsed="isSidebarCollapsed"
            class="mx-2 my-[1.5px]"
          />
        </nav>
      </Section>
      <Section
        :key="forceCompactRail"
        :label="__('Contact Center')"
        :header-class="isSidebarCollapsed ? 'hidden' : 'px-4 pt-[11px] pb-2.5'"
        label-class="!text-ink-gray-5"
      >
        <nav class="flex flex-col" :aria-label="__('Contact Center')">
          <SidebarLink
            v-for="link in contactCenterLinks"
            :key="link.to"
            :icon="link.icon"
            :label="__(link.label)"
            :to="link.to"
            :isCollapsed="isSidebarCollapsed"
            class="mx-2 my-[1.5px]"
          />
        </nav>
      </Section>
    </div>

    <div v-if="!forceCompactRail" class="m-2 flex flex-col gap-1">
      <SidebarLink
        :label="isSidebarCollapsed ? __('Expand') : __('Collapse')"
        :icon="CollapseSidebar"
        :isCollapsed="isSidebarCollapsed"
        class="mx-2 my-[1.5px]"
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
        class="h-8 w-[3px] rounded-full bg-transparent transition-colors group-hover:bg-[#2F5BFF]"
        :class="isResizing ? '!bg-[#D4F53C]' : ''"
      />
    </div>
  </div>
</template>

<script setup>
import { computed, getCurrentInstance, onBeforeUnmount, onMounted, ref } from 'vue'
import { useMediaQuery } from '@vueuse/core'
import { useRoute } from 'vue-router'
import { Badge, call } from 'frappe-ui'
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
import NoteIcon from '@/components/Icons/NoteIcon.vue'
import TaskIcon from '@/components/Icons/TaskIcon.vue'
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
const compactRoutes = new Set(['Inbox', 'Calls', 'Call Logs', 'LeadDetail'])
const forceCompactRail = computed(() => narrow.value && route.matched.some((record) => compactRoutes.has(record.name)))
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

const canReadOrders = ref(true)
const canReadAppointments = ref(true)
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

const links = computed(() => [
  { label: 'Dashboard', icon: DashboardIcon, to: 'Dashboard' },
  { label: 'Reports', icon: 'bar-chart-2', to: REPORTS_HOME_ROUTE },
  { label: 'Sales Targets', icon: 'crosshair', to: 'SalesTargets' },
  { label: 'Leads', icon: LeadsIcon, to: 'Leads' },
  { label: 'Deals', icon: DealsIcon, to: 'Deals' },
  ...(canReadCampaigns.value ? [{ label: 'Campaigns', icon: 'target', to: 'Campaigns' }] : []),
  { label: 'Contacts', icon: ContactsIcon, to: 'Contacts' },
  { label: 'Companies', icon: OrganizationsIcon, to: 'Companies' },
  { label: 'Data Hygiene', icon: 'shield-check', to: 'DataHygiene' },
  { label: 'Products', icon: 'package', to: 'Products' },
  { label: 'Price Lists', icon: 'tags', to: 'PriceLists' },
  { label: 'Quotations', icon: 'file-text', to: 'Quotations' },
  { label: 'Quotation Templates', icon: 'layers', to: 'QuotationTemplates' },
  ...(canReadOrders.value ? [{ label: 'Orders', icon: 'shopping-cart', to: 'Orders' }] : []),
  ...(canReadAppointments.value ? [{ label: 'Appointments', icon: 'calendar', to: 'Appointments' }] : []),
  { label: 'Notes', icon: NoteIcon, to: 'Notes' },
  { label: 'Tasks', icon: TaskIcon, to: 'Tasks' },
  ...(canManageIntegrations.value ? [{ label: 'Integrations', icon: 'plug', to: 'Integrations' }] : []),
  ...(canManageCustomFields.value ? [{ label: 'Custom Fields', icon: 'sliders', to: 'CustomFieldsSettings' }] : []),
  ...(canViewTeamsSettings.value ? [{ label: 'Teams & Regions', icon: 'users', to: 'TeamsSettings' }] : []),
])

const contactCenterLinks = [
  { label: 'Inbox', icon: 'inbox', to: 'Inbox' },
  { label: 'Templates', icon: 'file-text', to: 'MessageTemplates' },
  { label: 'Calls', icon: PhoneIcon, to: 'Calls' },
  { label: 'Call Logs', icon: 'list', to: 'Call Logs' },
]
</script>
