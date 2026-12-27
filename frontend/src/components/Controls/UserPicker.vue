<template>
  <Popover v-model:show="open" class="inline-block w-full" placement="bottom-start">
    <template #target="{ togglePopover }">
      <button
        type="button"
        :disabled="disabled"
        :aria-label="ariaLabel || placeholder || __('Select user')"
        :class="[
          'dt-user-picker-trigger flex h-9 w-full min-w-0 items-center justify-between gap-2 rounded-lg border border-outline-gray-2 bg-surface-white px-2.5 text-left text-sm leading-normal transition-colors',
          disabled
            ? 'cursor-not-allowed opacity-60'
            : 'hover:border-[var(--dt-royal)] focus:border-[var(--dt-royal)] focus:outline-none focus:ring-2 focus:ring-[var(--dt-royal)]/20',
          customClass,
        ]"
        @click="() => !disabled && togglePopover()"
      >
        <span class="flex min-w-0 flex-1 items-center gap-2">
          <UserAvatar
            v-if="modelValue && modelValue !== '@me'"
            :user="modelValue"
            size="xs"
            class="shrink-0"
          />
          <span
            class="min-w-0 flex-1 truncate"
            :class="modelValue ? 'text-ink-gray-9 font-medium' : (allowAll ? 'text-ink-gray-8' : 'text-ink-gray-5')"
          >
            {{ selectedDisplayLabel }}
          </span>
        </span>
        <span class="flex shrink-0 items-center gap-1">
          <span
            v-if="modelValue && clearable && !disabled"
            role="button"
            tabindex="0"
            class="inline-flex h-4 w-4 items-center justify-center rounded text-ink-gray-5 hover:text-ink-gray-9"
            :aria-label="__('Clear Selection')"
            @click.stop="selectValue('')"
            @keydown.enter.stop.prevent="selectValue('')"
          >
            <FeatherIcon name="x" class="h-3.5 w-3.5" />
          </span>
          <span
            class="lucide-chevron-down h-4 w-4 text-ink-gray-5 transition-transform duration-150"
            :class="{ 'rotate-180': open }"
            aria-hidden="true"
          />
        </span>
      </button>
    </template>

    <template #body="{ close }">
      <div
        class="dt-user-picker-popover z-[60] mt-1 w-full min-w-[260px] max-w-[min(360px,calc(100vw-2rem))] rounded-xl border border-outline-gray-2 bg-surface-white p-2 text-sm shadow-md"
        @click.stop
      >
        <div class="mb-1.5">
          <input
            v-model="query"
            type="search"
            class="h-8 w-full rounded-lg border border-outline-gray-2 bg-surface-white px-2.5 text-sm text-ink-gray-9 placeholder:text-ink-gray-5 focus:border-[var(--dt-royal)] focus:outline-none focus:ring-2 focus:ring-[var(--dt-royal)]/20"
            :placeholder="__('Search')"
          />
        </div>

        <ul class="max-h-56 space-y-0.5 overflow-y-auto overflow-x-hidden">
          <li v-if="allowAll">
            <button
              type="button"
              class="flex w-full min-w-0 items-center justify-between gap-2 rounded-lg px-2.5 py-1.5 text-left text-sm transition-colors hover:bg-surface-gray-2"
              :class="!modelValue ? 'bg-surface-gray-1 font-semibold text-[var(--dt-navy)]' : 'text-ink-gray-8'"
              @click="selectValue('', close)"
            >
              <span class="truncate">{{ allLabel || __('All owners') }}</span>
              <span v-if="!modelValue" class="lucide-check h-4 w-4 shrink-0 text-[var(--dt-royal)]" aria-hidden="true" />
            </button>
          </li>

          <li v-for="item in filteredOptions" :key="item.value">
            <button
              type="button"
              class="flex w-full min-w-0 items-center gap-2 rounded-lg px-2 py-1.5 text-left transition-colors hover:bg-surface-gray-2"
              :class="modelValue === item.value ? 'bg-surface-gray-1 font-medium text-[var(--dt-navy)]' : 'text-ink-gray-8'"
              @click="selectValue(item.value, close)"
            >
              <UserAvatar :user="item.value" size="sm" class="shrink-0" />
              <span class="flex min-w-0 flex-1 flex-col">
                <span class="truncate text-sm font-medium text-ink-gray-9" :title="item.fullName">
                  {{ item.fullName }}
                </span>
                <span
                  v-if="item.subtitle"
                  class="truncate text-xs text-ink-gray-5"
                  :title="item.subtitle"
                >
                  {{ item.subtitle }}
                </span>
              </span>
              <span
                v-if="modelValue === item.value"
                class="lucide-check h-4 w-4 shrink-0 text-[var(--dt-royal)]"
                aria-hidden="true"
              />
            </button>
          </li>

          <li v-if="!filteredOptions.length" class="px-2.5 py-3 text-center text-xs text-ink-gray-5">
            {{ __('No results found') }}
          </li>
        </ul>

        <div v-if="modelValue && clearable && !allowAll" class="mt-1 border-t border-outline-gray-1 pt-1">
          <button
            type="button"
            class="flex w-full items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-left text-xs font-medium text-ink-gray-6 hover:bg-surface-gray-2 hover:text-ink-gray-9"
            @click="selectValue('', close)"
          >
            <FeatherIcon name="x" class="h-3.5 w-3.5" />
            <span>{{ __('Clear Selection') }}</span>
          </button>
        </div>
      </div>
    </template>
  </Popover>
