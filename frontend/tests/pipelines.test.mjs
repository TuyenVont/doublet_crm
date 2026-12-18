import assert from 'node:assert/strict'
import test from 'node:test'

import { buildDealListFilters } from '../src/utils/dealFilters.js'
import {
  filterStagesByPipeline,
  findFirstOpenStage,
  formatStageWithPipeline,
  isStageInPipeline,
  pickDefaultPipeline,
} from '../src/utils/pipelines.js'

const samplePipelines = [
  { name: 'pl-def', pipeline_name: 'Default Sales Pipeline', is_default: 1, enabled: 1 },
  { name: 'pl-b2b', pipeline_name: 'Enterprise B2B', is_default: 0, enabled: 1 },
  { name: 'pl-off', pipeline_name: 'Legacy Pipeline', is_default: 0, enabled: 0 },
]

const sampleStages = [
  { name: 'Qualification', stage_name: 'Qualification', pipeline: 'pl-def', stage_type: 'OPEN', enabled: 1 },
  { name: 'Won', stage_name: 'Won', pipeline: 'pl-def', stage_type: 'WON', enabled: 1 },
  { name: 'b2b - Qualification', stage_name: 'Qualification', pipeline: 'pl-b2b', stage_type: 'OPEN', enabled: 1 },
  { name: 'b2b - Disabled', stage_name: 'Archived', pipeline: 'pl-b2b', stage_type: 'OPEN', enabled: 0 },
]

test('pickDefaultPipeline prefers valid enabled preferred, then is_default, then first enabled', () => {
  assert.equal(pickDefaultPipeline(samplePipelines, 'pl-b2b'), 'pl-b2b')
  assert.equal(pickDefaultPipeline(samplePipelines, 'pl-off'), 'pl-def')
  assert.equal(pickDefaultPipeline(samplePipelines, ''), 'pl-def')
})

test('filterStagesByPipeline and findFirstOpenStage isolate stages per pipeline', () => {
  const b2bStages = filterStagesByPipeline(sampleStages, 'pl-b2b')
  assert.deepEqual(
    b2bStages.map((s) => s.name),
    ['b2b - Qualification'],
  )
  assert.equal(findFirstOpenStage(sampleStages, 'pl-b2b'), 'b2b - Qualification')
  assert.equal(isStageInPipeline('Qualification', sampleStages, 'pl-b2b'), false)
  assert.equal(isStageInPipeline('b2b - Qualification', sampleStages, 'pl-b2b'), true)
})

test('formatStageWithPipeline appends pipeline name only when requested', () => {
  const map = { 'pl-b2b': { pipeline_name: 'Enterprise B2B' } }
  assert.equal(formatStageWithPipeline(sampleStages[2], map, false), 'Qualification')
  assert.equal(formatStageWithPipeline(sampleStages[2], map, true), 'Qualification (Enterprise B2B)')
})

test('buildDealListFilters includes pipeline when selected', () => {
  const filters = buildDealListFilters({ pipeline: 'pl-b2b', stage: 'b2b - Qualification' })
  assert.deepEqual(filters, {
    pipeline: 'pl-b2b',
    stage: 'b2b - Qualification',
  })
})
