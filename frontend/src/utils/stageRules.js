export function normalizeRequiredFieldsForEdit(rows = []) {
  return (Array.isArray(rows) ? rows : []).map((row, idx) => ({
    _key: row.name || `req-${idx}-${row.fieldname || 'field'}`,
    fieldname: String(row.fieldname || '').trim(),
    label: String(row.label || row.fieldname || '').trim(),
    fieldtype: String(row.fieldtype || 'Data'),
    options: row.options || null,
    applicable_deal_type: row.applicable_deal_type || null,
    error_message: String(row.error_message || '').trim(),
    enabled: row.enabled === undefined || row.enabled === null ? 1 : Number(row.enabled) ? 1 : 0,
  }))
}

export function validateRequiredFieldsConfig(rows = [], allowedFields = [], translate = (s) => s) {
  const allowedSet = new Set((allowedFields || []).map((f) => f.fieldname))
  const seen = new Set()
  const payload = []

  for (let i = 0; i < rows.length; i += 1) {
    const row = rows[i] || {}
    const fieldname = String(row.fieldname || '').trim()
    if (!fieldname) {
      return {
        valid: false,
        error: `${translate('Select a Deal field for row')} #${i + 1}.`,
        requiredFields: [],
      }
    }
    if (allowedSet.size && !allowedSet.has(fieldname)) {
      return {
        valid: false,
        error: `${translate('Field is not allowed')}: ${fieldname}`,
        requiredFields: [],
      }
    }
    if (seen.has(fieldname)) {
      return {
        valid: false,
        error: `${translate('Duplicate required field')}: ${fieldname}`,
        requiredFields: [],
      }
    }
    seen.add(fieldname)
    payload.push({
      fieldname,
      error_message: String(row.error_message || '').trim(),
      enabled: Number(row.enabled) ? 1 : 0,
    })
  }

  return { valid: true, error: '', requiredFields: payload }
}

export function isTableRequiredField(field) {
  return String(field?.fieldtype || '') === 'Table'
}

export function buildStageFieldPayload(missingFields = [], formValues = {}) {
  const payload = {}
  for (const field of missingFields || []) {
    if (isTableRequiredField(field) || field?.can_edit === false) continue
    const name = field.fieldname
    const raw = formValues?.[name]
    if (name === 'amount' || name === 'probability') {
      payload[name] = raw === '' || raw === null || raw === undefined ? null : Number(raw)
    } else {
      payload[name] = typeof raw === 'string' ? raw.trim() : raw ?? ''
    }
  }
  return payload
}

export function canSubmitStageModal(missingFields = [], formValues = {}) {
  if (!Array.isArray(missingFields) || !missingFields.length) return true
  for (const field of missingFields) {
    if (isTableRequiredField(field)) return false
    if (field?.can_edit === false) return false
    const val = formValues?.[field.fieldname]
    if (field.fieldname === 'amount') {
      const num = Number(val)
      if (!Number.isFinite(num) || num <= 0) return false
    } else if (field.fieldname === 'probability') {
      if (val === '' || val === null || val === undefined) return false
      const num = Number(val)
      if (!Number.isFinite(num) || num < 0 || num > 100) return false
    } else if (!String(val ?? '').trim()) {
      return false
    }
  }
  return true
}
