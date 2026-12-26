<template>
  <div>
    <slot name="header" v-bind="{ opened, hide, open, close, toggle }">
      <div
        v-if="!hide"
        class="section-header flex items-center justify-between"
        :class="headerClass"
      >
        <div
          class="flex text-ink-gray-9 max-w-fit cursor-pointer items-center gap-2 text-base"
          :class="labelClass"
          @click="collapsible && toggle()"
        >
          <span
            v-if="collapsible && collapseIconPosition === 'left'"
            class="lucide-chevron-down h-4 w-4 shrink-0 transition-transform duration-200 ease-out"
            :class="{ 'rotate-180': opened }"
            aria-hidden="true"
          />
          <span>
            {{ __(label) || __('Untitled') }}
          </span>
          <Badge
            v-if="count"
            :label="count"
            :variant="countVariant"
            :theme="countTheme"
          />
          <span
            v-if="collapsible && collapseIconPosition === 'right'"
            class="lucide-chevron-down h-4 w-4 shrink-0 transition-transform duration-200 ease-out"
            :class="{ 'rotate-180': opened }"
            aria-hidden="true"
          />
        </div>
        <slot name="actions"></slot>
      </div>
    </slot>
    <div
      class="dt-collapse-wrapper grid transition-[grid-template-rows,opacity] duration-200 ease-out"
      :class="opened ? 'grid-rows-[1fr] opacity-100' : 'grid-rows-[0fr] opacity-0'"
      :aria-hidden="!opened"
    >
      <div class="dt-collapse-inner min-h-0 overflow-hidden">
        <div class="columns" v-bind="$attrs">
          <slot v-bind="{ opened, open, close, toggle }" />
        </div>
      </div>
    </div>
  </div>
</template>
<script setup>
import { Badge } from 'frappe-ui'
import { ref } from 'vue'

const props = defineProps({
  label: { type: String, default: '' },
  count: { type: [String, Number], default: '' },
  countVariant: { type: String, default: 'subtle' },
  countTheme: { type: String, default: 'gray' },
  hideLabel: { type: Boolean, default: false },
  opened: { type: Boolean, default: true },
  collapsible: { type: Boolean, default: true },
  collapseIconPosition: { type: String, default: 'left' },
  labelClass: { type: [String, Object, Array], default: '' },
  headerClass: { type: [String, Object, Array], default: '' },
})

const hide = ref(props.hideLabel)
const opened = ref(props.opened)

function toggle() {
  opened.value = !opened.value
}

function open() {
  opened.value = true
}

function close() {
  opened.value = false
}
</script>
<script>
export default {
  inheritAttrs: false,
}
</script>
