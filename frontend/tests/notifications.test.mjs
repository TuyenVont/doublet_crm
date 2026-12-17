import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import test from 'node:test'
import { fileURLToPath } from 'node:url'
import { compileScript, parse } from '@vue/compiler-sfc'

import {
  filterNotificationItems,
  resolveNotificationLocation,
} from '../src/utils/notifications.js'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)
const repoRoot = path.resolve(__dirname, '..', '..')

test('filterNotificationItems filters all vs unread items cleanly', () => {
  const sample = [
    { name: 'n1', read: 0 },
    { name: 'n2', read: 1 },
    { name: 'n3', read: 0 },
  ]
  assert.deepEqual(filterNotificationItems(sample, 'all').map(i => i.name), ['n1', 'n2', 'n3'])
  assert.deepEqual(filterNotificationItems(sample, 'unread').map(i => i.name), ['n1', 'n3'])
})

test('resolveNotificationLocation routes Zalo OA, Email, and DoubleT CRM links accurately', () => {
  assert.deepEqual(
    resolveNotificationLocation({ document_type: 'DoubleT Conversation', document_name: 'conv-abc' }),
    { name: 'Inbox', query: { conversation: 'conv-abc' } },
  )
  assert.deepEqual(
    resolveNotificationLocation({ document_type: 'Communication', document_name: 'comm-1', thread: 'thr-9' }),
    { name: 'Inbox', query: { channel: 'email', thread: 'thr-9' } },
  )
  assert.equal(
    resolveNotificationLocation({ link: '/doublet-crm/tasks' }),
    '/tasks',
  )
  assert.equal(
    resolveNotificationLocation({ link: 'https://evil.example/phish' }),
    null,
  )
})

test('NotificationsPanel and AppSidebar compile cleanly without legacy crm.api.notifications references', () => {
  const storeSrc = fs.readFileSync(path.join(repoRoot, 'frontend/src/stores/notifications.js'), 'utf8')
  assert.doesNotMatch(storeSrc, /['"]crm\.api\.notifications/)
  assert.match(storeSrc, /doublet_crm\.api\.notifications\.get_notifications/)

  for (const rel of [
    'frontend/src/components/Layouts/NotificationsPanel.vue',
    'frontend/src/components/Layouts/AppSidebar.vue',
  ]) {
    const src = fs.readFileSync(path.join(repoRoot, rel), 'utf8')
    const parsed = parse(src, { filename: rel })
    assert.deepEqual(parsed.errors, [])
    const compiled = compileScript(parsed.descriptor, { id: rel })
    assert.ok(compiled.content.length > 0)
  }
})

test('all NotificationsPanel __() literals are present in vi.csv', () => {
  const csvRaw = fs.readFileSync(path.join(repoRoot, 'doublet_crm/translations/vi.csv'), 'utf8')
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
  const src = fs.readFileSync(
    path.join(repoRoot, 'frontend/src/components/Layouts/NotificationsPanel.vue'),
    'utf8',
  )
  const callRe = /(?<!\w)__\(\s*(['"])((?:\\.|(?!\1).)*?)\1/g
  const missing = []
  for (const match of src.matchAll(callRe)) {
    const k = match[2].replace(/\\'/g, "'").replace(/\\"/g, '"')
    if (k && !keys.has(k)) missing.push(k)
  }
  assert.deepEqual(missing, [], `Missing NotificationsPanel translation keys:\n${missing.join('\n')}`)
})
