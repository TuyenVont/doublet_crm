<template>
  <button
    type="button"
    class="dt-nav-item flex h-[30px] cursor-pointer items-center rounded-md text-ink-gray-8 duration-200 ease-out focus:outline-none focus:transition-none focus-visible:rounded-md focus-visible:ring-2 focus-visible:ring-[var(--dt-royal)] max-md:min-h-[44px]"
    :class="isActive ? 'dt-nav-item-active bg-surface-elevation-3 shadow-sm' : 'hover:bg-surface-gray-2'"
    :aria-current="isActive ? 'page' : undefined"
    @click="handleClick"
  >
    <div
      class="flex w-full items-center duration-200 ease-out"
      :class="isCollapsed ? 'justify-center p-1' : 'justify-between px-2 py-[6px]'"
    >
      <div class="flex min-w-0 items-center truncate">
        <Tooltip
          :text="label"
          placement="right"
          :disabled="!isCollapsed"
        >
          <slot name="icon">
            <Icon
              :icon="icon"
              class="flex size-4 shrink-0 items-center text-ink-gray-8"
            />
          </slot>
        </Tooltip>

        <Tooltip
          :text="label"
          placement="right"
          :disabled="isCollapsed"
          :hoverDelay="1.5"
        >
          <span
            class="flex-1 flex-shrink-0 truncate text-[13px] leading-[18px] duration-200 ease-out"
            :class="
              isCollapsed
                ? 'ml-0 w-0 overflow-hidden opacity-0'
                : 'ml-2 w-auto opacity-100'
            "
          >
            {{ label }}
          </span>
        </Tooltip>
      </div>

      <slot name="right" />
    </div>
  </button>
</template>

<script setup>
import Icon from '@/components/Icon.vue'
import { Tooltip } from 'frappe-ui'
import { computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import {
  isMobileView,
  mobileSidebarOpened,
} from '@/composables/settings'

const router = useRouter()
const route = useRoute()

const props = defineProps({
  icon: {
    type: [Object, String, Function],
    default: null,
  },
  label: {
    type: String,
    default: '',
  },
  to: {
    type: [Object, String],
    default: null,
  },
  isCollapsed: {
    type: Boolean,
    default: false,
  },
})

function handleClick() {
  if (!props.to) return

  if (typeof props.to === 'object') {
    router.push(props.to)
  } else {
    router.push({ name: props.to })
  }

  if (isMobileView.value) {
    mobileSidebarOpened.value = false
  }
}

const isActive = computed(() => {
  if (!props.to) return false

  if (route.query.view) {
    return route.query.view == props.to?.query?.view
  }

  const target = typeof props.to === 'object' ? props.to : { name: props.to }
  const targetRouteNames = new Set(
    router.resolve(target).matched.map((record) => record.name).filter(Boolean),
  )

  return route.matched.some((record) => targetRouteNames.has(record.name))
})
</script>
