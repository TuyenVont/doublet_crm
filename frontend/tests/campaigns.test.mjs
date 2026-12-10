import assert from 'node:assert/strict'
import test from 'node:test'

import {
  buildCampaignDrilldownRoute,
  getCampaignStatusTheme,
  matchesUtmQuery,
  slugifyCampaignCode,
  validateCampaignForm,
} from '../src/utils/campaigns.js'
import { buildDealListFilters } from '../src/utils/dealFilters.js'
import { lookupOption, lookupRequest } from '../src/utils/pagedLookup.js'

test('slugifyCampaignCode normalizes Vietnamese diacritics and symbols', () => {
  assert.equal(slugifyCampaignCode('Chiến dịch Hè 2026!'), 'chien-dich-he-2026')
  assert.equal(slugifyCampaignCode('  Đầu năm_2026  '), 'dau-nam_2026')
  assert.equal(slugifyCampaignCode('   '), '')
})

test('validateCampaignForm enforces required name, dates, budget, and status', () => {
  assert.equal(validateCampaignForm({ campaign_name: '' }), 'Campaign Name is required.')
  assert.equal(
    validateCampaignForm({ campaign_name: 'Valid', budget: -1 }),
    'Budget cannot be negative.'
  )
  assert.equal(
    validateCampaignForm({
      campaign_name: 'Valid',
      start_date: '2026-08-10',
      end_date: '2026-08-01',
    }),
    'End Date cannot be earlier than Start Date.'
  )
  assert.equal(
    validateCampaignForm({ campaign_name: 'Valid', status: 'Archived' }),
    'Select a valid Campaign Status.'
  )
  assert.equal(
    validateCampaignForm({
      campaign_name: 'Summer Promo',
      status: 'Active',
      start_date: '2026-06-01',
      end_date: '2026-06-30',
      budget: 500,
    }),
    ''
  )
})

test('getCampaignStatusTheme and buildCampaignDrilldownRoute return expected values', () => {
  assert.equal(getCampaignStatusTheme('Active'), 'green')
  assert.equal(getCampaignStatusTheme('Paused'), 'orange')
  assert.equal(getCampaignStatusTheme('Completed'), 'blue')
  assert.equal(getCampaignStatusTheme('Draft'), 'gray')

  assert.deepEqual(buildCampaignDrilldownRoute('leads', 'camp001'), {
    name: 'Leads',
    query: { campaign: 'camp001' },
  })
  assert.deepEqual(buildCampaignDrilldownRoute('deals', 'camp001'), {
    name: 'Deals',
    query: { campaign: 'camp001' },
  })
  assert.deepEqual(buildCampaignDrilldownRoute('leads', ''), { name: 'Leads' })
})

test('matchesUtmQuery matches any UTM field case-insensitively', () => {
  const lead = {
    utm_source: 'Facebook',
    utm_medium: 'CPC',
    utm_campaign: 'summer-2026',
    utm_content: 'banner-a',
    utm_term: 'crm',
  }
  assert.equal(matchesUtmQuery(lead, ''), true)
  assert.equal(matchesUtmQuery(lead, 'facebook'), true)
  assert.equal(matchesUtmQuery(lead, 'BANNER-A'), true)
  assert.equal(matchesUtmQuery(lead, 'google'), false)
})

test('buildDealListFilters includes campaign and UTM filters', () => {
  assert.deepEqual(
    buildDealListFilters({
      stage: 'Open',
      campaign: 'camp001',
      utmSource: 'facebook',
      utmCampaign: 'summer',
    }),
    {
      stage: 'Open',
      campaign: 'camp001',
      utm_source: ['like', '%facebook%'],
      utm_campaign: ['like', '%summer%'],
    }
  )
})

test('lookupOption and lookupRequest format DoubleT Campaign without exposing hash ID', () => {
  const req = lookupRequest('DoubleT Campaign', 'summer', [], 0)
  assert.equal(req.doctype, 'DoubleT Campaign')
  assert.deepEqual(JSON.parse(req.filter_fields), ['campaign_name', 'campaign_code', 'status'])

  const option = lookupOption('DoubleT Campaign', {
    name: 'ndcuj0uttd',
    campaign_name: 'Chiến dịch Hè 2026',
    campaign_code: 'chien-dich-he-2026',
    status: 'Active',
  })
  assert.deepEqual(option, {
    value: 'ndcuj0uttd',
    label: 'Chiến dịch Hè 2026',
    description: 'chien-dich-he-2026 · Active',
  })
})
