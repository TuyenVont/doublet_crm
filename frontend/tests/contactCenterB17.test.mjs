import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import test from 'node:test'
import { fileURLToPath } from 'node:url'
import { compileScript, parse } from '@vue/compiler-sfc'
import { effectScope } from 'vue'

import {
  WEEKDAY_CODES,
  formatCsatStars,
  formatSlaDuration,
  isValidCsatRating,
  slaBadgeMeta,
  toggleWeekday,
  validateContactCenterSettingsDraft,
} from '../src/utils/contactCenterQueueSla.js'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)
const repoRoot = path.resolve(__dirname, '..', '..')

test('formatSlaDuration and slaBadgeMeta classify on_track, warning, breached and inactive threads', () => {
  assert.equal(formatSlaDuration(null), '—')
  assert.equal(formatSlaDuration(45), '< 1m')
  assert.equal(formatSlaDuration(900), '15m')
  assert.equal(formatSlaDuration(3900), '1h 5m')

  assert.equal(slaBadgeMeta({ sla_status: null }), null)

  const onTrack = slaBadgeMeta({ sla_status: 'on_track', sla_remaining_seconds: 1200, sla_overdue_seconds: 0 })
  assert.equal(onTrack.labelKey, 'On track')
  assert.equal(onTrack.duration, '20m')
  assert.equal(onTrack.isOverdue, false)

  const warning = slaBadgeMeta({ sla_status: 'warning', sla_remaining_seconds: 480, sla_overdue_seconds: 0 })
  assert.equal(warning.labelKey, 'SLA Warning')
  assert.equal(warning.duration, '8m')
  assert.equal(warning.isOverdue, false)

  const breached = slaBadgeMeta({ sla_status: 'breached', sla_remaining_seconds: 0, sla_overdue_seconds: 720 })
  assert.equal(breached.labelKey, 'SLA Breached')
  assert.equal(breached.duration, '12m')
  assert.equal(breached.isOverdue, true)
})

test('CSAT rating validator and star formatter enforce 1-5 integer bounds', () => {
  assert.equal(isValidCsatRating(1), true)
  assert.equal(isValidCsatRating(5), true)
  assert.equal(isValidCsatRating(0), false)
  assert.equal(isValidCsatRating(6), false)
  assert.equal(isValidCsatRating(4.5), false)
  assert.equal(isValidCsatRating(true), false)

  assert.equal(formatCsatStars(5), '★★★★★')
  assert.equal(formatCsatStars(3), '★★★☆☆')
  assert.equal(formatCsatStars(0), '')
})

