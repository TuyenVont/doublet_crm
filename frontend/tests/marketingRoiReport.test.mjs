import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'

const reportSrc = readFileSync(
  new URL('../src/components/Reports/MarketingRoiReport.vue', import.meta.url),
  'utf8',
)
const reportsPageSrc = readFileSync(
  new URL('../src/pages/ReportsPage.vue', import.meta.url),
  'utf8',
)

test('MarketingRoiReport wires backend endpoint, export CSV filters, and safe zero-cost N/A formatting', () => {
  assert.match(reportSrc, /doublet_crm\.reports\.get_marketing_roi_journey/)
  assert.match(reportSrc, /report-key="marketing-roi"/)
  assert.match(reportSrc, /:export-filters="appliedFilters \|\| \{\}"/)
  assert.match(reportSrc, /function formatRoasSafe\(value\)[\s\S]*?!Number\.isFinite\(Number\(value\)\)\) return 'N\/A'/)
  assert.match(reportSrc, /function formatRoiSafe\(value\)[\s\S]*?!Number\.isFinite\(Number\(value\)\)\) return 'N\/A'/)
  assert.match(reportsPageSrc, /'marketing-roi': MarketingRoiReport/)
})

test('MarketingRoiReport enforces DoubleT UI standards: tabular-nums, overflow-x-auto, solid white dropdowns, responsive grid', () => {
  assert.match(reportSrc, /tabular-nums/)
  assert.match(reportSrc, /overflow-x-auto/)
  assert.match(reportSrc, /background-color: #ffffff/)
  assert.match(reportSrc, /grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4/)
  assert.match(reportSrc, /Acquisition|journeyStages/)
})
