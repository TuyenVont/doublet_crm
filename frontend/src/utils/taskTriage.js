export const TRIAGE_BUCKET_LABELS = {
  overdue: 'Overdue',
  due_today: 'Due Today',
  upcoming: 'Upcoming (7d)',
  no_due_date: 'No Due Date',
  later: 'Later',
}

export function getTriageBucketLabel(bucket) {
  return TRIAGE_BUCKET_LABELS[bucket] || 'Open'
}

export function getTriageBucketClass(bucket) {
  if (bucket === 'overdue') {
    return 'bg-red-50 text-red-700 border-red-200'
  }
  if (bucket === 'due_today') {
    return 'bg-amber-50 text-amber-700 border-amber-200'
  }
  if (bucket === 'upcoming') {
    return 'bg-blue-50 text-blue-700 border-blue-200'
  }
  return 'bg-surface-gray-2 text-ink-gray-7 border-outline-gray-2'
}

export function getPriorityBadgeClass(priority) {
  if (priority === 'Urgent') {
    return 'bg-red-100 text-red-800 border-red-200'
  }
  if (priority === 'High') {
    return 'bg-orange-50 text-orange-700 border-orange-200'
  }
  if (priority === 'Medium') {
    return 'bg-blue-50 text-blue-700 border-blue-200'
  }
  return 'bg-surface-gray-2 text-ink-gray-6 border-outline-gray-2'
}

export function formatDateDdMmYyyy(value) {
  if (!value) return '—'
  const raw = String(value).trim()
  const datePart = raw.slice(0, 10)
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(datePart)
  if (!match) return raw
  const [, yyyy, mm, dd] = match
  const timePart = raw.length > 10 ? raw.slice(11, 16) : ''
  return timePart ? `${dd}/${mm}/${yyyy} ${timePart}` : `${dd}/${mm}/${yyyy}`
}

export function computeNextTriageIndex(queue, currentName) {
  if (!Array.isArray(queue) || queue.length === 0) return -1
  const idx = queue.findIndex((item) => item.name === currentName)
  if (idx === -1) return 0
  if (idx + 1 < queue.length) return idx + 1
  return 0
}

export function buildDefaultSnoozeDatetime(hoursAhead = 24) {
  const dt = new Date(Date.now() + hoursAhead * 60 * 60 * 1000)
  const pad = (n) => String(n).padStart(2, '0')
  return `${dt.getFullYear()}-${pad(dt.getMonth() + 1)}-${pad(dt.getDate())}T${pad(dt.getHours())}:${pad(dt.getMinutes())}`
}

export async function fetchTriageQueue(callFn, { owner = '', includeDeals = 1, limit = 50 } = {}) {
  return callFn('doublet_crm.api.task_triage.get_triage_queue', {
    owner: owner || undefined,
    include_deals: includeDeals,
    limit,
  })
}

export async function performTriageAction(callFn, {
  taskName,
  action,
  dueDate = null,
  callbackResult = null,
  callbackNotes = null,
}) {
  return callFn('doublet_crm.api.task_triage.triage_task_action', {
    task_name: taskName,
    action,
    due_date: dueDate || undefined,
    callback_result: callbackResult || undefined,
    callback_notes: callbackNotes ?? undefined,
  })
}
