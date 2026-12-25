<template>
  <RecordLoadError
    v-if="loadError"
    :error="loadError"
    entity="Integrations"
    list-route="Dashboard"
    @retry="loadProviders"
  />
  <div v-else class="mx-auto flex w-full min-w-0 max-w-6xl flex-col gap-5 p-4 sm:p-6">
    <div>
      <h1 class="text-xl font-semibold text-ink-gray-9">{{ __('Integrations') }}</h1>
      <p class="mt-1 text-sm text-ink-gray-6">
        {{ __('Configure optional providers without changing CRM core behavior.') }}
      </p>
    </div>

    <div v-if="loading" class="rounded-lg border border-outline-gray-2 bg-surface-white p-6 text-sm text-ink-gray-6">
      {{ __('Loading integrations…') }}
    </div>
    <div v-else class="grid grid-cols-1 gap-4 md:grid-cols-3">
      <IntegrationProviderCard
        v-for="provider in providers"
        :key="provider.key"
        :provider="provider"
        @configure="router.push(provider.route)"
      />
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { call } from 'frappe-ui'
import RecordLoadError from '@/components/RecordLoadError.vue'
import IntegrationProviderCard from '@/components/Integrations/IntegrationProviderCard.vue'
import {
  INTEGRATION_PROVIDERS,
  n8nProviderStatus,
  webhooksProviderStatus,
  wooCommerceProviderStatus,
} from '@/utils/integrations'

const router = useRouter()
const connections = ref([])
const n8nSettings = ref(null)
const webhooks = ref([])
const loading = ref(true)
const loadError = ref(null)

const providers = computed(() =>
  INTEGRATION_PROVIDERS.map((provider) => {
    if (provider.key === 'woocommerce') {
      return { ...provider, status: wooCommerceProviderStatus(connections.value) }
    }
    if (provider.key === 'n8n') {
      return { ...provider, status: n8nProviderStatus(n8nSettings.value) }
    }
    if (provider.key === 'webhooks') {
      return { ...provider, status: webhooksProviderStatus(webhooks.value) }
    }
    return { ...provider, status: { label: 'Planned', theme: 'gray' } }
  })
)

async function loadProviders() {
  loading.value = true
  loadError.value = null
  try {
    const [wooConnections, n8nConfig, webhookList] = await Promise.all([
      call('doublet_crm.woocommerce.list_connections'),
      call('doublet_crm.api.n8n.get_settings'),
      call('doublet_crm.api.webhooks.list_webhooks'),
    ])
    connections.value = wooConnections || []
    n8nSettings.value = n8nConfig || null
    webhooks.value = webhookList || []
  } catch (error) {
    loadError.value = error
  } finally {
    loading.value = false
  }
}

onMounted(loadProviders)
</script>
