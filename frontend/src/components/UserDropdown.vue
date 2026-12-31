<template>
  <Dropdown :options="dropdownItems" v-bind="$attrs">
    <template #default="{ open }">
      <button
        class="dt-no-blink flex h-12 items-center rounded-md py-2 duration-300 ease-in-out"
        data-no-blink="true"
        :class="
          isCollapsed
            ? 'w-auto px-0'
            : open
              ? 'w-full px-2 bg-surface-base shadow-sm'
              : 'w-full px-2 hover:bg-surface-gray-3'
        "
      >
        <BrandLogo class="size-8 shrink-0 rounded" />
        <div
          class="flex flex-1 flex-col text-left duration-300 ease-in-out truncate"
          :class="
            isCollapsed
              ? 'ml-0 w-0 overflow-hidden opacity-0'
              : 'ml-2 w-auto opacity-100'
          "
        >
          <div class="text-base-medium leading-none text-ink-gray-9 truncate font-semibold">
            {{ brandName }}
          </div>
          <div class="mt-1 text-xs leading-none text-ink-gray-6 truncate">
            {{ userFullName }}
          </div>
        </div>
        <div
          class="duration-300 ease-in-out"
          :class="
            isCollapsed
              ? 'ml-0 w-0 overflow-hidden opacity-0'
              : 'ml-2 w-auto opacity-100'
          "
        >
          <span
            class="lucide-chevron-down size-4 text-ink-gray-5"
            aria-hidden="true"
          />
        </div>
      </button>
    </template>
  </Dropdown>
</template>

<script setup>
import BrandLogo from '@/components/BrandLogo.vue'
import { useDatePreferences } from '@/composables/useDatePreferences'
import { sessionStore } from '@/stores/session'
import { usersStore } from '@/stores/users'
import { currentUserDisplayName } from '@/utils/userDisplay'
import { Dropdown, call, toast } from 'frappe-ui'
import { computed, ref } from 'vue'

defineProps({
  isCollapsed: { type: Boolean, default: false },
})

const session = sessionStore()
const { getUser } = usersStore()
const { dateFormat, timeFormat, setDateFormat, setTimeFormat } = useDatePreferences()
const switchingLanguage = ref(false)

const currentLanguage = computed(() => {
  const lang = typeof window !== 'undefined' ? String(window.lang || 'en').toLowerCase() : 'en'
  return lang.startsWith('vi') ? 'vi' : 'en'
})

async function switchLanguage() {
  if (switchingLanguage.value || !session.user) return
  const nextLang = currentLanguage.value === 'vi' ? 'en' : 'vi'
  switchingLanguage.value = true
  try {
    await call('frappe.client.set_value', {
      doctype: 'User',
      name: session.user,
      fieldname: 'language',
      value: nextLang,
    })
    window.location.reload()
  } catch (error) {
    switchingLanguage.value = false
    toast.error(error?.messages?.[0] || error?.message || __('Unable to switch language.'))
  }
}

const brandName = computed(() => 'DoubleT CRM')
const userFullName = computed(() =>
  currentUserDisplayName(session.user, getUser, __('Not signed in')),
)

const dropdownItems = computed(() => [
  {
    group: 'Actions',
    hideLabel: true,
    items: [
      {
        label: __('Frappe Desk'),
        icon: 'external-link',
        onClick: () => window.open('/app', '_blank'),
      },
      {
        label:
          currentLanguage.value === 'vi'
            ? __('Language: English')
            : __('Language: Tiếng Việt'),
        icon: 'globe',
        onClick: switchLanguage,
      },
      {
        label: `${__('Date Format')}: ${dateFormat.value} (${timeFormat.value})`,
        icon: 'calendar',
        onClick: () => {
          const order = ['DD/MM/YYYY', 'YYYY-MM-DD', 'MM/DD/YYYY']
          const next = order[(order.indexOf(dateFormat.value) + 1) % order.length]
          setDateFormat(next)
          setTimeFormat(timeFormat.value === '24h' ? '12h' : '24h')
        },
      },
      {
        label: __('Switch Theme'),
        icon: 'sun',
        onClick: () => {
          const current = localStorage.getItem('theme') || 'light'
          const next = current === 'dark' ? 'light' : 'dark'
          localStorage.setItem('theme', next)
          document.documentElement.setAttribute('data-theme', next)
        },
      },
      {
        label: __('Log out'),
        icon: 'log-out',
        onClick: () => {
          window.location.href = '/api/method/logout'
        },
      },
    ],
  },
])
</script>
