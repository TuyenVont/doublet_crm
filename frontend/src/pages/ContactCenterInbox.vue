<template>
  <div class="flex h-full min-h-0 flex-col bg-surface-white">
    <nav class="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-outline-gray-2 px-4 py-2" :aria-label="__('Inbox channels')">
      <div class="flex gap-2">
        <Button :variant="email ? 'ghost' : 'subtle'" :aria-pressed="!email" :label="__('Zalo OA')" @click="open('')" />
        <Button :variant="email ? 'subtle' : 'ghost'" :aria-pressed="email" :label="__('Email')" @click="open('email')" />
      </div>
      <div class="flex flex-wrap items-center gap-1.5">
        <RouterLink :to="{ name: 'MessageTemplates', query: email ? {} : { tab: 'quick-replies' } }">
          <Button variant="ghost" size="sm" icon-left="file-text" :label="__('Templates')" />
        </RouterLink>
        <Button variant="ghost" size="sm" icon-left="sliders" :label="__('Queue & SLA')" @click="settingsOpen = true" />
      </div>
    </nav>
    <EmailInbox v-if="email" :key="`email-${settingsKey}`" class="min-h-0 flex-1" />
    <ZaloInbox v-else :key="`zalo-${settingsKey}`" class="min-h-0 flex-1" />
    <ContactCenterSettingsDialog v-model="settingsOpen" @saved="settingsKey++" />
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { Button } from 'frappe-ui'
import ContactCenterSettingsDialog from '@/components/ContactCenter/ContactCenterSettingsDialog.vue'
import EmailInbox from '@/components/Email/EmailInbox.vue'
import ZaloInbox from '@/pages/ZaloInbox.vue'

const route = useRoute()
const router = useRouter()
const email = computed(() => route.query.channel === 'email')
const settingsOpen = ref(false)
const settingsKey = ref(0)

function open(channel) {
  if (email.value === Boolean(channel)) return
  const query = { ...route.query }
  delete query.thread
  if (channel) query.channel = channel
  else delete query.channel
  router.push({ name: 'Inbox', query })
}
</script>
