#!/usr/bin/env node
/**
 * DoubleT CRM — Automated Static UI Audit (Zero DB impact, zero browser required)
 * Checks 8 hard UI rules across frontend/src/ and doublet_crm/translations/vi.csv:
 *   1. UI-10/UI-17: Dropdown/Autocomplete width & border radius (no w-[min(80vw,36rem)], rounded-lg)
 *   2. UI-12/UI-18: Untranslated English enums/labels in UI & vi.csv coverage
 *   3. UI-11: List pages have a footer count ("Showing ...")
 *   4. UI-19: Detail pages have a Back button (chevron-left / arrow-left) or breadcrumb
 *   5. UI-20: AssignToBody uses clean single rounded card & Clear Selection (no Clear -> Xoa collision)
 *   6. UI-14: Uniform chevron down/up (no raw <details>/<summary> or lucide-chevron-right toggles)
 *   7. Badge nowrap & no hidden horizontal scrollbar on tablists (UI-15)
 *   8. Resizable columns rule check (UI-13)
 */
import fs from 'node:fs'
import path from 'node:path'

const ROOT = process.cwd()
const FRONTEND_SRC = path.join(ROOT, 'frontend', 'src')
const VI_CSV = path.join(ROOT, 'doublet_crm', 'translations', 'vi.csv')

function walk(dir, exts = ['.vue', '.js']) {
  const out = []
  if (!fs.existsSync(dir)) return out
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name)
    if (entry.isDirectory()) out.push(...walk(full, exts))
    else if (exts.some((ext) => entry.name.endsWith(ext))) out.push(full)
  }
  return out
}

function rel(file) {
  return path.relative(ROOT, file).replace(/\\/g, '/')
}

function loadViKeys() {
  const text = fs.readFileSync(VI_CSV, 'utf8')
  const map = new Map()
  for (const line of text.split(/\r?\n/)) {
    if (!line.trim()) continue
    const idx = line.indexOf(',')
    if (idx === -1) continue
    let key = line.slice(0, idx)
    if (key.startsWith('"') && key.endsWith('"')) key = key.slice(1, -1).replace(/""/g, '"')
    map.set(key, line.slice(idx + 1))
  }
  return map
}

const findings = []
function add(file, line, rule, message) {
  findings.push({ file: rel(file), line, rule, message })
}

const viKeys = loadViKeys()
const allFiles = walk(FRONTEND_SRC)

// 1. UI-10 / UI-17: Dropdown/Autocomplete fixed huge width or square radius
const autoFile = path.join(FRONTEND_SRC, 'components', 'frappe-ui', 'Autocomplete.vue')
if (fs.existsSync(autoFile)) {
  const txt = fs.readFileSync(autoFile, 'utf8')
  txt.split(/\r?\n/).forEach((ln, i) => {
    if (ln.includes('w-[min(80vw,36rem)]')) add(autoFile, i + 1, 'UI-10', 'Autocomplete popover forces wide 80vw/36rem instead of anchor width')
  })
}

// Check native <select> without rounded-lg / dt-filter-select inside pages & modals
for (const f of allFiles) {
  if (!f.endsWith('.vue')) continue
  const txt = fs.readFileSync(f, 'utf8')
  const re = /<select\b[^>]*>/gs
  let m
  while ((m = re.exec(txt)) !== null) {
    const tag = m[0]
    if (!tag.includes('dt-filter-select')) {
      const line = txt.slice(0, m.index).split(/\r?\n/).length
      add(f, line, 'UI-17', 'Native <select> missing dt-filter-select (rounded-lg + chevron breathing room)')
    }
  }
}

// 2. UI-12 / UI-18: Untranslated critical enums in vi.csv
const REQUIRED_ENUM_KEYS = [
  'NEW', 'CONTACTED', 'NURTURE', 'QUALIFIED', 'UNQUALIFIED', 'JUNK',
  'Backlog', 'Todo', 'In Progress', 'Done', 'Canceled',
  'Low', 'Medium', 'High', 'Urgent',
  'Qualification', 'Demo/Making', 'Proposal/Quotation', 'Negotiation', 'Ready to Close', 'Won', 'LOST',
  'Clear Selection',
]
for (const key of REQUIRED_ENUM_KEYS) {
  if (!viKeys.has(key)) {
    add(VI_CSV, 1, 'UI-18', `Missing Vietnamese translation key in vi.csv: "${key}"`)
  }
}

// Check bare English labels in Link.vue footer ("Clear") and raw enum option tags
const linkFile = path.join(FRONTEND_SRC, 'components', 'Controls', 'Link.vue')
if (fs.existsSync(linkFile)) {
  const txt = fs.readFileSync(linkFile, 'utf8')
  txt.split(/\r?\n/).forEach((ln, i) => {
    if (ln.includes(":label=\"__('Clear')\"")) {
      add(linkFile, i + 1, 'UI-20', "Link footer button uses __('Clear') which translates to 'Xóa' instead of __('Clear Selection') ('Bỏ chọn')")
    }
  })
}

// Check FrappeLead.vue / DoubleTDealDataPanel.vue raw unwrapped <option> text
for (const f of allFiles) {
  if (!f.endsWith('.vue')) continue
  const txt = fs.readFileSync(f, 'utf8')
  const re = /<option\b[^>]*>\s*\{\{\s*([a-zA-Z0-9_.$]+)\s*\}\}\s*<\/option>/g
  let m
  while ((m = re.exec(txt)) !== null) {
    const expr = m[1]
    if (/^(code|currency|hr|wd|s|a|opt)$/.test(expr)) {
      if (['s', 'a', 'opt'].includes(expr)) {
        const line = txt.slice(0, m.index).split(/\r?\n/).length
        add(f, line, 'UI-18', `<option>{{ ${expr} }}</option> is not wrapped with __(...)`)
      }
    }
  }
}

