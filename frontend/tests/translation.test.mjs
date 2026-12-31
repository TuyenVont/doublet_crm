import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import test from 'node:test'
import { fileURLToPath } from 'node:url'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)
const repoRoot = path.resolve(__dirname, '..', '..')
const csvPath = path.join(repoRoot, 'doublet_crm', 'translations', 'vi.csv')
const mainJsPath = path.join(repoRoot, 'frontend', 'src', 'main.js')
const translationJsPath = path.join(repoRoot, 'frontend', 'src', 'translation.js')

function parseCsvRows(content) {
  const rows = []
  let row = []
  let cell = ''
  let inQuotes = false
  const text = content.replace(/^\uFEFF/, '')

  for (let i = 0; i < text.length; i++) {
    const ch = text[i]
    if (inQuotes) {
      if (ch === '"') {
        if (text[i + 1] === '"') {
          cell += '"'
          i++
        } else {
          inQuotes = false
        }
      } else {
        cell += ch
      }
    } else if (ch === '"') {
      inQuotes = true
    } else if (ch === ',') {
      row.push(cell)
      cell = ''
    } else if (ch === '\r') {
      continue
    } else if (ch === '\n') {
      row.push(cell)
      if (row.length > 1 || row[0] !== '') rows.push(row)
      row = []
      cell = ''
    } else {
      cell += ch
    }
  }
  if (cell.length > 0 || row.length > 0) {
    row.push(cell)
    rows.push(row)
  }
  return rows
}

test('main.js wires window.translated_messages into frappe-ui config', () => {
  const mainJs = fs.readFileSync(mainJsPath, 'utf8')
  assert.match(mainJs, /setConfig\(\s*'translatedMessages'\s*,\s*window\.translated_messages\s*\|\|\s*\{\}\s*\)/)
  assert.match(mainJs, /document\.documentElement\.lang/)
})

test('translation.js guards empty replace and falls back to window.translated_messages', () => {
  const src = fs.readFileSync(translationJsPath, 'utf8')
  assert.match(src, /if \(!replace\) return message/)
  assert.match(src, /window\.translated_messages/)
})

test('vi.csv is valid CSV with matching placeholders and covers key UX-02 terms', () => {
  const raw = fs.readFileSync(csvPath, 'utf8')
  const rows = parseCsvRows(raw)
  assert.ok(rows.length >= 1300, `Expected >= 1300 translation rows, got ${rows.length}`)

  const dict = new Map()
  const phRegex = /\{\d+\}/g

  for (const [idx, row] of rows.entries()) {
    assert.ok(row.length === 2 || row.length === 3, `Invalid column count at row ${idx + 1}: ${row.length}`)
    const [source, target, context] = row
    assert.ok(source.length > 0, `Empty source at row ${idx + 1}`)
    assert.ok(target.length > 0, `Empty target for "${source}" at row ${idx + 1}`)

    const srcPh = (source.match(phRegex) || []).sort()
    const tgtPh = (target.match(phRegex) || []).sort()
    assert.deepEqual(tgtPh, srcPh, `Placeholder mismatch for "${source}" -> "${target}"`)

    const key = context ? `${source}:${context}` : source
    assert.ok(!dict.has(key), `Duplicate translation key "${key}"`)
    dict.set(key, target)
  }

  // Spot-check agreed UX-02 terminology
  assert.equal(dict.get('Leads'), 'Khách tiềm năng')
  assert.equal(dict.get('Deals'), 'Cơ hội')
  assert.equal(dict.get('Contacts'), 'Liên hệ')
  assert.equal(dict.get('Companies'), 'Công ty')
  assert.equal(dict.get('Quotations'), 'Báo giá')
  assert.equal(dict.get('Quotation Templates'), 'Mẫu báo giá')
  assert.equal(dict.get('Create Revision'), 'Tạo bản sửa')
  assert.equal(dict.get('Revision of'), 'Bản sửa của')
  assert.equal(dict.get('Revisions'), 'Các bản sửa')
  assert.equal(dict.get('Orders'), 'Đơn hàng')
  assert.equal(dict.get('Price Lists'), 'Bảng giá')
  assert.equal(dict.get('Products'), 'Sản phẩm')
  assert.equal(dict.get('Categories'), 'Danh mục')
  assert.equal(dict.get('Tasks'), 'Công việc')
  assert.equal(dict.get('Appointments'), 'Lịch hẹn')
  assert.equal(dict.get('Notes'), 'Ghi chú')
  assert.equal(dict.get('Campaigns'), 'Chiến dịch')
  assert.equal(dict.get('Integrations'), 'Tích hợp')
  assert.equal(dict.get('Returning Customer'), 'Khách hàng quay lại')
  assert.equal(dict.get('Kanban'), 'Kanban')
  assert.equal(dict.get('Total tasks'), 'Tổng công việc')
  assert.equal(dict.get('In progress'), 'Đang thực hiện')
  assert.equal(dict.get('Overdue'), 'Quá hạn')
  assert.equal(dict.get('My Tasks'), 'Việc của tôi')
  assert.equal(dict.get('Reset'), 'Đặt lại')
})

