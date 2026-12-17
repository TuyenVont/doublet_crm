<template>
  <Teleport to="body">
    <div
      v-if="visible"
      class="fixed inset-0 z-50 flex justify-end"
      role="dialog"
      aria-modal="true"
      :aria-label="__('Notifications')"
    >
      <div
        class="fixed inset-0 z-40 bg-black/25"
        aria-hidden="true"
        @click="close"
      />
      <aside
        class="relative z-50 flex h-full w-full max-w-md flex-col border-l border-gray-200 bg-white shadow-xl"
        style="background-color: #ffffff;"
      >
        <header class="flex shrink-0 items-center justify-between gap-2 border-b border-gray-200 bg-white px-4 py-3">
          <div class="flex min-w-0 items-center gap-2">
            <h2 class="truncate text-base font-semibold text-ink-gray-9">{{ __('Notifications') }}</h2>
            <Badge v-if="unreadNotificationsCount" :label="unreadNotificationsCount" theme="blue" />
          </div>
          <div class="flex shrink-0 items-center gap-1">
            <Button
              size="sm"
              variant="ghost"
              icon="refresh-cw"
              :loading="loading"
              :aria-label="__('Refresh')"
              @click="load()"
            />
            <Button
              size="sm"
              variant="ghost"
              icon="x"
              :aria-label="__('Close')"
              @click="close"
            />
          </div>
        </header>

        <div class="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-gray-200 bg-white px-4 py-2.5">
          <div class="flex gap-1.5" role="group" :aria-label="__('Filter notifications')">
            <button
              type="button"
              class="min-h-[32px] rounded-md px-2.5 py-1 text-xs font-medium transition-colors"
              :class="filterMode === 'all' ? 'bg-gray-200 text-gray-900' : 'text-gray-600 hover:bg-gray-100'"
              :aria-pressed="filterMode === 'all'"
              @click="filterMode = 'all'"
            >
              {{ __('All') }}
            </button>
            <button
              type="button"
              class="min-h-[32px] rounded-md px-2.5 py-1 text-xs font-medium transition-colors"
              :class="filterMode === 'unread' ? 'bg-gray-200 text-gray-900' : 'text-gray-600 hover:bg-gray-100'"
              :aria-pressed="filterMode === 'unread'"
              @click="filterMode = 'unread'"
            >
              {{ __('Unread') }} ({{ unreadNotificationsCount }})
            </button>
          </div>
          <Button
            size="sm"
            variant="subtle"
            :disabled="!unreadNotificationsCount || marking"
            :loading="marking"
            :label="__('Mark all as read')"
            @click="markAllAsRead"
          />
        </div>

        <div class="min-h-0 flex-1 overflow-y-auto bg-white">
          <p v-if="loading && !items.length" class="p-6 text-center text-sm text-ink-gray-5" role="status">
            {{ __('Loading notifications…') }}
          </p>
          <div v-else-if="error" class="space-y-3 p-5 text-center">
            <p class="text-sm text-red-700" role="alert">{{ __(error) }}</p>
            <Button size="sm" :label="__('Retry')" @click="load()" />
          </div>
          <div v-else-if="!filteredNotifications.length" class="flex flex-col items-center justify-center gap-2 px-6 py-12 text-center">
            <NotificationsIcon class="h-12 w-12 text-ink-gray-3" />
            <p class="text-sm font-medium text-ink-gray-7">
              {{ filterMode === 'unread' ? __('No unread notifications.') : __('No notifications yet.') }}
            </p>
            <p class="text-xs text-ink-gray-5">
              {{ __('SLA alerts and activity reminders will appear here.') }}
            </p>
          </div>
          <ul v-else class="divide-y divide-gray-100 bg-white">
            <li v-for="item in filteredNotifications" :key="item.name">
              <button
                type="button"
                class="flex w-full items-start gap-3 px-4 py-3 text-left transition-colors hover:bg-gray-50 focus-visible:outline focus-visible:-outline-offset-2"
                :class="!item.read ? 'bg-blue-50/60' : 'bg-white'"
                @click="openNotification(item)"
              >
                <span
                  class="mt-1.5 h-2 w-2 shrink-0 rounded-full"
                  :class="!item.read ? 'bg-blue-600' : 'bg-transparent'"
                  aria-hidden="true"
                />
                <div class="min-w-0 flex-1 space-y-1">
                  <p class="break-words text-sm text-ink-gray-9" :class="!item.read ? 'font-semibold' : 'font-normal'">
                    {{ item.subject || __('Notification') }}
                  </p>
                  <p v-if="item.email_content" class="line-clamp-2 break-words text-xs text-ink-gray-6">
                    {{ item.email_content }}
                  </p>
                  <p class="flex flex-wrap items-center gap-2 text-xs text-ink-gray-5">
                    <span>{{ timeAgo(item.creation) }}</span>
                    <span v-if="item.document_type === 'DoubleT Conversation'" class="rounded bg-surface-gray-2 px-1.5 py-0.5 text-[11px] text-ink-gray-7">
                      {{ __('Zalo OA') }}
                    </span>
                    <span v-else-if="item.document_type === 'Communication'" class="rounded bg-surface-gray-2 px-1.5 py-0.5 text-[11px] text-ink-gray-7">
                      {{ __('Email') }}
                    </span>
                  </p>
                </div>
              </button>
            </li>
          </ul>
        </div>
      </aside>
    </div>
  </Teleport>
</template>

<script setup>
import { onBeforeUnmount, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Badge, Button } from 'frappe-ui'
import NotificationsIcon from '@/components/Icons/NotificationsIcon.vue'
import {
  error,
  filteredNotifications,
  filterMode,
  items,
  loading,
  marking,
  notificationsStore,
  unreadNotificationsCount,
  visible,
} from '@/stores/notifications'
import { isMobileView, mobileSidebarOpened } from '@/composables/settings'
import { resolveNotificationLocation } from '@/utils/notifications'
import { timeAgo } from '@/utils'

const router = useRouter()
const store = notificationsStore()
const { load, close, markAsRead, markAllAsRead } = store

async function openNotification(item) {
  await markAsRead(item.name)
  close()
  if (isMobileView.value) {
    mobileSidebarOpened.value = false
  }
  const target = resolveNotificationLocation(item)
  if (target) {
    router.push(target)
  }
}

function onKeydown(event) {
  if (event.key === 'Escape' && visible.value) {
    close()
  }
}

onMounted(() => {
  window.addEventListener('keydown', onKeydown)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
})
</script>
