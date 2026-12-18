export const LEAD_ASSIGNMENT_MODES = ['Specific User', 'Round Robin']

export function createEmptyAssignmentRule() {
  return {
    name: '',
    rule_name: '',
    enabled: 1,
    priority: 100,
    source: '',
    campaign: '',
    utm_source: '',
    company_keyword: '',
    assignment_mode: 'Specific User',
    assign_to_user: '',
    members: [],
    fallback_user: '',
    notes: '',
  }
}

export function normalizeRuleForEdit(rule = {}) {
  return {
    name: String(rule.name || '').trim(),
    rule_name: String(rule.rule_name || '').trim(),
    enabled: rule.enabled === undefined || rule.enabled === null ? 1 : Number(rule.enabled) ? 1 : 0,
    priority: Number(rule.priority) > 0 ? Number(rule.priority) : 100,
    source: String(rule.source || '').trim(),
    campaign: String(rule.campaign || '').trim(),
    utm_source: String(rule.utm_source || '').trim(),
    company_keyword: String(rule.company_keyword || '').trim(),
    assignment_mode: LEAD_ASSIGNMENT_MODES.includes(rule.assignment_mode)
      ? rule.assignment_mode
      : 'Specific User',
    assign_to_user: String(rule.assign_to_user || '').trim(),
    members: (Array.isArray(rule.members) ? rule.members : []).map((m, idx) => ({
      _key: m.name || `member-${idx}-${m.user || 'u'}`,
      user: String(m.user || '').trim(),
      enabled: m.enabled === undefined || m.enabled === null ? 1 : Number(m.enabled) ? 1 : 0,
    })),
    fallback_user: String(rule.fallback_user || '').trim(),
    notes: String(rule.notes || '').trim(),
  }
}

export function validateAssignmentRule(rule = {}, translate = (s) => s) {
  const ruleName = String(rule.rule_name || '').trim()
  if (!ruleName) {
    return { valid: false, error: translate('Rule Name is required.') }
  }

  const priority = Number(rule.priority)
  if (!Number.isInteger(priority) || priority < 1 || priority > 9999) {
    return { valid: false, error: translate('Priority must be a whole number between 1 and 9999.') }
  }

  const mode = LEAD_ASSIGNMENT_MODES.includes(rule.assignment_mode)
    ? rule.assignment_mode
    : 'Specific User'

  if (mode === 'Specific User') {
    if (!String(rule.assign_to_user || '').trim()) {
      return { valid: false, error: translate('Assign To User is required for Specific User mode.') }
    }
  } else {
    const members = Array.isArray(rule.members) ? rule.members : []
    if (!members.length) {
      return { valid: false, error: translate('Add at least one Round Robin member.') }
    }
    const seen = new Set()
    let enabledCount = 0
    for (let i = 0; i < members.length; i += 1) {
      const user = String(members[i]?.user || '').trim()
      if (!user) {
        return { valid: false, error: `${translate('Select a user for member')} #${i + 1}.` }
      }
      if (seen.has(user)) {
        return { valid: false, error: `${translate('Duplicate Round Robin member')}: ${user}` }
      }
      seen.add(user)
      if (Number(members[i]?.enabled)) enabledCount += 1
    }
    if (enabledCount === 0 && !String(rule.fallback_user || '').trim()) {
      return {
        valid: false,
        error: translate('Enable at least one Round Robin member or set a Fallback User.'),
      }
    }
  }

  return { valid: true, error: '' }
}

export function assignmentLogBadgeClass(status) {
  if (status === 'Assigned') return 'border-green-200 bg-green-50 text-green-700'
  if (status === 'Fallback Assigned') return 'border-amber-200 bg-amber-50 text-amber-800'
  if (status === 'Failed' || status === 'No Eligible User') {
    return 'border-red-200 bg-red-50 text-red-700'
  }
  return 'border-outline-gray-2 bg-surface-gray-1 text-ink-gray-7'
}
