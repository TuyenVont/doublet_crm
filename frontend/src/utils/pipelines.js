/**
 * Pure helpers for Multi-Pipeline (EXT-18) filtering, default selection, and stage resolution.
 */

export function pickDefaultPipeline(pipelines = [], preferredPipeline = '') {
  const list = Array.isArray(pipelines) ? pipelines : []
  const preferred = String(preferredPipeline || '').trim()
  if (preferred) {
    const matched = list.find((p) => p?.name === preferred && Number(p.enabled ?? 1) === 1)
    if (matched) return matched.name
  }
  const flagged = list.find((p) => Number(p?.is_default) === 1 && Number(p?.enabled ?? 1) === 1)
  if (flagged) return flagged.name
  const firstEnabled = list.find((p) => Number(p?.enabled ?? 1) === 1)
  if (firstEnabled) return firstEnabled.name
  return list[0]?.name || ''
}

export function filterStagesByPipeline(stages = [], pipelineName = '', options = {}) {
  const list = Array.isArray(stages) ? stages : []
  const includeDisabled = Boolean(options?.includeDisabled)
  const target = String(pipelineName || '').trim()
  return list.filter((stage) => {
    if (!includeDisabled && Number(stage?.enabled ?? 1) !== 1) return false
    if (!target) return true
    return String(stage?.pipeline || '').trim() === target
  })
}

export function findFirstOpenStage(stages = [], pipelineName = '') {
  const candidates = filterStagesByPipeline(stages, pipelineName)
  const open = candidates.find((s) => String(s?.stage_type || '').toUpperCase() === 'OPEN')
  return open?.name || candidates[0]?.name || ''
}

export function isStageInPipeline(stageName, stages = [], pipelineName = '') {
  const st = String(stageName || '').trim()
  const pl = String(pipelineName || '').trim()
  if (!st || !pl) return Boolean(st)
  return filterStagesByPipeline(stages, pl, { includeDisabled: true }).some((s) => s?.name === st)
}

export function formatStageWithPipeline(stage, pipelinesMap = {}, showPipeline = false) {
  if (!stage) return ''
  const label = stage.stage_name || stage.name || ''
  if (!showPipeline || !stage.pipeline) return label
  const pName = pipelinesMap?.[stage.pipeline]?.pipeline_name
  return pName ? `${label} (${pName})` : label
}
