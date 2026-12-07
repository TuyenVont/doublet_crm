<template>
  <div class="flex h-full min-h-0 flex-col bg-surface-white">
    <nav class="flex shrink-0 gap-2 border-b border-outline-gray-2 px-4 py-2" :aria-label="__('Inbox channels')">
      <Button :variant="email ? 'ghost' : 'subtle'" :aria-pressed="!email" :label="__('Zalo OA')" @click="open('')" />
      <Button :variant="email ? 'subtle' : 'ghost'" :aria-pressed="email" :label="__('Email')" @click="open('email')" />
    </nav>
    <EmailInbox v-if="email" class="min-h-0 flex-1" />
    <ZaloInbox v-else class="min-h-0 flex-1" />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Button } from 'frappe-ui'
import EmailInbox from '@/components/Email/EmailInbox.vue'
import ZaloInbox from '@/pages/ZaloInbox.vue'

const route = useRoute()
const router = useRouter()
const email = computed(() => route.query.channel === 'email')

function open(channel) {
  if (email.value === Boolean(channel)) return
  const query = { ...route.query }
  delete query.thread
  if (channel) query.channel = channel
  else delete query.channel
  router.push({ name: 'Inbox', query })
}
</script>
