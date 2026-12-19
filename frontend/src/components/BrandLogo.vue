<template>
  <div
    class="brand-logo dt-no-blink flex size-8 shrink-0 items-center justify-center overflow-hidden rounded-lg bg-white p-[3px] shadow-sm"
    style="background-color: #ffffff;"
    data-no-blink="true"
    data-brand-logo="true"
  >
    <img v-if="brand?.logo" :src="brand.logo" class="h-full w-full object-contain" alt="DoubleT CRM" />
    <CRMLogo v-else class="h-full w-full" />
  </div>
</template>

<script setup>
import CRMLogo from '@/components/Icons/CRMLogo.vue'

const brand = defineModel({ type: Object, default: () => ({}) })
</script>
