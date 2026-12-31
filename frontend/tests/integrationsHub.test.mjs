import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'

import {
  INTEGRATION_PROVIDERS,
  n8nProviderStatus,
  webhooksProviderStatus,
  wooCommerceConnectionStatus,
  wooCommerceProviderStatus,
} from '../src/utils/integrations.js'

const routerSource = readFileSync(new URL('../src/router.js', import.meta.url), 'utf8')
const sidebarSource = readFileSync(new URL('../src/components/Layouts/AppSidebar.vue', import.meta.url), 'utf8')
const hubSource = readFileSync(new URL('../src/pages/IntegrationsHub.vue', import.meta.url), 'utf8')
const wooSource = readFileSync(new URL('../src/pages/WooCommerceSettings.vue', import.meta.url), 'utf8')
const n8nSource = readFileSync(new URL('../src/pages/N8nSettings.vue', import.meta.url), 'utf8')
const webhooksSource = readFileSync(new URL('../src/pages/WebhooksSettings.vue', import.meta.url), 'utf8')
const cardSource = readFileSync(new URL('../src/components/Integrations/IntegrationProviderCard.vue', import.meta.url), 'utf8')

test('Integrations Hub owns one navigation entry and stable deep links', () => {
  assert.equal((sidebarSource.match(/label: 'Integrations'/g) || []).length, 1)
  assert.equal((sidebarSource.match(/label: 'WooCommerce'/g) || []).length, 0)
  assert.match(routerSource, /path: '\/settings\/integrations'/)
  assert.match(routerSource, /path: '\/settings\/integrations\/woocommerce'/)
  assert.match(routerSource, /path: '\/settings\/integrations\/n8n'/)
  assert.match(routerSource, /path: '\/settings\/integrations\/webhooks'/)
  assert.match(wooSource, /Back to Integrations/)
  assert.match(n8nSource, /Back to Integrations/)
  assert.match(webhooksSource, /Back to Integrations/)
})

test('provider registry exposes WooCommerce, n8n, and Webhooks and labels Telephony as planned', () => {
  assert.deepEqual(INTEGRATION_PROVIDERS.map(({ key }) => key), ['woocommerce', 'n8n', 'webhooks', 'telephony'])
  assert.equal(INTEGRATION_PROVIDERS.filter(({ available }) => available).length, 3)
  assert.equal(n8nProviderStatus(null).label, 'Not configured')
  assert.equal(n8nProviderStatus({ enabled: false, webhook_url: 'https://n8n.example.com' }).label, 'Not configured')
  assert.equal(n8nProviderStatus({ enabled: true, webhook_url: 'https://n8n.example.com', auth_secret_configured: true }).label, 'Configured')
  assert.match(hubSource, /IntegrationProviderCard/)
  assert.match(cardSource, /Planned — no connection action is available/)
})

test('WooCommerce status never treats saved configuration as verified', () => {
  assert.equal(wooCommerceProviderStatus([]).label, 'Not configured')
  assert.equal(wooCommerceProviderStatus([{ enabled: false }]).label, 'Disabled')
  assert.equal(wooCommerceProviderStatus([{ enabled: true }]).label, 'Enabled — awaiting verification')
  assert.equal(wooCommerceProviderStatus([{ enabled: true, delivery_verified: true }]).label, 'Verified')
  assert.equal(wooCommerceProviderStatus([{ enabled: true }, { enabled: false, delivery_verified: true }]).label, 'Enabled — awaiting verification')
  assert.equal(wooCommerceConnectionStatus({ enabled: false }).label, 'Disabled')
  assert.equal(wooCommerceConnectionStatus({ enabled: true }).label, 'Enabled — awaiting verification')
  assert.equal(wooCommerceConnectionStatus({ enabled: true, delivery_verified: true }).label, 'Verified')
})

test('direct routes render permission errors and mutating controls share one busy gate', () => {
  assert.match(hubSource, /<RecordLoadError/)
  assert.match(wooSource, /<RecordLoadError/)
  assert.match(wooSource, /const busy = computed\(\(\) => saving\.value \|\| rotating\.value \|\| resolving\.value \|\| catalogLoading\.value \|\| catalogApplying\.value \|\| Boolean\(retrying\.value\) \|\| probing\.value\)/)
  assert.match(wooSource, /:disabled="busy" @click="startNew"/)
  assert.match(wooSource, /@change="selectConnection/)
})

test('catalog and identity workflows expose server-gated actions without returning credentials', () => {
  assert.match(wooSource, /rest_credentials_configured/)
  assert.match(wooSource, /preview_catalog/)
  assert.match(wooSource, /apply_catalog/)
  assert.match(wooSource, /entry\.can_retry/)
  assert.match(wooSource, /entry\.can_resolve/)
  assert.match(wooSource, /save_identity_resolution/)
  assert.doesNotMatch(wooSource, /retry_payload/)
})

test('n8n settings page enforces permission errors, busy gate, test connection, and log retry', () => {
  assert.match(n8nSource, /<RecordLoadError/)
  assert.match(n8nSource, /doublet_crm\.api\.n8n\.get_settings/)
  assert.match(n8nSource, /doublet_crm\.api\.n8n\.save_settings/)
  assert.match(n8nSource, /doublet_crm\.api\.n8n\.test_connection/)
  assert.match(n8nSource, /doublet_crm\.api\.n8n\.get_logs/)
  assert.match(n8nSource, /doublet_crm\.api\.n8n\.retry_log/)
  assert.match(n8nSource, /v-if="row\.can_retry"/)
  assert.match(n8nSource, /HMAC-SHA256/)
  assert.match(n8nSource, /type="password"/)
  assert.match(n8nSource, /auth_secret_configured/)
})

test('webhooks portal status and settings page wire built-in Frappe Webhook APIs', () => {
  assert.deepEqual(webhooksProviderStatus([]), { label: 'Ready', theme: 'blue' })
  assert.deepEqual(
    webhooksProviderStatus([{ enabled: true }, { enabled: false }, { enabled: true }]),
    { label: 'Ready ({0} active)', args: [2], theme: 'green' },
  )
  assert.match(webhooksSource, /<RecordLoadError/)
  assert.match(webhooksSource, /doublet_crm\.api\.webhooks\.list_webhooks/)
  assert.match(webhooksSource, /doublet_crm\.api\.webhooks\.list_webhook_doctypes/)
  assert.match(webhooksSource, /doublet_crm\.api\.webhooks\.save_webhook/)
  assert.match(webhooksSource, /doublet_crm\.api\.webhooks\.toggle_webhook/)
  assert.match(webhooksSource, /doublet_crm\.api\.webhooks\.list_webhook_logs/)
  assert.match(webhooksSource, /doublet_crm\.api\.webhooks\.get_webhook_log_detail/)
  assert.match(webhooksSource, /doublet_crm\.api\.webhooks\.delete_webhook/)
  assert.doesNotMatch(webhooksSource, /Open in Desk/)
  assert.doesNotMatch(webhooksSource, /\/app\/webhook/)
})
