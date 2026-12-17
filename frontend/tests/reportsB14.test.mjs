import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'

import {
  COMPARISON_MODES,
  downloadBase64File,
  formatLastSentAt,
  formatPctBadge,
  formatPeriodRange,
  parseRecipientEmails,
  pctBadgeClass,
} from '../src/utils/periodComparison.js'
import { formatDisplayDate, formatDisplayDateTime, parseDisplayDate } from '../src/utils/reportFilters.js'

const periodCompSource = readFileSync(
  new URL('../src/components/Reports/PeriodComparisonReport.vue', import.meta.url),
  'utf8',
)
const scheduledPanelSource = readFileSync(
  new URL('../src/components/Reports/ScheduledReportsPanel.vue', import.meta.url),
  'utf8',
)
const filtersSource = readFileSync(
  new URL('../src/components/Reports/ReportsFilters.vue', import.meta.url),
  'utf8',
)
const reportsPageSource = readFileSync(
  new URL('../src/pages/ReportsPage.vue', import.meta.url),
  'utf8',
)
const routerSource = readFileSync(
  new URL('../src/router.js', import.meta.url),
  'utf8',
)

test('dd/mm/yyyy and dd/mm/yyyy HH:mm formatters handle report and scheduled timestamps', () => {
  assert.equal(formatDisplayDate('2026-02-28'), '28/02/2026')
  assert.equal(parseDisplayDate('28/02/2026'), '2026-02-28')
  assert.equal(formatDisplayDateTime('2026-12-18 08:30:12'), '18/12/2026 08:30')
  assert.equal(formatPeriodRange({ start_date: '2026-11-01', end_date: '2026-11-30' }), '01/11/2026 – 30/11/2026')
  assert.equal(formatLastSentAt('2026-12-18 08:00:00'), '18/12/2026 08:00')
  assert.equal(formatLastSentAt(null), '—')
})

test('period comparison badge formatting handles zero-previous, up, down, and unavailable cleanly', () => {
  assert.equal(COMPARISON_MODES.length, 3)
  assert.deepEqual(formatPctBadge({ pct_change: 25.5, trend_label: 'up' }), { text: '+25.5%', tone: 'up' })
  assert.deepEqual(formatPctBadge({ pct_change: -12.3, trend_label: 'down' }), { text: '-12.3%', tone: 'down' })
  assert.deepEqual(formatPctBadge({ pct_change: null, trend_label: 'new' }), { text: 'New', tone: 'new' })
  assert.deepEqual(formatPctBadge({ pct_change: null, trend_label: 'flat' }), { text: 'N/A', tone: 'neutral' })
  assert.deepEqual(formatPctBadge({ pct_change: null, trend_label: 'unavailable' }), { text: 'Unavailable', tone: 'neutral' })
  assert.match(pctBadgeClass('up'), /green/)
  assert.match(pctBadgeClass('down'), /red/)
})

test('recipient email parser validates and deduplicates comma/newline lists', () => {
  const res = parseRecipientEmails('a@example.com, b@example.com\nA@example.com; bad-email')
  assert.deepEqual(res.valid, ['a@example.com', 'b@example.com'])
  assert.deepEqual(res.invalid, ['bad-email'])
})

test('B14 components preserve PR #79 dd/mm/yyyy, lg:items-start, solid white modals, and RBAC gates', () => {
  // PR #79 alignment & date format preserved
  assert.match(filtersSource, /placeholder="dd\/mm\/yyyy"/)
  assert.match(filtersSource, /lg:items-start/)

  // Period Comparison wiring + high-contrast active pill + Export Excel
  assert.match(routerSource, /path: 'period-comparison'/)
  assert.match(reportsPageSource, /PeriodComparisonReport/)
  assert.match(reportsPageSource, /ScheduledReportsPanel/)
  assert.match(periodCompSource, /doublet_crm\.reports\.get_period_comparison/)
  assert.match(periodCompSource, /doublet_crm\.report_tools\.export_report_xlsx/)
  assert.match(periodCompSource, /Export Excel/)
  assert.match(periodCompSource, /export-format="xlsx"/)
  assert.match(periodCompSource, /border-gray-900 bg-gray-200\/80 font-semibold text-gray-900/)
  assert.doesNotMatch(periodCompSource, /bg-ink-gray-9/)
  assert.equal(typeof downloadBase64File, 'function')

  // Scheduled Reports solid white z-50 modals, no native confirm/alert, RBAC UI gate, Excel default
  assert.match(scheduledPanelSource, /bg-white/)
  assert.match(scheduledPanelSource, /style="background-color: #ffffff;"/)
  assert.match(scheduledPanelSource, /z-50/)
  assert.doesNotMatch(scheduledPanelSource, /window\.(confirm|alert|prompt)/)
  assert.match(scheduledPanelSource, /Only Administrators and Sales Managers can configure or send scheduled email reports/)
  assert.match(scheduledPanelSource, /doublet_crm\.api\.scheduled_reports\.send_test_now/)
  assert.match(scheduledPanelSource, /Excel \(\.xlsx\)/)
})
