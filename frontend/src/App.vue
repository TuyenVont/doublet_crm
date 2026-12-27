<template>
  <FrappeUIProvider>
    <DesktopLayout>
      <router-view />
    </DesktopLayout>
    <DoubleTDialogHost />
  </FrappeUIProvider>
</template>

<script setup>
import { FrappeUIProvider, useTheme } from 'frappe-ui'
import DesktopLayout from '@/components/Layouts/DesktopLayout.vue'
import DoubleTDialogHost from '@/components/Common/DoubleTDialogHost.vue'

const { setTheme } = useTheme()
if (!localStorage.getItem('theme')) {
  setTheme('light')
}
</script>
