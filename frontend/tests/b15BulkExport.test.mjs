import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'

import {
  BULK_ACTION_DOCTYPES,
  MAX_BULK_RECORDS,
  canShowBulkAssignOwner,
  canShowBulkDelete,
  formatBulkResultSummary,
  normalizeSelectedNames,
  requiresLostReason,
  statusActionLabel,
  toggleAllSelectionItems,
  toggleSelectionItem,
  validateBulkSelectionCount,
} from '../src/utils/bulkActions.js'
import {
  PROFILE_EXPORT_DOCTYPES,
  buildProfileExportFilename,
  buildProfileExportUrl,
} from '../src/utils/profileExport.js'

const bulkBarSource = readFileSync(
  new URL('../src/components/BulkActionBar.vue', import.meta.url),
  'utf8',
)
const useBulkActionsSource = readFileSync(
  new URL('../src/composables/useBulkActions.js', import.meta.url),
  'utf8',
)
const profileExportMenuSource = readFileSync(
  new URL('../src/components/ProfileExportMenu.vue', import.meta.url),
  'utf8',
)
const leadsViewSource = readFileSync(
  new URL('../src/pages/LeadsView.vue', import.meta.url),
  'utf8',
)
const dealsViewSource = readFileSync(
  new URL('../src/pages/DealsView.vue', import.meta.url),
  'utf8',
)
const tasksViewSource = readFileSync(
  new URL('../src/pages/Tasks.vue', import.meta.url),
  'utf8',
)
const contactDetailSource = readFileSync(
  new URL('../src/pages/ContactDetailView.vue', import.meta.url),
  'utf8',
)
const entityDetailSource = readFileSync(
  new URL('../src/pages/DoubleTEntityDetail.vue', import.meta.url),
  'utf8',
)

test('bulkActions helpers normalize selections, enforce 100 limit, and gate Delete by role', () => {
  assert.deepEqual(BULK_ACTION_DOCTYPES, ['DoubleT Lead', 'DoubleT Deal', 'DoubleT Task'])
  assert.equal(MAX_BULK_RECORDS, 100)

  const setInput = new Set(['L-1', 'L-2', 'L-1', ''])
  assert.deepEqual(normalizeSelectedNames(setInput), ['L-1', 'L-2'])

  assert.equal(validateBulkSelectionCount([]).valid, false)
  assert.equal(validateBulkSelectionCount(['A', 'B']).valid, true)
  const over = Array.from({ length: 101 }, (_, i) => `REC-${i}`)
  const overCheck = validateBulkSelectionCount(over)
  assert.equal(overCheck.valid, false)
  assert.match(overCheck.reason, /100/)

  // Sales User cannot see Delete or Assign Owner; Admin/Manager with perms can
  assert.equal(canShowBulkDelete({ can_delete: false }), false)
  assert.equal(canShowBulkDelete({ can_delete: true }), true)
  assert.equal(canShowBulkAssignOwner({ can_assign_owner: false }), false)
  assert.equal(canShowBulkAssignOwner({ can_assign_owner: true }), true)

  assert.equal(statusActionLabel('DoubleT Lead'), 'Update Status')
  assert.equal(statusActionLabel('DoubleT Deal'), 'Update Stage')
  assert.equal(
    requiresLostReason('DoubleT Deal', [{ value: 'Lost', stage_type: 'LOST' }], 'Lost'),
    true,
  )
  assert.equal(
    requiresLostReason('DoubleT Deal', [{ value: 'Won', stage_type: 'WON' }], 'Won'),
    false,
  )

  const summary = formatBulkResultSummary({
    total: 3,
    succeeded: 2,
    failed: 1,
    errors: [{ name: 'L-3', reason: 'Permission denied' }],
  })
  assert.equal(summary.hasErrors, true)
  assert.equal(summary.succeeded, 2)
  assert.equal(summary.failed, 1)
  assert.equal(summary.errors[0].name, 'L-3')

  let sel = toggleSelectionItem([], 'T-1', true)
  sel = toggleSelectionItem(sel, 'T-2', true)
  sel = toggleSelectionItem(sel, 'T-1', false)
  assert.deepEqual(sel, ['T-2'])
  assert.deepEqual(toggleAllSelectionItems(['T-2'], ['T-1', 'T-2', 'T-3'], true), [
    'T-2',
    'T-1',
    'T-3',
  ])
  assert.deepEqual(toggleAllSelectionItems(['T-1', 'T-2', 'T-3'], ['T-1', 'T-3'], false), ['T-2'])
})

test('profileExport helpers build safe download URLs and filenames for Contact & Company', () => {
  assert.deepEqual(PROFILE_EXPORT_DOCTYPES, ['DoubleT Contact', 'DoubleT Company'])

  const xlsxUrl = buildProfileExportUrl('DoubleT Contact', 'CON-001', 'xlsx')
  assert.match(xlsxUrl, /doublet_crm\.api\.profile_export\.export_profile_xlsx/)
  assert.match(xlsxUrl, /doctype=DoubleT\+Contact/)
  assert.match(xlsxUrl, /docname=CON-001/)

  const pdfUrl = buildProfileExportUrl('DoubleT Company', 'COMP/001', 'pdf')
  assert.match(pdfUrl, /doublet_crm\.api\.profile_export\.export_profile_pdf/)

  const filename = buildProfileExportFilename(
    'DoubleT Company',
    'COMP/001',
    'pdf',
    new Date(2026, 11, 18),
  )
  assert.equal(filename, 'company-COMP-001-2026-12-18.pdf')
})

