import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import test from 'node:test'
import { fileURLToPath } from 'node:url'

import {
  AUDIT_LOG_DOCTYPES,
  buildAuditLogExportFilename,
  buildAuditLogExportUrl,
  buildAuditLogQueryParams,
  formatAuditTimestamp,
  formatAuditValue,
  getChangeTypeMeta,
} from '../src/utils/auditLog.js'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)
const repoRoot = path.resolve(__dirname, '..', '..')

test('formatAuditTimestamp formats Frappe datetime and Date to dd/mm/yyyy HH:mm', () => {
  assert.equal(formatAuditTimestamp('2026-12-18 09:05:42'), '18/12/2026 09:05')
  assert.equal(formatAuditTimestamp('2026-01-03T17:45:12.123456'), '03/01/2026 17:45')
  assert.equal(formatAuditTimestamp('18/12/2026 14:30'), '18/12/2026 14:30')
  assert.equal(formatAuditTimestamp(new Date(2026, 11, 18, 8, 7)), '18/12/2026 08:07')
  assert.equal(formatAuditTimestamp(''), '—')
  assert.equal(formatAuditTimestamp(null), '—')
})

test('formatAuditValue and getChangeTypeMeta handle empty values and child table diffs', () => {
  const t = (msg) => `[vi] ${msg}`
  assert.deepEqual(formatAuditValue('', t), { text: '[vi] (Empty)', isEmpty: true })
  assert.deepEqual(formatAuditValue(null, t), { text: '[vi] (Empty)', isEmpty: true })
  assert.deepEqual(formatAuditValue('0', t), { text: '0', isEmpty: false })
  assert.deepEqual(formatAuditValue('QUALIFIED', t), { text: 'QUALIFIED', isEmpty: false })

  assert.equal(getChangeTypeMeta('changed', t).label, '[vi] Changed')
  assert.equal(getChangeTypeMeta('row_added', t).label, '[vi] Added row')
  assert.equal(getChangeTypeMeta('row_removed', t).label, '[vi] Removed row')
  assert.equal(getChangeTypeMeta('row_changed', t).label, '[vi] Updated row')
})

test('buildAuditLogQueryParams and buildAuditLogExportUrl build clean endpoints under doublet_crm.api.audit_log', () => {
  assert.equal(AUDIT_LOG_DOCTYPES.length, 6)
  const params = buildAuditLogQueryParams({
    doctype: 'DoubleT Deal',
    docname: 'DEAL-0001',
    fieldname: 'stage',
    actor: 'sales@example.com',
    limit: 30,
    offset: 30,
  })
  assert.deepEqual(params, {
    doctype: 'DoubleT Deal',
    docname: 'DEAL-0001',
    fieldname: 'stage',
    actor: 'sales@example.com',
    limit: 30,
    offset: 30,
  })

  const url = buildAuditLogExportUrl({
    doctype: 'DoubleT Quotation',
    docname: 'QUO-00001',
    fieldname: 'items.quantity',
  })
  assert.ok(url.startsWith('/api/method/doublet_crm.api.audit_log.export_record_audit_log_xlsx?'))
  assert.match(url, /doctype=DoubleT\+Quotation/)
  assert.match(url, /docname=QUO-00001/)
  assert.match(url, /fieldname=items\.quantity/)
  assert.match(url, /download=1/)
  assert.equal(
    buildAuditLogExportFilename('DoubleT Order', 'ORD-00001', new Date(2026, 11, 18)),
    'audit-log-doublet-order-ORD-00001-2026-12-18.xlsx',
  )
})

test('AuditLogPanel is integrated into all 6 core detail views with solid white controls', () => {
  const panelSrc = fs.readFileSync(
    path.join(repoRoot, 'frontend/src/components/AuditLogPanel.vue'),
    'utf8',
  )
  assert.match(panelSrc, /doublet_crm\.api\.audit_log\.get_record_audit_log/)
  assert.match(panelSrc, /background-color:\s*#ffffff;/)
  assert.match(panelSrc, /bg-white/)
  assert.doesNotMatch(panelSrc, /['"`]crm\.api\./)

  const integrations = [
    ['frontend/src/pages/FrappeLead.vue', /doctype="DoubleT Lead"/],
    ['frontend/src/pages/DealDetailView.vue', /doctype="DoubleT Deal"/],
    ['frontend/src/pages/ContactDetailView.vue', /doctype="DoubleT Contact"/],
    ['frontend/src/pages/DoubleTEntityDetail.vue', /:doctype="doctype"/],
    ['frontend/src/pages/CompanyDetailView.vue', /DoubleTEntityDetail\s+kind="Company"/],
    ['frontend/src/pages/QuotationForm.vue', /doctype="DoubleT Quotation"/],
    ['frontend/src/pages/OrderForm.vue', /doctype="DoubleT Order"/],
  ]

  for (const [rel, pattern] of integrations) {
    const src = fs.readFileSync(path.join(repoRoot, rel), 'utf8')
    assert.match(src, pattern, `${rel} missing expected integration pattern`)
    if (!rel.endsWith('CompanyDetailView.vue')) {
      assert.match(src, /import AuditLogPanel from '@\/components\/AuditLogPanel\.vue'|import AuditLogPanel from "@\/components\/AuditLogPanel\.vue"/, `${rel} missing AuditLogPanel import`)
      assert.match(src, /<AuditLogPanel/, `${rel} missing <AuditLogPanel>`)
      assert.match(src, /Audit Log/, `${rel} missing Audit Log tab`)
    }
  }
})

test('static check: Vue Composition API imports are complete in AuditLogPanel and all 6 detail views', () => {
  const vueFiles = [
    'frontend/src/components/AuditLogPanel.vue',
    'frontend/src/pages/FrappeLead.vue',
    'frontend/src/pages/DealDetailView.vue',
    'frontend/src/pages/ContactDetailView.vue',
    'frontend/src/pages/DoubleTEntityDetail.vue',
    'frontend/src/pages/QuotationForm.vue',
    'frontend/src/pages/OrderForm.vue',
  ]
  const vueApis = ['ref', 'reactive', 'computed', 'watch', 'onMounted', 'onBeforeUnmount', 'nextTick', 'defineComponent', 'h']

  for (const rel of vueFiles) {
    const src = fs.readFileSync(path.join(repoRoot, rel), 'utf8')
    const scriptMatch = src.match(/<script setup>([\s\S]*?)<\/script>/)
    assert.ok(scriptMatch, `${rel} missing <script setup>`)
    const script = scriptMatch[1]
    const importMatch = script.match(/import\s*\{([^}]*)\}\s*from\s*['"]vue['"]/)
    assert.ok(importMatch, `${rel} missing vue import`)
    const imported = new Set(
      importMatch[1]
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean),
    )

    for (const api of vueApis) {
      const usageRegex = new RegExp(`(?<!\\.|\\w)${api}\\s*\\(`)
      if (usageRegex.test(script)) {
        assert.ok(imported.has(api), `${rel} uses ${api}() without importing it from 'vue'`)
      }
    }
  }
})
