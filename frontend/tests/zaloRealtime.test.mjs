import assert from 'node:assert/strict'
import test from 'node:test'

import { isZaloAccessError, loadZaloHistory, mergeZaloRows } from '../src/utils/zaloInbox.js'

const rows = (...names) => names.map(name => ({ name }))

test('overlapping history and repeated refresh preserve order with one row per ID', () => {
  const merged = mergeZaloRows(rows('first', 'second'), [{ name: 'second', content: 'updated' }, ...rows('third')])
  assert.deepEqual(merged.map(row => row.name), ['first', 'second', 'third'])
  assert.equal(merged[1].content, 'updated')
  assert.deepEqual(mergeZaloRows(merged, merged), merged)
})

test('reconnect fills all pages between the newest page and the loaded history boundary', async () => {
  const requests = []
  const pages = new Map([
    [undefined, { messages: rows('7', '8', '9'), has_more: true }],
    ['7', { messages: rows('4', 'late-between-pages', '6'), has_more: true }],
    ['4', { messages: rows('1', '2', '3'), has_more: true }],
  ])
  const history = await loadZaloHistory(async (before) => {
    requests.push(before)
    return { ...pages.get(before), can_reply: true }
  }, '2')

  assert.deepEqual(requests, [undefined, '7', '4'])
  assert.deepEqual(history.messages.map(row => row.name), ['1', '2', '3', '4', 'late-between-pages', '6', '7', '8', '9'])
  assert.equal(history.has_more, true)
  assert.equal(history.can_reply, true)
})

test('permission rejection while filling reconnect history is propagated', async () => {
  const denial = Object.assign(new Error('Denied'), { status: 403 })
  await assert.rejects(
    loadZaloHistory(async (before) => {
      if (before) throw denial
      return { messages: rows('new'), has_more: true, can_reply: true }
    }, 'old'),
    denial,
  )
  assert.equal(isZaloAccessError(denial), true)
  assert.equal(isZaloAccessError({ exc_type: 'PermissionError' }), true)
  assert.equal(isZaloAccessError({ status: 503 }), false)
})


test('Frappe UI authorization errors clear access while a server error remains retryable', () => {
  for (const httpStatusCode of [401, 403, 404, '403']) {
    assert.equal(isZaloAccessError({ httpStatusCode }), true)
  }
  assert.equal(isZaloAccessError({ httpStatusCode: 503, status: 403, exc_type: 'PermissionError' }), false)
  assert.equal(isZaloAccessError({ status: 500, exc_type: 'DoesNotExistError' }), false)
  assert.equal(isZaloAccessError(new TypeError('Network unavailable')), false)
})