test('B15 UI components use solid white z-50 overlays, role-gated Delete, and no TDZ', () => {
  // BulkActionBar solid white + z-50 + Delete gated by v-if="canDelete" + Assign Owner gated by v-if="canAssignOwner"
  assert.match(bulkBarSource, /bg-white/)
  assert.match(bulkBarSource, /style="background-color: #ffffff;"/)
  assert.match(bulkBarSource, /z-50/)
  assert.match(bulkBarSource, /v-if="canDelete"/)
  assert.match(bulkBarSource, /v-if="canAssignOwner"/)
  assert.doesNotMatch(bulkBarSource, /window\.(confirm|alert|prompt)/)

  // ProfileExportMenu solid white dropdown + z-50 + PDF & Excel options
  assert.match(profileExportMenuSource, /bg-white/)
  assert.match(profileExportMenuSource, /style="background-color: #ffffff;"/)
  assert.match(profileExportMenuSource, /z-50/)
  assert.match(profileExportMenuSource, /Export Excel \(\.xlsx\)/)
  assert.match(profileExportMenuSource, /Export PDF \(\.pdf\)/)

  // Wired into Lead, Deal, Task lists and Contact & Company detail pages
  assert.match(leadsViewSource, /BulkActionBar/)
  assert.match(leadsViewSource, /:can-assign-owner="bulkOptions\.can_assign_owner"/)
  assert.match(leadsViewSource, /useBulkActions\('DoubleT Lead'/)
  assert.match(dealsViewSource, /BulkActionBar/)
  assert.match(dealsViewSource, /:can-assign-owner="bulkOptions\.can_assign_owner"/)
  assert.match(dealsViewSource, /useBulkActions\('DoubleT Deal'/)
  assert.match(tasksViewSource, /BulkActionBar/)
  assert.match(tasksViewSource, /:can-assign-owner="bulkOptions\.can_assign_owner"/)
  assert.match(tasksViewSource, /useBulkActions\(TASK_DOCTYPE/)
  assert.match(contactDetailSource, /ProfileExportMenu/)
  assert.match(entityDetailSource, /ProfileExportMenu/)

  // No TDZ in LeadsView/DealsView/Tasks: clear*Selections declared before useBulkActions call
  assert.ok(
    leadsViewSource.indexOf('function clearLeadSelections') <
      leadsViewSource.indexOf("useBulkActions('DoubleT Lead'"),
  )
  assert.ok(
    dealsViewSource.indexOf('function clearDealSelections') <
      dealsViewSource.indexOf("useBulkActions('DoubleT Deal'"),
  )
  assert.ok(
    dealsViewSource.indexOf('const rawDeals =') < dealsViewSource.indexOf('watch('),
    'DealsView.vue must declare rawDeals before immediate watch()',
  )
  assert.match(useBulkActionsSource, /doublet_crm\.api\.bulk_actions\.execute_bulk_action/)
})

test('BulkActionBar.vue and ProfileExportMenu.vue translation keys exist in vi.csv', () => {
  const csvRaw = readFileSync(
    new URL('../../doublet_crm/translations/vi.csv', import.meta.url),
    'utf8',
  )
  const dict = new Set()
  for (const line of csvRaw.replace(/^\uFEFF/, '').split(/\r?\n/)) {
    if (!line.trim()) continue
    if (line.startsWith('"')) {
      let key = ''
      for (let i = 1; i < line.length; i++) {
        if (line[i] === '"' && line[i + 1] === '"') {
          key += '"'
          i++
        } else if (line[i] === '"') {
          break
        } else {
          key += line[i]
        }
      }
      dict.add(key)
    } else {
      dict.add(line.split(',')[0])
    }
  }
  const re = /(?<!\w)__\(\s*(['"])((?:\\.|(?!\1).)*?)\1/g
  const missing = []
  for (const [name, src] of [
    ['BulkActionBar.vue', bulkBarSource],
    ['ProfileExportMenu.vue', profileExportMenuSource],
  ]) {
    for (const m of src.matchAll(re)) {
      const k = m[2].replace(/\\'/g, "'").replace(/\\"/g, '"')
      if (k && !dict.has(k)) missing.push(`${name}: ${k}`)
    }
  }
  assert.deepEqual(missing, [], `Missing vi.csv keys:\n${missing.join('\n')}`)
})

test('all B15 Vue SFCs and composables import every Vue Composition API helper they call', () => {
  const files = [
    '../src/pages/DealsView.vue',
    '../src/pages/LeadsView.vue',
    '../src/pages/Tasks.vue',
    '../src/components/ListViews/FrappeLeadsListView.vue',
    '../src/components/ListViews/FrappeDealsListView.vue',
    '../src/pages/ContactDetailView.vue',
    '../src/pages/DoubleTEntityDetail.vue',
    '../src/components/BulkActionBar.vue',
    '../src/components/ProfileExportMenu.vue',
    '../src/composables/useBulkActions.js',
  ]
  const vueApis = [
    'ref',
    'computed',
    'watch',
    'watchEffect',
    'onMounted',
    'onBeforeUnmount',
    'nextTick',
    'reactive',
  ]

  for (const rel of files) {
    const src = readFileSync(new URL(rel, import.meta.url), 'utf8')
    const script = rel.endsWith('.vue')
      ? src.match(/<script\b[^>]*>([\s\S]*?)<\/script>/)?.[1] || ''
      : src
    const imported = new Set()
    for (const m of script.matchAll(/import\s*\{([^}]*)\}\s*from\s*['"]vue['"]/g)) {
      for (const part of m[1].split(',')) {
        const name = part.trim().split(/\s+as\s+/).pop().trim()
        if (name) imported.add(name)
      }
    }
    const missing = vueApis.filter((api) => {
      const callRe = new RegExp(`(?<![.\\w])${api}\\s*\\(`)
      return callRe.test(script) && !imported.has(api)
    })
    assert.deepEqual(missing, [], `${rel} is missing Vue imports: ${missing.join(', ')}`)
  }
})
