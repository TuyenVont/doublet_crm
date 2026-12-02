export function newZaloRequestId() {
  return Array.from(crypto.getRandomValues(new Uint32Array(4)), (part) => part.toString(16).padStart(8, '0')).join('')
}

export function selectZaloRecordConversation(rows, requestedName = '', preferredName = '') {
  const conversations = Array.isArray(rows) ? rows : []
  const requested = String(requestedName || '').trim()
  const preferred = String(preferredName || '').trim()
  if (requested) {
    const allowed = conversations.some(item => item.name === requested)
    return { selectedName: allowed ? requested : '', requestedUnavailable: !allowed }
  }
  return {
    selectedName: conversations.some(item => item.name === preferred)
      ? preferred
      : conversations[0]?.name || '',
    requestedUnavailable: false,
  }
}

export function formatZaloElapsed(seconds) {
  if (seconds == null) return '—'
  const hours = Math.floor(seconds / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)
  const remainder = seconds % 60
  if (hours) return `${hours}h ${minutes}m`
  if (minutes) return `${minutes}m ${remainder}s`
  return `${remainder}s`
}

export function zaloIdentityLabel(status, customerLinked = false) {
  if (status === 'Auto Linked') return 'Auto-linked Lead'
  if (status === 'Confirmed') return 'Confirmed customer'
  if (status === 'Conflict') return 'Identity conflict'
  return customerLinked ? 'Linked customer' : 'Needs identity review'
}
