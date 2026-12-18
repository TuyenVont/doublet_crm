export const PROFILE_EXPORT_DOCTYPES = Object.freeze([
  'DoubleT Contact',
  'DoubleT Company',
])

export function buildProfileExportUrl(doctype, docname, format) {
  const cleanFormat = String(format || '').trim().toLowerCase()
  const method =
    cleanFormat === 'pdf'
      ? 'doublet_crm.api.profile_export.export_profile_pdf'
      : 'doublet_crm.api.profile_export.export_profile_xlsx'
  const query = new URLSearchParams({
    doctype: String(doctype || ''),
    docname: String(docname || ''),
    download: '1',
  })
  return `/api/method/${method}?${query.toString()}`
}

export function buildProfileExportFilename(doctype, docname, format, date = new Date()) {
  const prefix = doctype === 'DoubleT Contact' ? 'contact' : 'company'
  const slug = String(docname || 'profile')
    .replace(/[^A-Za-z0-9._-]+/g, '-')
    .replace(/^-+|-+$/g, '') || 'profile'
  const pad = (v) => String(v).padStart(2, '0')
  const datePart = `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
  const ext = String(format || '').trim().toLowerCase() === 'pdf' ? 'pdf' : 'xlsx'
  return `${prefix}-${slug}-${datePart}.${ext}`
}
