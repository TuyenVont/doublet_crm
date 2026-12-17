export const MESSAGE_FILTERS = Object.freeze(['all', 'customer', 'notes'])

export function filterThreadMessages(messages, filter = 'all') {
  const list = Array.isArray(messages) ? messages : []
  if (filter === 'customer') {
    return list.filter((item) => !item?.is_internal_note)
  }
  if (filter === 'notes') {
    return list.filter((item) => Boolean(item?.is_internal_note))
  }
  return list
}

export function findMentionQuery(text, cursorPos) {
  const source = String(text || '')
  const pos = Math.max(0, Math.min(Number.isFinite(cursorPos) ? cursorPos : source.length, source.length))
  const before = source.slice(0, pos)
  const atIndex = before.lastIndexOf('@')
  if (atIndex === -1) return null
  if (atIndex > 0 && !/\s/.test(before[atIndex - 1])) return null
  const query = before.slice(atIndex + 1)
  if (/\s/.test(query)) return null
  return {
    query,
    start: atIndex,
    end: pos,
  }
}

export function filterMentionUsers(users, query = '', limit = 8) {
  const list = Array.isArray(users) ? users : []
  const needle = String(query || '').trim().toLowerCase()
  const matched = needle
    ? list.filter((user) => {
        const name = String(user?.name || '').toLowerCase()
        const fullName = String(user?.full_name || '').toLowerCase()
        return name.includes(needle) || fullName.includes(needle)
      })
    : list
  return matched.slice(0, limit)
}

export function applyMentionSelection(text, range, user) {
  const source = String(text || '')
  const start = Math.max(0, range?.start ?? source.length)
  const end = Math.max(start, range?.end ?? start)
  const token = `@${user?.name || ''} `
  const nextText = source.slice(0, start) + token + source.slice(end)
  const nextCursor = start + token.length
  return {
    text: nextText,
    cursor: nextCursor,
  }
}