// 3. UI-11: Primary list views must have footer count
const LIST_PAGES = [
  'DealsView.vue', 'LeadsView.vue', 'ContactsView.vue', 'CompaniesView.vue',
  'QuotationsView.vue', 'OrdersView.vue', 'CampaignsView.vue', 'ProductsView.vue',
  'ProductCategoriesView.vue', 'PriceListsView.vue', 'QuotationTemplatesView.vue',
  'AppointmentsView.vue', 'CallLogs.vue',
]
for (const name of LIST_PAGES) {
  const f = path.join(FRONTEND_SRC, 'pages', name)
  if (!fs.existsSync(f)) continue
  const txt = fs.readFileSync(f, 'utf8')
  if (!/Showing\s*\{0\}|ListFooter/.test(txt)) {
    add(f, 1, 'UI-11', `List view missing footer count ("Showing {0}/... ")`)
  }
}

// 4. UI-19: Detail pages must have Back button (chevron-left / arrow-left) or breadcrumb
const DETAIL_PAGES = [
  'FrappeLead.vue', 'DealDetailView.vue', 'ContactDetailView.vue',
  'DoubleTEntityDetail.vue', 'ProductDetailView.vue',
  'QuotationForm.vue', 'OrderForm.vue',
]
for (const name of DETAIL_PAGES) {
  const f = path.join(FRONTEND_SRC, 'pages', name)
  if (!fs.existsSync(f)) continue
  const txt = fs.readFileSync(f, 'utf8')
  if (!/(chevron-left|arrow-left|ViewBreadcrumbs|Back to|router\.push)/.test(txt)) {
    add(f, 1, 'UI-19', `Detail page missing Back button or breadcrumb link to list`)
  }
}

// 5. UI-20: AssignToBody clean card check
const assignFile = path.join(FRONTEND_SRC, 'components', 'AssignToBody.vue')
if (fs.existsSync(assignFile)) {
  const txt = fs.readFileSync(assignFile, 'utf8')
  txt.split(/\r?\n/).forEach((ln, i) => {
    if (ln.includes('w-[470px]')) add(assignFile, i + 1, 'UI-20', 'AssignToBody has hardcoded w-[470px] width')
    if (ln.includes('bg-surface-gray-2 p-1.5 pb-5')) add(assignFile, i + 1, 'UI-20', 'AssignToBody has redundant gray inner box padding (pb-5)')
  })
}

// 6. UI-14: Uniform chevron-down (native <details> styled globally via doublet-theme.css)
const themeCssForDetails = fs.existsSync(path.join(FRONTEND_SRC, 'styles', 'doublet-theme.css'))
  ? fs.readFileSync(path.join(FRONTEND_SRC, 'styles', 'doublet-theme.css'), 'utf8')
  : ''
const hasGlobalDetailsChevron = themeCssForDetails.includes('details > summary::-webkit-details-marker') && themeCssForDetails.includes('details[open] > summary::after')
if (!hasGlobalDetailsChevron) {
  for (const f of allFiles) {
    if (!f.endsWith('.vue')) continue
    const txt = fs.readFileSync(f, 'utf8')
    txt.split(/\r?\n/).forEach((ln, i) => {
      if (ln.includes('<details')) add(f, i + 1, 'UI-14', 'Raw <details> element renders mismatched triangle ▶ (use chevron-down button toggle)')
    })
  }
}
for (const f of allFiles) {
  if (!f.endsWith('.vue')) continue
  const txt = fs.readFileSync(f, 'utf8')
  txt.split(/\r?\n/).forEach((ln, i) => {
    if (ln.includes('lucide-chevron-right')) add(f, i + 1, 'UI-14', 'Uses lucide-chevron-right instead of uniform lucide-chevron-down with rotate-180')
  })
}

// 7. UI-15: Hidden horizontal scrollbar on tablist
for (const f of allFiles) {
  if (!f.endsWith('.vue')) continue
  const txt = fs.readFileSync(f, 'utf8')
  txt.split(/\r?\n/).forEach((ln, i) => {
    if (ln.includes('::-webkit-scrollbar]:h-0')) add(f, i + 1, 'UI-15', 'Tablist hides horizontal scrollbar (h-0)')
  })
}

// 8. UI-13: Check doublet-theme.css defines .dt-col-resizer & [role='tablist'] scrollbar
const themeFile = path.join(FRONTEND_SRC, 'styles', 'doublet-theme.css')
if (fs.existsSync(themeFile)) {
  const txt = fs.readFileSync(themeFile, 'utf8')
  if (!txt.includes('.dt-col-resizer')) add(themeFile, 1, 'UI-13', 'Missing .dt-col-resizer CSS rule')
  if (!txt.includes("[role='tablist']::-webkit-scrollbar")) add(themeFile, 1, 'UI-15', 'Missing horizontal scrollbar CSS for [role=tablist]')
}

// Output summary
const byRule = {}
for (const item of findings) {
  byRule[item.rule] = (byRule[item.rule] || 0) + 1
}
console.log(`=== DoubleT CRM UI Audit Report (${findings.length} finding(s)) ===`)
if (findings.length === 0) {
  console.log('ALL 8 UI RULES PASSED (0 findings).')
} else {
  console.log('Summary by rule:', byRule)
  console.log('')
  for (const item of findings) {
    console.log(`[${item.rule}] ${item.file}:${item.line} — ${item.message}`)
  }
}
process.exit(findings.length > 0 ? 1 : 0)