test('toggleWeekday preserves canonical Mon..Sun ordering', () => {
  assert.deepEqual(WEEKDAY_CODES, ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'])
  const withSunAndSat = toggleWeekday(toggleWeekday(['Tue', 'Thu'], 'Sun'), 'Mon')
  assert.deepEqual(withSunAndSat, ['Mon', 'Tue', 'Thu', 'Sun'])
  assert.deepEqual(toggleWeekday(withSunAndSat, 'Tue'), ['Mon', 'Thu', 'Sun'])
})

test('validateContactCenterSettingsDraft checks SLA thresholds, business hours and auto-reply message', () => {
  const valid = {
    frt_warning_minutes: 15,
    frt_breach_minutes: 30,
    business_hours_timezone: 'Asia/Ho_Chi_Minh',
    work_start_time: '08:30',
    work_end_time: '17:30',
    enable_auto_reply: true,
    auto_reply_message: 'Out of office message',
  }
  assert.equal(validateContactCenterSettingsDraft(valid), '')
  assert.match(
    validateContactCenterSettingsDraft({ ...valid, frt_breach_minutes: 15 }),
    /Breach Threshold must be greater/,
  )
  assert.match(
    validateContactCenterSettingsDraft({ ...valid, work_start_time: '18:00', work_end_time: '08:30' }),
    /Work End Time must be later/,
  )
  assert.match(
    validateContactCenterSettingsDraft({ ...valid, enable_auto_reply: true, auto_reply_message: '   ' }),
    /Out-of-Hours Auto-Reply Message/,
  )
})

test('all B17 Contact Center Vue files have every __() literal present in vi.csv', () => {
  const csvRaw = fs.readFileSync(path.join(repoRoot, 'doublet_crm', 'translations', 'vi.csv'), 'utf8')
  const keys = new Set(
    csvRaw
      .split(/\r?\n/)
      .filter(Boolean)
      .map((line) => {
        if (line.startsWith('"')) {
          const end = line.indexOf('",')
          return end > 0 ? line.slice(1, end).replace(/""/g, '"') : ''
        }
        return line.split(',')[0]
      }),
  )

  const b17Files = [
    'frontend/src/components/ContactCenter/ContactCenterSettingsDialog.vue',
    'frontend/src/components/ContactCenter/ConversationCsatSection.vue',
    'frontend/src/pages/ContactCenterInbox.vue',
    'frontend/src/pages/ZaloInbox.vue',
    'frontend/src/components/Zalo/ZaloConversationThread.vue',
    'frontend/src/components/Email/EmailInbox.vue',
  ]
  const callRe = /(?<!\w)__\(\s*(['"])((?:\\.|(?!\1).)*?)\1/g
  const missing = []
  for (const rel of b17Files) {
    const src = fs.readFileSync(path.join(repoRoot, rel), 'utf8')
    for (const match of src.matchAll(callRe)) {
      const k = match[2].replace(/\\'/g, "'").replace(/\\"/g, '"')
      if (k && !keys.has(k)) missing.push(`${rel}: ${k}`)
    }
  }
  assert.deepEqual(missing, [], `Missing B17 translation keys:\n${missing.join('\n')}`)
})

test('ZaloInbox setup executes cleanly without TDZ ReferenceError and initializes slaFilter from route.query', async (t) => {
  const sfcUrl = new URL('../src/pages/ZaloInbox.vue', import.meta.url)
  const parsed = parse(fs.readFileSync(sfcUrl, 'utf8'), { filename: fileURLToPath(sfcUrl) })
  assert.deepEqual(parsed.errors, [])

  const moduleURL = code => 'data:text/javascript;base64,' + Buffer.from(code).toString('base64')
  const stubComponent = moduleURL('export default {}')
  const stubRouter = moduleURL(
    'export const useRoute = () => ({ query: { sla: "breached" } }); export const useRouter = () => ({ replace: () => {} })',
  )
  const stubFrappeUi = moduleURL(
    'export const Badge = {}; export const Button = {}; export const call = async () => ({ can_read: true, conversations: [], has_more: false, total: 0, oa_options: [] })',
  )
  const stubRealtime = moduleURL(
    'export const useZaloRealtime = () => ({ connection: "connected", retry: () => {} })',
  )

  const compiled = compileScript(parsed.descriptor, { id: 'zalo-inbox-tdz-test' }).content
    .replace(/(['"])vue\1/g, JSON.stringify(import.meta.resolve('vue')))
    .replace(/(['"])vue-router\1/g, JSON.stringify(stubRouter))
    .replace(/(['"])frappe-ui\1/g, JSON.stringify(stubFrappeUi))
    .replace(/(['"])@\/utils\/zaloInbox\1/g, JSON.stringify(new URL('../src/utils/zaloInbox.js', import.meta.url).href))
    .replace(/(['"])@\/utils\/contactCenterQueueSla\1/g, JSON.stringify(new URL('../src/utils/contactCenterQueueSla.js', import.meta.url).href))
    .replace(/(['"])@\/composables\/useZaloRealtime\1/g, JSON.stringify(stubRealtime))
    .replace(/(['"])@\/components\/[^'"]+\1/g, JSON.stringify(stubComponent))

  const { default: ZaloInbox } = await import(moduleURL(compiled))
  const scope = effectScope()
  const prevTranslate = globalThis.__
  globalThis.__ = s => s
  t.after(() => {
    scope.stop()
    globalThis.__ = prevTranslate
  })

  const exposed = scope.run(() => ZaloInbox.setup({}, { emit: () => {}, expose: () => {} }))
  assert.equal(exposed.slaFilter.value, 'breached')
})
