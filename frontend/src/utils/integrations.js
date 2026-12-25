export const INTEGRATION_PROVIDERS = [
  {
    key: 'woocommerce',
    name: 'WooCommerce',
    description: 'Receive verified customer orders from a WooCommerce store.',
    route: { name: 'WooCommerceSettings' },
    available: true,
  },
  {
    key: 'n8n',
    name: 'n8n',
    description: 'Send DoubleT Lead events to an n8n webhook and monitor delivery logs.',
    route: { name: 'N8nSettings' },
    available: true,
  },
  {
    key: 'webhooks',
    name: 'Webhooks',
    description: 'Configure outgoing Frappe Webhooks for CRM DocType events and inspect delivery logs.',
    route: { name: 'WebhooksSettings' },
    available: true,
  },
  {
    key: 'telephony',
    name: 'Telephony',
    description: 'Live calling provider integration.',
    available: false,
  },
]

export function wooCommerceProviderStatus(connections = []) {
  if (!connections.length) return { label: 'Not configured', theme: 'gray' }
  if (!connections.some((connection) => connection.enabled)) {
    return { label: 'Disabled', theme: 'gray' }
  }
  if (connections.some((connection) => connection.enabled && connection.delivery_verified)) {
    return { label: 'Verified', theme: 'green' }
  }
  return { label: 'Enabled — awaiting verification', theme: 'orange' }
}

export function wooCommerceConnectionStatus(connection) {
  if (!connection?.enabled) return { label: 'Disabled', theme: 'gray' }
  if (connection.delivery_verified) return { label: 'Verified', theme: 'green' }
  return { label: 'Enabled — awaiting verification', theme: 'orange' }
}

export function n8nProviderStatus(settings) {
  if (settings?.enabled && settings?.webhook_url && settings?.auth_secret_configured) {
    return { label: 'Configured', theme: 'green' }
  }
  return { label: 'Not configured', theme: 'gray' }
}

export function webhooksProviderStatus(webhooks = []) {
  const list = Array.isArray(webhooks) ? webhooks : []
  const enabledCount = list.filter((item) => Boolean(item?.enabled)).length
  if (enabledCount > 0) {
    return { label: 'Ready ({0} active)', args: [enabledCount], theme: 'green' }
  }
  return { label: 'Ready', theme: 'blue' }
}
