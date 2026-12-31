import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'

const srcDir = path.resolve(import.meta.dirname, '..', 'src')

test('DealDetailView exposes Create Order button gated by permission and non-LOST stage', () => {
  const content = fs.readFileSync(path.join(srcDir, 'pages/DealDetailView.vue'), 'utf8')
  assert.match(content, /canCreateOrder && currentStageType !== 'LOST'/)
  assert.match(content, /getCreatePermission\(call, 'DoubleT Order'\)/)
  assert.match(content, /name: 'OrderCreate', query: \{ deal: dealId\.value \}/)
})

test('OrderForm supports direct Deal prefill, auto Price List override, and Marketing & Journey summary', () => {
  const content = fs.readFileSync(path.join(srcDir, 'pages/OrderForm.vue'), 'utf8')
  assert.match(content, /get_deal_order_prefill/)
  assert.match(content, /get_resolved_price_list/)
  assert.match(content, /doc\.price_list/)
  assert.match(content, /Marketing & Journey/)
  assert.match(content, /journey_stage/)
  assert.match(content, /Back to Deal/)
})

test('Contact and Company forms expose Retail / Wholesale customer_segment', () => {
  const contactPanel = fs.readFileSync(path.join(srcDir, 'components/Contact/DoubleTContactDataPanel.vue'), 'utf8')
  const entityDetail = fs.readFileSync(path.join(srcDir, 'pages/DoubleTEntityDetail.vue'), 'utf8')
  assert.match(contactPanel, /customer_segment/)
  assert.match(contactPanel, /Retail/)
  assert.match(contactPanel, /Wholesale/)
  assert.match(entityDetail, /customer_segment/)
  assert.match(entityDetail, /field\.options/)
})

test('PriceListsView and SegmentPriceListsModal configure Retail / Wholesale defaults with permission gating', () => {
  const view = fs.readFileSync(path.join(srcDir, 'pages/PriceListsView.vue'), 'utf8')
  const modal = fs.readFileSync(path.join(srcDir, 'components/Modals/SegmentPriceListsModal.vue'), 'utf8')
  assert.match(view, /SegmentPriceListsModal/)
  assert.match(view, /canManageSegmentPriceLists/)
  assert.match(modal, /get_segment_price_list_settings/)
  assert.match(modal, /update_segment_price_list_settings/)
  assert.match(modal, /Default Retail Price List/)
  assert.match(modal, /Default Wholesale Price List/)
})

test('QuotationForm syncs auto Price List hint and OrderForm shows permission-safe Campaign label', () => {
  const quo = fs.readFileSync(path.join(srcDir, 'pages/QuotationForm.vue'), 'utf8')
  const order = fs.readFileSync(path.join(srcDir, 'pages/OrderForm.vue'), 'utf8')
  assert.match(quo, /get_resolved_price_list/)
  assert.match(quo, /priceListSourceHint/)
  assert.match(order, /doc\.campaign/)
  assert.match(order, /campaignLabel/)
  assert.match(order, /Restricted campaign/)
})
