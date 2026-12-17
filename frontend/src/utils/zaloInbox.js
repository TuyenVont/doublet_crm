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

export function mergeZaloRows(older, newer) {
  const rows = new Map()
  for (const row of older) rows.set(row.name, row)
  for (const row of newer) rows.set(row.name, row)
  return [...rows.values()]
}

export async function loadZaloHistory(fetchPage, oldestLoaded) {
  const newest = await fetchPage()
  const pages = [newest.messages]
  let page = newest
  // Backfill to the loaded boundary even when the newest page no longer
  // overlaps it, or messages arrived with older delivery timestamps.
  while (oldestLoaded && page.has_more && !page.messages.some(row => row.name === oldestLoaded)) {
    const before = page.messages[0]?.name
    if (!before) break
    page = await fetchPage(before)
    if (page.messages[0]?.name === before) throw new Error('Zalo history cursor did not advance')
    pages.push(page.messages)
  }
  return {
    messages: mergeZaloRows([], pages.reverse().flat()),
    has_more: page.has_more,
    can_reply: page.can_reply,
    can_note: Boolean(newest.can_note),
  }
}

export function isZaloAccessError(error) {
  const status = Number(error?.httpStatusCode ?? error?.status)
  if (status >= 500) return false
  return [401, 403, 404].includes(status)
    || ['PermissionError', 'DoesNotExistError', 'AuthenticationError'].includes(error?.exc_type)
}
