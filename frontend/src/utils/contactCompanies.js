export function normalizeContactCompaniesPayload(rows) {
  const list = Array.isArray(rows) ? rows : []
  return list
    .map((row) => ({
      company: String(row?.company || '').trim(),
      role_title: String(row?.role_title || '').trim(),
      is_primary: row?.is_primary ? 1 : 0,
      is_active: row?.is_active === 0 || row?.is_active === false ? 0 : 1,
      notes: String(row?.notes || '').trim(),
    }))
    .filter((row) => row.company)
}

export function validateContactCompanies(rows) {
  const seen = new Set()
  let primaryCount = 0
  for (const row of rows || []) {
    const company = String(row?.company || '').trim()
    if (!company) {
      return 'Company is required for each row.'
    }
    if (seen.has(company)) {
      return 'Duplicate Company in list.'
    }
    seen.add(company)
    const isPrimary = Boolean(row?.is_primary)
    const isActive = row?.is_active === 0 || row?.is_active === false ? false : true
    if (isPrimary && !isActive) {
      return 'An inactive Company link cannot be marked as Primary.'
    }
    if (isPrimary) {
      primaryCount += 1
    }
  }
  if (primaryCount > 1) {
    return 'Only one Company can be marked as Primary.'
  }
  return ''
}

export function resolveCompanyChoiceForContact(companies, preferredCompany = '') {
  const active = (companies || []).filter(
    (row) => !row?.restricted && row?.company && (row?.is_active === undefined || Boolean(row.is_active))
  )
  if (preferredCompany && active.some((row) => row.company === preferredCompany)) {
    return {
      company: preferredCompany,
      needsSelection: active.length > 1,
      options: active,
    }
  }
  if (active.length === 1) {
    return {
      company: active[0].company,
      needsSelection: false,
      options: active,
    }
  }
  return {
    company: '',
    needsSelection: active.length > 1,
    options: active,
  }
}
