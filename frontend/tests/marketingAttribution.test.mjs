import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'

import {
  UTM_MEDIUM_SUGGESTIONS_BY_SOURCE,
  formatRoas,
  formatRoiPercent,
  getMediumOptionsForSource,
  inferUtmFromSource,
  normalizeUtmValue,
  pickDefaultMediumForSource,
  priceListSourceLabel,
  validateRequiredUtm,
} from '../src/utils/marketingAttribution.js'

const srcDir = path.resolve(import.meta.dirname, '..', 'src')

test('UTM normalization, source inference, and required validation', () => {
  assert.equal(normalizeUtmValue('  FaceBook  '), 'facebook')
  assert.deepEqual(inferUtmFromSource('Facebook Ads'), { utm_source: 'facebook', utm_medium: 'cpc' })
  assert.deepEqual(inferUtmFromSource('Zalo OA'), { utm_source: 'zalo', utm_medium: 'chat' })
  assert.deepEqual(inferUtmFromSource('WooCommerce'), { utm_source: 'woocommerce', utm_medium: 'ecommerce' })
  assert.deepEqual(inferUtmFromSource('Email'), { utm_source: 'email', utm_medium: 'email' })
  assert.deepEqual(inferUtmFromSource(''), { utm_source: '', utm_medium: '' })

  assert.equal(validateRequiredUtm({ utm_source: '', utm_medium: 'cpc' }), 'UTM Source and UTM Medium are required.')
  assert.equal(validateRequiredUtm({ utm_source: 'facebook', utm_medium: '   ' }), 'UTM Source and UTM Medium are required.')
  assert.equal(validateRequiredUtm({ utm_source: 'facebook', utm_medium: 'cpc' }), '')
})

test('ROAS / ROI / Price List source formatting helpers', () => {
  assert.equal(formatRoas(null), '—')
  assert.equal(formatRoas(4.5), '4.50x')
  assert.equal(formatRoiPercent(null), '—')
  assert.equal(formatRoiPercent(250), '+250.0%')
  assert.equal(priceListSourceLabel('company'), 'Auto-resolved from Company')
  assert.equal(priceListSourceLabel('segment'), 'Auto-resolved from Segment')
})

test('UtmFieldsGroup is reused across Lead, Deal, and Attribution edit UI', () => {
  for (const rel of [
    'components/Marketing/UtmFieldsGroup.vue',
    'components/Modals/LeadCreateModal.vue',
    'components/Modals/DealCreateModal.vue',
    'pages/DealCreateView.vue',
    'components/CampaignAttributionSection.vue',
  ]) {
    const content = fs.readFileSync(path.join(srcDir, rel), 'utf8')
    if (rel !== 'components/Marketing/UtmFieldsGroup.vue') {
      assert.match(content, /UtmFieldsGroup/)
      assert.match(content, /validateRequiredUtm/)
    } else {
      assert.match(content, /UTM_SOURCE_SUGGESTIONS/)
      assert.match(content, /UTM_MEDIUM_SUGGESTIONS/)
    }
  }
})

test('smart UTM medium suggestions group related channels first and update defaults cleanly', () => {
  assert.deepEqual(UTM_MEDIUM_SUGGESTIONS_BY_SOURCE.facebook, ['cpc', 'social', 'organic', 'chat', 'banner'])
  const fbGroups = getMediumOptionsForSource('facebook')
  assert.deepEqual(fbGroups.suggested, ['cpc', 'social', 'organic', 'chat', 'banner'])
  assert.ok(fbGroups.other.includes('ecommerce'))
  assert.ok(!fbGroups.other.includes('cpc'))

  assert.equal(pickDefaultMediumForSource('zalo', '', ''), 'chat')
  assert.equal(pickDefaultMediumForSource('woocommerce', 'cpc', 'facebook'), 'ecommerce')
  assert.equal(pickDefaultMediumForSource('facebook', 'social', 'facebook'), 'social')
  assert.equal(pickDefaultMediumForSource('facebook', 'my_custom_medium', 'google'), 'my_custom_medium')

  const utmFields = fs.readFileSync(path.join(srcDir, 'components/Marketing/UtmFieldsGroup.vue'), 'utf8')
  const combobox = fs.readFileSync(path.join(srcDir, 'components/Marketing/UtmCombobox.vue'), 'utf8')
  assert.match(utmFields, /UtmCombobox/)
  assert.doesNotMatch(utmFields, /<datalist/)
  assert.match(combobox, /Suggested/)
  assert.match(combobox, /clearValue/)
})

test('Campaign modal and view expose actual_cost, order_revenue, ROAS and ROI', () => {
  const modal = fs.readFileSync(path.join(srcDir, 'components/Modals/CampaignModal.vue'), 'utf8')
  const view = fs.readFileSync(path.join(srcDir, 'pages/CampaignsView.vue'), 'utf8')
  assert.match(modal, /actual_cost/)
  assert.match(view, /order_revenue/)
  assert.match(view, /roas/)
  assert.match(view, /roi_percent/)
})
