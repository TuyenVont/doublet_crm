export const MAX_IMPORT_FILE_BYTES = 5 * 1024 * 1024
export const MAX_IMPORT_ROWS = 500
export const MAX_EXPORT_ROWS = 5000

export function validateImportFileMeta(file) {
  if (!file) {
    return { valid: false, error: 'Select a .csv or .xlsx file.' }
  }
  const name = String(file.name || '').toLowerCase()
  if (!name.endsWith('.csv') && !name.endsWith('.xlsx')) {
    return { valid: false, error: 'Only .csv and .xlsx files are supported.' }
  }
  if (Number(file.size || 0) <= 0) {
    return { valid: false, error: 'Import file is empty.' }
  }
  if (Number(file.size || 0) > MAX_IMPORT_FILE_BYTES) {
    return { valid: false, error: 'Import file exceeds the 5MB limit.' }
  }
  return { valid: true, error: '' }
}

export function buildExportUrl({ doctype, fileFormat = 'csv', filters = {}, search = '', tag = '' }) {
  const params = new URLSearchParams()
  params.set('doctype', doctype)
  params.set('file_format', fileFormat)
  if (filters && Object.keys(filters).length > 0) {
    params.set('filters', JSON.stringify(filters))
  }
  if (search && String(search).trim()) {
    params.set('search', String(search).trim())
  }
  if (tag && String(tag).trim()) {
    params.set('tag', String(tag).trim())
  }
  return `/api/method/doublet_crm.api.data_transfer.export_filtered_list?${params.toString()}`
}

export function buildImportTemplateUrl(doctype, fileFormat = 'xlsx') {
  const params = new URLSearchParams()
  params.set('doctype', doctype)
  params.set('file_format', fileFormat)
  return `/api/method/doublet_crm.api.data_transfer.download_import_template?${params.toString()}`
}

export function readFileAsBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => {
      const result = String(reader.result || '')
      const idx = result.indexOf(',')
      resolve(idx >= 0 ? result.slice(idx + 1) : result)
    }
    reader.onerror = () => reject(new Error('Failed to read file.'))
    reader.readAsDataURL(file)
  })
}

export async function validateImportFile(callFn, { doctype, fileContentB64, filename }) {
  return callFn('doublet_crm.api.data_transfer.validate_import_file', {
    doctype,
    file_content_b64: fileContentB64,
    filename,
    duplicate_policy: 'skip',
  })
}

export async function executeImportFile(callFn, { doctype, fileContentB64, filename }) {
  return callFn('doublet_crm.api.data_transfer.execute_import_file', {
    doctype,
    file_content_b64: fileContentB64,
    filename,
    duplicate_policy: 'skip',
  })
}