test('all __() literal keys in Tuyền scope Vue/JS files are present in vi.csv', () => {
  const raw = fs.readFileSync(csvPath, 'utf8')
  const dict = new Set(parseCsvRows(raw).map((r) => r[0]))

  const tuyenFiles = [
    'frontend/src/components/Layouts/AppSidebar.vue',
    'frontend/src/components/UserDropdown.vue',
    'frontend/src/components/ViewBreadcrumbs.vue',
    'frontend/src/components/RecordLoadError.vue',
    'frontend/src/pages/LeadsView.vue',
    'frontend/src/pages/FrappeLead.vue',
    'frontend/src/pages/ContactsView.vue',
    'frontend/src/pages/ContactDetailView.vue',
    'frontend/src/pages/CompaniesView.vue',
    'frontend/src/pages/DoubleTEntityDetail.vue',
    'frontend/src/pages/DealsView.vue',
    'frontend/src/pages/DealDetailView.vue',
    'frontend/src/pages/DealCreateView.vue',
    'frontend/src/components/DoubleTDealKanban.vue',
    'frontend/src/pages/ProductsView.vue',
    'frontend/src/pages/ProductDetailView.vue',
    'frontend/src/pages/ProductCategoriesView.vue',
    'frontend/src/pages/PriceListsView.vue',
    'frontend/src/pages/QuotationsView.vue',
    'frontend/src/pages/QuotationForm.vue',
    'frontend/src/pages/QuotationTemplatesView.vue',
    'frontend/src/pages/OrdersView.vue',
    'frontend/src/pages/OrderForm.vue',
    'frontend/src/pages/Tasks.vue',
    'frontend/src/components/Modals/TaskModal.vue',
    'frontend/src/pages/AppointmentsView.vue',
    'frontend/src/components/Modals/AppointmentModal.vue',
    'frontend/src/pages/Notes.vue',
    'frontend/src/components/Notes/SharedNotes.vue',
    'frontend/src/pages/CampaignsView.vue',
    'frontend/src/components/Modals/CampaignModal.vue',
    'frontend/src/pages/IntegrationsHub.vue',
    'frontend/src/components/Integrations/IntegrationProviderCard.vue',
    'frontend/src/pages/WooCommerceSettings.vue',
    'frontend/src/pages/N8nSettings.vue',
    'frontend/src/pages/WebhooksSettings.vue',
    'frontend/src/components/Marketing/UtmCombobox.vue',
    'frontend/src/components/Marketing/UtmFieldsGroup.vue',
  ]

  const missing = []
  const callRe = /(?<!\w)__\(\s*(['"])((?:\\.|(?!\1).)*?)\1/g

  for (const rel of tuyenFiles) {
    const content = fs.readFileSync(path.join(repoRoot, rel), 'utf8')
    for (const match of content.matchAll(callRe)) {
      const key = match[2].replace(/\\'/g, "'").replace(/\\"/g, '"')
      if (key && !dict.has(key)) {
        missing.push(`${rel}: ${key}`)
      }
    }
  }

  assert.deepEqual(missing, [], `Missing keys in vi.csv:\n${missing.join('\n')}`)
})

test('all __() literal keys in UX-02 Contact Center, Reports, Currency, Bulk/Export/Audit files are present in vi.csv', () => {
  const raw = fs.readFileSync(csvPath, 'utf8')
  const dict = new Set(parseCsvRows(raw).map((r) => r[0]))

  const ux02Files = [
    'frontend/src/components/Modals/CurrencySettingsModal.vue',
    'frontend/src/pages/ContactCenterInbox.vue',
    'frontend/src/pages/ZaloInbox.vue',
    'frontend/src/components/Zalo/ZaloRecordChat.vue',
    'frontend/src/components/Zalo/ZaloConversationThread.vue',
    'frontend/src/components/Zalo/ZaloConversationActions.vue',
    'frontend/src/components/Zalo/ZaloCustomerDetails.vue',
    'frontend/src/pages/ContactCenterCalls.vue',
    'frontend/src/components/Calls/CallLogDetails.vue',
    'frontend/src/components/Modals/CallLogDetailModal.vue',
    'frontend/src/pages/MessageTemplatesView.vue',
    'frontend/src/components/Email/EmailInbox.vue',
    'frontend/src/components/Email/EmailActionDialog.vue',
    'frontend/src/components/ContactCenter/ContactCenterSettingsDialog.vue',
    'frontend/src/components/ContactCenter/ConversationCsatSection.vue',
    'frontend/src/pages/Dashboard.vue',
    'frontend/src/pages/ReportsPage.vue',
    'frontend/src/components/Reports/PeriodComparisonReport.vue',
    'frontend/src/components/Reports/ScheduledReportsPanel.vue',
    'frontend/src/components/Reports/ContactCenterFrtCsatReport.vue',
    'frontend/src/components/Reports/ActivityContactCenterReport.vue',
    'frontend/src/components/Reports/CustomerJourneyReport.vue',
    'frontend/src/components/Reports/PipelineAnalyticsReport.vue',
    'frontend/src/components/Reports/QuotationOrderReport.vue',
    'frontend/src/components/Reports/ReportActions.vue',
    'frontend/src/components/Reports/ReportsFilters.vue',
    'frontend/src/components/Reports/SalesPerformanceReport.vue',
    'frontend/src/components/Reports/SmartInsightsReport.vue',
    'frontend/src/components/Reports/MarketingRoiReport.vue',
    'frontend/src/components/BulkActionBar.vue',
    'frontend/src/components/ProfileExportMenu.vue',
    'frontend/src/components/AuditLogPanel.vue',
  ]

  const missing = []
  const callRe = /(?<!\w)__\(\s*(['"])((?:\\.|(?!\1).)*?)\1/g

  for (const rel of ux02Files) {
    const content = fs.readFileSync(path.join(repoRoot, rel), 'utf8')
    for (const match of content.matchAll(callRe)) {
      const key = match[2].replace(/\\'/g, "'").replace(/\\"/g, '"')
      if (key && !dict.has(key)) {
        missing.push(`${rel}: ${key}`)
      }
    }
  }

  assert.deepEqual(missing, [], `Missing UX-02 keys in vi.csv:\n${missing.join('\n')}`)
})
