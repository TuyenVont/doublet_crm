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
    description: 'Workflow automation integration.',
    available: false,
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
