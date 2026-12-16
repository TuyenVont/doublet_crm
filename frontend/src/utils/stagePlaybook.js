export const PLAYBOOK_PRIORITIES = ['Low', 'Medium', 'High', 'Urgent']

export const PLAYBOOK_ASSIGNEE_RULES = [
  { value: 'Deal Owner', label: 'Deal Owner' },
  { value: 'Stage Changer', label: 'Stage Changer' },
  { value: 'Specific User', label: 'Specific User' },
]

export function normalizeStepKey(rawKey, fallbackTitle = '', index = 1) {
  const candidate = String(rawKey || fallbackTitle || '')
    .trim()
    .toLowerCase()
  const slug = candidate.replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '')
  return (slug || `step_${index}`).slice(0, 80)
}

export function createEmptyPlaybookStep(index = 1) {
  return {
    _key: `step-${Date.now()}-${index}-${Math.random().toString(36).slice(2, 6)}`,
    step_key: '',
    step_title: '',
    step_description: '',
    auto_create_task: 0,
    default_priority: 'Medium',
    due_in_days: 1,
    assignee_rule: 'Deal Owner',
    specific_user: '',
    is_required: 0,
    enabled: 1,
  }
}

export function normalizePlaybookStepsForEdit(steps = []) {
  return (Array.isArray(steps) ? steps : []).map((row, idx) => ({
    _key: row.name || `step-${idx}-${row.step_key || 'item'}`,
    step_key: String(row.step_key || '').trim(),
    step_title: String(row.step_title || '').trim(),
    step_description: String(row.step_description || '').trim(),
    auto_create_task: Number(row.auto_create_task) ? 1 : 0,
    default_priority: PLAYBOOK_PRIORITIES.includes(row.default_priority)
      ? row.default_priority
      : 'Medium',
    due_in_days:
      row.due_in_days === null || row.due_in_days === undefined || row.due_in_days === ''
        ? ''
        : Number(row.due_in_days),
    assignee_rule: PLAYBOOK_ASSIGNEE_RULES.some((r) => r.value === row.assignee_rule)
      ? row.assignee_rule
      : 'Deal Owner',
    specific_user: String(row.specific_user || '').trim(),
    is_required: Number(row.is_required) ? 1 : 0,
    enabled: row.enabled === undefined || row.enabled === null ? 1 : Number(row.enabled) ? 1 : 0,
  }))
}

export function validatePlaybookSteps(steps = [], translate = (s) => s) {
  const seenKeys = new Set()
  const payload = []

  for (let i = 0; i < steps.length; i += 1) {
    const row = steps[i] || {}
    const title = String(row.step_title || '').trim()
    if (!title) {
      return {
        valid: false,
        error: `${translate('Step Title is required for step')} #${i + 1}.`,
        steps: [],
      }
    }

    const stepKey = normalizeStepKey(row.step_key, title, i + 1)
    if (seenKeys.has(stepKey)) {
      return {
        valid: false,
        error: `${translate('Duplicate step key')}: ${stepKey}`,
        steps: [],
      }
    }
    seenKeys.add(stepKey)

    let dueDays = null
    if (row.due_in_days !== '' && row.due_in_days !== null && row.due_in_days !== undefined) {
      const parsed = Number(row.due_in_days)
      if (!Number.isInteger(parsed) || parsed < 0 || parsed > 365) {
        return {
          valid: false,
          error: translate('Due In Days must be a whole number between 0 and 365.'),
          steps: [],
        }
      }
      dueDays = parsed
    }

    const assigneeRule = PLAYBOOK_ASSIGNEE_RULES.some((r) => r.value === row.assignee_rule)
      ? row.assignee_rule
      : 'Deal Owner'
    const specificUser = String(row.specific_user || '').trim()
    if (assigneeRule === 'Specific User' && !specificUser) {
      return {
        valid: false,
        error: `${translate('Specific User is required for step')} "${title}".`,
        steps: [],
      }
    }

    payload.push({
      step_key: stepKey,
      step_title: title,
      step_description: String(row.step_description || '').trim(),
      auto_create_task: Number(row.auto_create_task) ? 1 : 0,
      default_priority: PLAYBOOK_PRIORITIES.includes(row.default_priority)
        ? row.default_priority
        : 'Medium',
      due_in_days: dueDays,
      assignee_rule: assigneeRule,
      specific_user: assigneeRule === 'Specific User' ? specificUser : '',
      is_required: Number(row.is_required) ? 1 : 0,
      enabled: Number(row.enabled) ? 1 : 0,
    })
  }

  return { valid: true, error: '', steps: payload }
}

export function computePlaybookProgress(steps = []) {
  const list = Array.isArray(steps) ? steps : []
  const total = list.length
  const completed = list.filter((item) => Boolean(item?.is_done || item?.task?.status === 'Done')).length
  const percent = total > 0 ? Math.round((completed / total) * 100) : 0
  return { completed, total, percent }
}

export function priorityBadgeClass(priority) {
  if (priority === 'Urgent') return 'border-red-200 bg-red-50 text-red-700'
  if (priority === 'High') return 'border-amber-200 bg-amber-50 text-amber-700'
  if (priority === 'Medium') return 'border-blue-200 bg-blue-50 text-blue-700'
  return 'border-outline-gray-2 bg-surface-gray-1 text-ink-gray-6'
}

export function logStatusBadgeClass(status) {
  if (status === 'Created') return 'border-green-200 bg-green-50 text-green-700'
  if (status === 'Skipped Duplicate') return 'border-slate-200 bg-slate-50 text-slate-700'
  if (status === 'Skipped Permission') return 'border-amber-200 bg-amber-50 text-amber-700'
  return 'border-red-200 bg-red-50 text-red-700'
}
