function decodeServerMessage(value) {
  if (value === undefined || value === null || value === '') return ''
  if (Array.isArray(value)) {
    return value.map(decodeServerMessage).filter(Boolean).join('; ')
  }
  if (typeof value === 'object') {
    for (const key of ['message', 'messages', '_server_messages', 'exception', 'exc_type']) {
      const decoded = decodeServerMessage(value[key])
      if (decoded) return decoded
    }
    return ''
  }
  if (typeof value !== 'string') return String(value)
  try {
    const parsed = JSON.parse(value)
    if (parsed !== value) return decodeServerMessage(parsed)
  } catch {
    // The server may return ordinary text rather than JSON.
  }
  return value
}

export function recordErrorText(error) {
  const candidates = [error?.messages, error?._server_messages, error?.message, error]
  const decoded = candidates.map(decodeServerMessage).find(Boolean) || ''
  return decoded
    .replace(/<[^>]*>/g, ' ')
    .replace(/&nbsp;/gi, ' ')
    .replace(/&amp;/gi, '&')
    .replace(/\s+/g, ' ')
    .trim()
}

export function isRecordPermissionError(error) {
  const text = recordErrorText(error)
  return error?.httpStatusCode === 403
    || error?.status === 403
    || error?.exc_type === 'PermissionError'
    || /\b(permission|not permitted|not allowed|access denied)\b|permissionerror/i.test(text)
}

export function recordErrorState(error, entity) {
  const permission = isRecordPermissionError(error)
  return {
    permission,
    title: permission ? __('Access denied') : __('Unable to load {0}', [entity]),
    message: permission
      ? __('You do not have permission to view this {0}.', [entity.toLowerCase()])
      : recordErrorText(error) || __('The record could not be loaded.'),
  }
}