</template>

<script setup>
import { computed, ref } from 'vue'
import { FeatherIcon, Popover } from 'frappe-ui'
import UserAvatar from '@/components/UserAvatar.vue'
import { usersStore } from '@/stores/users'

const props = defineProps({
  modelValue: { type: String, default: '' },
  options: { type: Array, default: null }, // Optional [{ value, label }] override (e.g. scoped report salespeople)
  allowAll: { type: Boolean, default: false },
  allLabel: { type: String, default: '' },
  placeholder: { type: String, default: '' },
  ariaLabel: { type: String, default: '' },
  disabled: { type: Boolean, default: false },
  clearable: { type: Boolean, default: true },
  customClass: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue', 'change'])
const { users, getUser } = usersStore()
const open = ref(false)
const query = ref('')

function resolveFullName(userId, rawLabel = '') {
  if (!userId) return ''
  const u = getUser(userId)
  const storeFull = u?.full_name && u.full_name !== userId ? u.full_name : ''
  if (storeFull) return storeFull
  if (rawLabel && !rawLabel.includes('@')) return rawLabel
  // Clean fallback if rawLabel is "Full Name (email)" or store has full_name === userId
  if (rawLabel && rawLabel.includes('(')) {
    return rawLabel.split('(')[0].trim() || rawLabel
  }
  return u?.full_name || rawLabel || userId
}

const normalizedOptions = computed(() => {
  if (Array.isArray(props.options)) {
    return props.options
      .filter((o) => o && o.value && o.value !== 'Guest')
      .map((o) => {
        const fullName = resolveFullName(o.value, o.label)
        const subtitle = o.value.includes('@') && o.value !== fullName ? o.value : ''
        return { value: o.value, fullName, subtitle }
      })
  }
  const crmUsers = users.data?.crmUsers || []
  const allUsers = users.data?.allUsers || []
  const src = crmUsers.length ? crmUsers : allUsers
  return src
    .filter((u) => u?.name && u.name !== 'Guest' && u.enabled !== 0)
    .map((u) => {
      const fullName = u.full_name || resolveFullName(u.name)
      const subtitle = u.name.includes('@') && u.name !== fullName ? u.name : ''
      return { value: u.name, fullName, subtitle }
    })
})

const filteredOptions = computed(() => {
  const q = query.value.trim().toLowerCase()
  if (!q) return normalizedOptions.value
  return normalizedOptions.value.filter(
    (o) => o.fullName.toLowerCase().includes(q) || o.value.toLowerCase().includes(q)
  )
})

const selectedDisplayLabel = computed(() => {
  if (!props.modelValue) {
    return props.allowAll ? (props.allLabel || __('All owners')) : (props.placeholder || __('Select user'))
  }
  const hit = normalizedOptions.value.find((o) => o.value === props.modelValue)
  if (hit) return hit.fullName
  return resolveFullName(props.modelValue)
})

function selectValue(val, close) {
  emit('update:modelValue', val)
  emit('change', val)
  query.value = ''
  if (typeof close === 'function') close()
  open.value = false
}
</script>
