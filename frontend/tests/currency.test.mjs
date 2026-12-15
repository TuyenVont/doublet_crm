import assert from 'node:assert/strict'
import test from 'node:test'

import {
  convertPreview,
  formatMoney,
  getBaseCurrency,
  getCurrencyPrecision,
  getCurrencyStep,
  roundMoney,
} from '../src/utils/currency.js'

test('VND formats with 0 decimals and USD formats with 2 decimals', () => {
  assert.equal(getBaseCurrency(), 'VND')
  assert.equal(getCurrencyPrecision('VND'), 0)
  assert.equal(getCurrencyPrecision('USD'), 2)
  assert.equal(getCurrencyStep('VND'), '1')
  assert.equal(getCurrencyStep('USD'), '0.01')
  assert.equal(roundMoney(1250000.6, 'VND'), 1250001)
  assert.equal(roundMoney(49.995, 'USD'), 50)
  assert.match(formatMoney(1250000, 'VND'), /1\.250\.000/)
  assert.equal(formatMoney(49.5, 'USD'), '$49.50')
})

test('convertPreview converts two-way using explicit rate', () => {
  assert.equal(convertPreview(100, 'USD', 'VND', 25000), 2500000)
  assert.equal(convertPreview(2500000, 'VND', 'USD', 0.00004), 100)
})
