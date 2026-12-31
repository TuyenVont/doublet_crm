import assert from 'node:assert/strict'
import test from 'node:test'

import {
  COLUMN_WIDTHS_STORAGE_PREFIX,
  clampColumnWidth,
  clearColumnWidths,
  columnWidthsStorageKey,
  loadColumnWidths,
  saveColumnWidths,
} from '../src/utils/columnWidths.js'

function createMemoryStorage() {
  const store = new Map()
  return {
    getItem: (k) => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => store.set(k, String(v)),
    removeItem: (k) => store.delete(k),
    dump: () => Object.fromEntries(store.entries()),
  }
}

test('columnWidthsStorageKey uses dt_col_widths_<viewKey> prefix', () => {
  assert.equal(columnWidthsStorageKey('quotations'), `${COLUMN_WIDTHS_STORAGE_PREFIX}quotations`)
  assert.equal(columnWidthsStorageKey('deals'), 'dt_col_widths_deals')
})

test('clampColumnWidth respects custom min/max and handles invalid values', () => {
  assert.equal(clampColumnWidth(50, 120), 120)
  assert.equal(clampColumnWidth(999, 100, 640), 640)
  assert.equal(clampColumnWidth('185.7', 80), 186)
  assert.equal(clampColumnWidth('abc', 110), 110)
})

test('saveColumnWidths, loadColumnWidths, and clearColumnWidths persist cleanly per viewKey', () => {
  const storage = createMemoryStorage()
  const defaults = { title: 260, stage: 135, amount: 140 }

  assert.deepEqual(loadColumnWidths('deals', defaults, storage), defaults)

  saveColumnWidths('deals', { title: 320, stage: 140, amount: 155, invalid: 'NaN' }, storage)
  assert.deepEqual(loadColumnWidths('deals', defaults, storage), {
    title: 320,
    stage: 140,
    amount: 155,
  })

  // Unrelated view keeps its own defaults
  assert.deepEqual(loadColumnWidths('orders', { order: 160 }, storage), { order: 160 })

  // Corrupt JSON falls back safely to defaults
  storage.setItem('dt_col_widths_deals', '{broken-json')
  assert.deepEqual(loadColumnWidths('deals', defaults, storage), defaults)

  saveColumnWidths('deals', { title: 300 }, storage)
  clearColumnWidths('deals', storage)
  assert.deepEqual(loadColumnWidths('deals', defaults, storage), defaults)
})
