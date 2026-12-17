import { defineStore } from 'pinia'
import { call } from 'frappe-ui'
import { computed, ref } from 'vue'
import { filterNotificationItems } from '@/utils/notifications'

export const visible = ref(false)
export const items = ref([])
export const unreadNotificationsCount = ref(0)
export const loading = ref(false)
export const marking = ref(false)
export const error = ref('')
export const filterMode = ref('all')

let loadRequest = 0
let boundSocket = null

export const filteredNotifications = computed(() =>
  filterNotificationItems(items.value, filterMode.value),
)

export async function loadNotifications(limit = 30) {
  const req = ++loadRequest
  loading.value = true
  error.value = ''
  try {
    const res = await call('doublet_crm.api.notifications.get_notifications', { limit })
    if (req !== loadRequest) return
    items.value = Array.isArray(res?.items) ? res.items : []
    unreadNotificationsCount.value = Number(res?.unread_count || 0)
  } catch (err) {
    if (req !== loadRequest) return
    error.value = err?.messages?.[0] || 'Could not load notifications.'
  } finally {
    if (req === loadRequest) loading.value = false
  }
}

export const notificationsStore = defineStore('doublet-notifications', () => {
  function open() {
    visible.value = true
    loadNotifications()
  }

  function close() {
    visible.value = false
  }

  function toggle() {
    if (visible.value) close()
    else open()
  }

  async function markAsRead(name) {
    if (!name) return
    const target = items.value.find(row => row.name === name)
    if (target && !Number(target.read)) {
      target.read = 1
      unreadNotificationsCount.value = Math.max(0, unreadNotificationsCount.value - 1)
    }
    try {
      const res = await call('doublet_crm.api.notifications.mark_notification_read', { name })
      if (typeof res?.unread_count === 'number') {
        unreadNotificationsCount.value = res.unread_count
      }
    } catch {
      await loadNotifications()
    }
  }

  async function markAllAsRead() {
    if (marking.value || !unreadNotificationsCount.value) return
    marking.value = true
    try {
      await call('doublet_crm.api.notifications.mark_all_notifications_read')
      items.value = items.value.map(row => ({ ...row, read: 1 }))
      unreadNotificationsCount.value = 0
    } catch {
      await loadNotifications()
    } finally {
      marking.value = false
    }
  }

  function handleRealtime() {
    loadNotifications()
  }

  function bindSocket(socket) {
    if (!socket || boundSocket === socket) return
    unbindSocket()
    boundSocket = socket
    socket.on('notification', handleRealtime)
    socket.on('doublet_zalo_changed', handleRealtime)
  }

  function unbindSocket() {
    if (!boundSocket) return
    boundSocket.off('notification', handleRealtime)
    boundSocket.off('doublet_zalo_changed', handleRealtime)
    boundSocket = null
  }

  return {
    visible,
    items,
    filteredNotifications,
    unreadNotificationsCount,
    loading,
    marking,
    error,
    filterMode,
    load: loadNotifications,
    open,
    close,
    toggle,
    markAsRead,
    markAllAsRead,
    bindSocket,
    unbindSocket,
  }
})
