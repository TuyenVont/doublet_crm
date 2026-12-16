import test from 'node:test'
import assert from 'node:assert/strict'

import {
  EMAIL_TEMPLATE_CATEGORIES,
  QUICK_REPLY_CATEGORIES,
  QUICK_REPLY_CHANNELS,
  TEMPLATE_PLACEHOLDERS,
  extractSlashQuery,
  filterQuickReplies,
  insertTextAtCursor,
  needsOverwriteConfirm,
} from '../src/utils/messageTemplates.js'

test('extractSlashQuery detects /shortcut at start or after whitespace', () => {
  assert.deepEqual(extractSlashQuery('/', 1), { query: '', start: 0, end: 1 })
  assert.deepEqual(extractSlashQuery('/baogia', 7), { query: 'baogia', start: 0, end: 7 })
  assert.deepEqual(extractSlashQuery('Chao anh /gia-2', 15), { query: 'gia-2', start: 9, end: 15 })
  assert.equal(extractSlashQuery('https://example.com/path', 24), null)
  assert.equal(extractSlashQuery('hello world', 11), null)
})

test('insertTextAtCursor replaces slash token or inserts at cursor with spacing', () => {
  const replaced = insertTextAtCursor('Chao anh /bg', 12, 'Gia san pham la 100k', { start: 9, end: 12 })
  assert.equal(replaced.text, 'Chao anh Gia san pham la 100k')
  assert.equal(replaced.cursor, 'Chao anh Gia san pham la 100k'.length)

  const inserted = insertTextAtCursor('Xin chao', 8, 'ban nhe')
  assert.equal(inserted.text, 'Xin chao ban nhe')
  assert.equal(inserted.cursor, 'Xin chao ban nhe'.length)

  const middle = insertTextAtCursor('A  B', 2, 'X')
  assert.equal(middle.text, 'A X B')
})

test('needsOverwriteConfirm checks subject and body', () => {
  assert.equal(needsOverwriteConfirm('', ''), false)
  assert.equal(needsOverwriteConfirm('   ', '\n'), false)
  assert.equal(needsOverwriteConfirm('Subject', ''), true)
  assert.equal(needsOverwriteConfirm('', 'Body text'), true)
})

test('filterQuickReplies matches title, shortcut, or content', () => {
  const items = [
    { name: '1', title: 'Chao khach', shortcut: 'chao', content: 'Xin chao quy khach' },
    { name: '2', title: 'Bao gia', shortcut: 'baogia', content: 'Gui anh bang gia' },
  ]
  assert.equal(filterQuickReplies(items, '/bao').length, 1)
  assert.equal(filterQuickReplies(items, 'xin chao').length, 1)
  assert.equal(filterQuickReplies(items, '').length, 2)
  assert.ok(TEMPLATE_PLACEHOLDERS.length >= 10)
  assert.ok(EMAIL_TEMPLATE_CATEGORIES.includes('Quotation'))
  assert.ok(QUICK_REPLY_CHANNELS.includes('Zalo OA'))
  assert.ok(QUICK_REPLY_CATEGORIES.includes('Greeting'))
})
