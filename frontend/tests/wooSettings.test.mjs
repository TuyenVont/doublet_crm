import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { WOO_TABS, wooTab, catalogPriceError, catalogSummary, catalogPriceSummary, priceStatusMeta, wizardCanContinue } from '../src/utils/wooSettings.js'

test('four tabs have a stable overview default and accept deep links', () => {
  assert.deepEqual(WOO_TABS, ['overview', 'catalog', 'logs', 'settings'])
  assert.equal(wooTab('catalog'), 'catalog')
  for (const invalid of [null, '', [], 'secret']) assert.equal(wooTab(invalid), 'overview')
})
test('prices distinguish zero from missing, exclude templates and preserve existing prices', () => {
  const row = { selected: true, action: 'create', source_type: 'simple' }
  for (const value of ['', ' ', '-1', '1.001', 'NaN', 'Infinity', '1e8']) assert.ok(catalogPriceError({ ...row, initial_price: value }))
  for (const value of ['0', '0.00', '50', '100.25']) assert.equal(catalogPriceError({ ...row, initial_price: value }), '')
  assert.equal(catalogPriceError({ ...row, source_type: 'variable' }), '')
  assert.equal(catalogPriceError({ ...row, action: 'update' }), '')
  assert.equal(catalogPriceError({ ...row, selected: false }), '')
})
test('result summary counts actual committed server results and separate image warnings', () => {
  assert.deepEqual(catalogSummary([{ action: 'create' }, { action: 'match', warning: 'unsafe' }, { action: 'update' }, { action: 'update' }]), { create: 1, match: 1, update: 2, warnings: 1 })
  assert.deepEqual(catalogSummary([]), { create: 0, match: 0, update: 0, warnings: 0 })
})
test('wizard permits webhook-only drafts but requires pairing, persisted identity and explicit ownership', () => {
  const base = { storeUrl: 'https://shop.test', restConsumerKey: '', restConsumerSecret: '', name: '', deliveryBaseUrl: '', executionUser: '', defaultOwner: '' }
  assert.equal(wizardCanContinue(1, base), true)
  assert.equal(wizardCanContinue(1, { ...base, restConsumerKey: 'one' }), false)
  assert.equal(wizardCanContinue(1, { ...base, restConsumerKey: 'one', restConsumerSecret: 'two' }), true)
  assert.equal(wizardCanContinue(2, base), false)
  assert.equal(wizardCanContinue(2, { ...base, name: 'existing', deliveryBaseUrl: 'https://crm.test' }), true)
  assert.equal(wizardCanContinue(3, { ...base, name: 'existing' }), false)
  assert.equal(wizardCanContinue(3, { ...base, name: 'existing', executionUser: 'user', defaultOwner: 'owner' }), true)
})
test('identity actions, sticky log actions and secret confirmation are wired to server flags', () => {
  const source = readFileSync(new URL('../src/pages/WooCommerceSettings.vue', import.meta.url), 'utf8')
  assert.match(source, /entry\.can_retry/)
  assert.match(source, /entry\.can_resolve/)
  assert.match(source, /sticky right-0 bg-surface-white/)
  assert.match(source, /v-model:open="rotateConfirm"/)
  assert.match(source, /row\.priceError = catalogPriceError\(row\)/)
  assert.match(source, /No candidate is readable by both/)
  assert.doesNotMatch(source, /localStorage|sessionStorage|window\.confirm/)
  const link = readFileSync(new URL('../src/components/Controls/Link.vue', import.meta.url), 'utf8')
  const contact = readFileSync(new URL('../src/components/Contact/DoubleTContactDataPanel.vue', import.meta.url), 'utf8')
  assert.match(contact, /query="doublet_crm\.api\.contact_owner_query"/)
  assert.match(link, /query: props\.query \|\| undefined/)
})
test('REST consumer key and secret inputs provide accessible visibility toggles without exposing saved secrets', () => {
  const source = readFileSync(new URL('../src/pages/WooCommerceSettings.vue', import.meta.url), 'utf8')
  assert.match(source, /showRestKey/)
  assert.match(source, /showRestSecret/)
  assert.match(source, /Show REST consumer key/)
  assert.match(source, /Hide REST consumer key/)
  assert.match(source, /Show REST consumer secret/)
  assert.match(source, /Hide REST consumer secret/)
  assert.match(source, /showRestKey \? 'eye-off' : 'eye'/)
  assert.match(source, /showRestSecret \? 'eye-off' : 'eye'/)
})
test('two-way price sync helpers and UI controls handle mismatch, pull and explicit push', () => {
  assert.deepEqual(priceStatusMeta('in_sync'), { label: 'In sync', theme: 'green', differs: false })
  assert.deepEqual(priceStatusMeta('crm_differs'), { label: 'Price mismatch', theme: 'orange', differs: true })
  assert.deepEqual(priceStatusMeta('woo_missing'), { label: 'Missing Woo price', theme: 'gray', differs: false })
  assert.deepEqual(
    catalogPriceSummary([{ price_updated: true }, { price_updated: false }], [{ ok: true }, { ok: false }]),
    { pricesPulled: 1, pricesPushed: 1, pushFailed: 1 }
  )
  const wooVue = readFileSync(new URL('../src/pages/WooCommerceSettings.vue', import.meta.url), 'utf8')
  assert.match(wooVue, /update_price:\s*row\.priceAction === 'pull'/)
  assert.match(wooVue, /doublet_crm\.woocommerce_catalog\.push_price/)
  assert.match(wooVue, /Read\/Write/)
  const prodVue = readFileSync(new URL('../src/pages/ProductDetailView.vue', import.meta.url), 'utf8')
  assert.match(prodVue, /doublet_crm\.woocommerce_catalog\.get_price_status/)
  assert.match(prodVue, /doublet_crm\.woocommerce_catalog\.push_price/)
  assert.doesNotMatch(prodVue, /window\.confirm/)
})
