import test from 'node:test'
import assert from 'node:assert/strict'

import {
  MAX_EXPORT_ROWS,
  MAX_IMPORT_FILE_BYTES,
  MAX_IMPORT_ROWS,
  buildExportUrl,
  buildImportTemplateUrl,
  executeImportFile,
  validateImportFile,
  validateImportFileMeta,
} from '../src/utils/dataTransfer.js'

test('validateImportFileMeta enforces extension, non-empty, and 5MB limit', () => {
  assert.equal(validateImportFileMeta(null).valid, false)
  assert.equal(validateImportFileMeta({ name: 'bad.txt', size: 100 }).valid, false)
  assert.equal(validateImportFileMeta({ name: 'empty.csv', size: 0 }).valid, false)
  assert.equal(
    validateImportFileMeta({ name: 'huge.xlsx', size: MAX_IMPORT_FILE_BYTES + 1 }).valid,
    false,
  )
  assert.equal(validateImportFileMeta({ name: 'leads.csv', size: 1024 }).valid, true)
  assert.equal(validateImportFileMeta({ name: 'contacts.xlsx', size: 2048 }).valid, true)
  assert.equal(MAX_IMPORT_ROWS, 500)
  assert.equal(MAX_EXPORT_ROWS, 5000)
})

test('buildExportUrl and buildImportTemplateUrl encode filters, search, and tag', () => {
  const exportUrl = buildExportUrl({
    doctype: 'DoubleT Lead',
    fileFormat: 'xlsx',
    filters: { status: 'New' },
    search: 'anh',
    tag: 'VIP',
  })
  assert.ok(exportUrl.includes('doublet_crm.api.data_transfer.export_filtered_list'))
  assert.ok(exportUrl.includes('doctype=DoubleT+Lead'))
  assert.ok(exportUrl.includes('file_format=xlsx'))
  assert.ok(exportUrl.includes('tag=VIP'))
  assert.ok(exportUrl.includes('search=anh'))

  const tplUrl = buildImportTemplateUrl('DoubleT Contact', 'csv')
  assert.ok(tplUrl.includes('download_import_template'))
  assert.ok(tplUrl.includes('file_format=csv'))
})

test('validateImportFile and executeImportFile invoke expected RPC methods', async () => {
  const calls = []
  const mockCall = async (method, args) => {
    calls.push({ method, args })
    return { ok: true }
  }

  await validateImportFile(mockCall, {
    doctype: 'DoubleT Lead',
    fileContentB64: 'Zmlyc3RfbmFtZQ==',
    filename: 'leads.csv',
  })
  await executeImportFile(mockCall, {
    doctype: 'DoubleT Lead',
    fileContentB64: 'Zmlyc3RfbmFtZQ==',
    filename: 'leads.csv',
  })

  assert.equal(calls[0].method, 'doublet_crm.api.data_transfer.validate_import_file')
  assert.equal(calls[0].args.duplicate_policy, 'skip')
  assert.equal(calls[1].method, 'doublet_crm.api.data_transfer.execute_import_file')
  assert.equal(calls[1].args.duplicate_policy, 'skip')
})
