export function filterNotificationItems(items, filterMode = 'all') {
  const list = Array.isArray(items) ? items : []
  if (filterMode === 'unread') {
    return list.filter(item => !Number(item?.read))
  }
  return list
}

export function resolveNotificationLocation(item) {
  if (!item || typeof item !== 'object') return null

  if (item.document_type === 'DoubleT Conversation' && item.document_name) {
    return {
      name: 'Inbox',
      query: { conversation: item.document_name },
    }
  }

  if (item.document_type === 'Communication' && (item.thread || item.document_name)) {
    return {
      name: 'Inbox',
      query: { channel: 'email', thread: item.thread || item.document_name },
    }
  }

  if (item.channel === 'zalo' && item.conversation) {
    return {
      name: 'Inbox',
      query: { conversation: item.conversation },
    }
  }

  if (item.channel === 'email' && item.thread) {
    return {
      name: 'Inbox',
      query: { channel: 'email', thread: item.thread },
    }
  }

  const rawLink = String(item.link || '').trim()
  if (rawLink.startsWith('/doublet-crm/')) {
    const stripped = rawLink.slice('/doublet-crm'.length)
    return stripped || '/'
  }
  if (rawLink === '/doublet-crm') {
    return '/'
  }

  return null
}
