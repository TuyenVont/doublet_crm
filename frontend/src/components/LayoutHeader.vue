<template>
  <Teleport v-if="showHeader" to="#app-header">
    <slot>
      <header
        class="flex min-h-10.5 min-w-0 items-center justify-between py-[7px] sm:pl-5 pl-2"
        :class="{ 'h-auto flex-wrap gap-2 max-md:flex-col max-md:items-stretch': stackOnMobile }"
      >
        <div class="flex min-w-0 items-center gap-2">
          <slot name="left-header" />
        </div>
        <div class="flex items-center gap-2" :class="{ 'min-w-0 flex-wrap justify-end max-md:justify-start': stackOnMobile }">
          <slot name="right-header" class="flex items-center gap-2" />
        </div>
      </header>
    </slot>
  </Teleport>
</template>
<script setup>
import { ref, nextTick } from 'vue'

defineProps({ stackOnMobile: Boolean })

const showHeader = ref(false)

nextTick(() => {
  showHeader.value = true
})
</script>
