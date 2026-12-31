export const CUSTOM_FIELD_DOCTYPES = [
  'DoubleT Lead',
  'DoubleT Contact',
  'DoubleT Deal',
  'DoubleT Company',
  'DoubleT Campaign',
  'DoubleT Product',
  'DoubleT Product Category',
  'DoubleT Price List',
  'DoubleT Quotation',
  'DoubleT Quotation Template',
  'DoubleT Order',
  'DoubleT Task',
]

export const CUSTOM_FIELD_TYPES = [
  'Data',
  'Small Text',
  'Int',
  'Float',
  'Currency',
  'Date',
  'Datetime',
  'Check',
  'Select',
]

export const CUSTOM_FIELD_PERMLEVELS = [0, 1, 2]

export function slugifyCustomFieldname(labelOrName) {
  const raw = String(labelOrName || '')
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9_]+/g, '_')
    .replace(/^_+|_+$/g, '')
  if (!raw) return ''
  return raw.startsWith('custom_') ? raw : `custom_${raw}`
}

export function parseSelectOptions(optionsStr) {
  return String(optionsStr || '')
    .split('\n')
    .map((s) => s.trim())
    .filter(Boolean)
}

export function validateCustomFieldPayload(payload) {
  const errors = {}
  if (!CUSTOM_FIELD_DOCTYPES.includes(payload?.dt)) {
    errors.dt = 'Unsupported DocType.'
  }
  if (!String(payload?.label || '').trim()) {
    errors.label = 'Field Label is required.'
  }
  if (!CUSTOM_FIELD_TYPES.includes(payload?.fieldtype)) {
    errors.fieldtype = 'Unsupported Field Type.'
  }
  if (payload?.fieldtype === 'Select' && parseSelectOptions(payload?.options).length === 0) {
    errors.options = 'Select fieldtype requires at least one option.'
  }
  const permlevel = Number(payload?.permlevel ?? 0)
  if (!CUSTOM_FIELD_PERMLEVELS.includes(permlevel)) {
    errors.permlevel = 'Permission level must be 0, 1, or 2.'
  }
  return {
    valid: Object.keys(errors).length === 0,
    errors,
  }
}

export function normalizeTagInput(rawTag) {
  const clean = String(rawTag || '').trim()
  if (!clean) return { valid: false, value: '', error: 'Tag cannot be empty.' }
  if (clean.length > 60) return { valid: false, value: '', error: 'Tag cannot exceed 60 characters.' }
  if (clean.includes(',')) return { valid: false, value: '', error: 'Tag cannot contain commas.' }
  return { valid: true, value: clean, error: '' }
}
