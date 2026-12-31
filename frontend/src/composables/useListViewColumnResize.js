import { computed, ref } from 'vue'
import {
  DEFAULT_MIN_COLUMN_WIDTH,
  clampColumnWidth,
  clearColumnWidths,
  loadColumnWidths,
  saveColumnWidths,
} from '@/utils/columnWidths'

function parseDefaultWidth(raw, fallback = 160) {
  if (typeof raw === 'number' && Number.isFinite(raw)) return raw
  if (typeof raw === 'string') {
    const px = raw.match(/^(\d+(?:\.\d+)?)px$/)
    if (px) return Number(px[1])
    const rem = raw.match(/^(\d+(?:\.\d+)?)rem$/)
    if (rem) return Math.round(Number(rem[1]) * 16)
    const fr = raw.match(/^(\d+(?:\.\d+)?)fr$/)
    if (fr) return Math.round(Number(fr[1]) * 150)
  }
  return fallback
}

export function useListViewColumnResize(viewKey, columnsRef) {
  const savedWidths = ref(loadColumnWidths(viewKey, {}))

  const normalizedColumns = computed(() => {
    const cols = Array.isArray(columnsRef.value) ? columnsRef.value : []
    return cols.map((col) => {
      const key = col.key
      const fallback = parseDefaultWidth(col.width, 160)
      const persisted = savedWidths.value[key]
      const px = persisted ? clampColumnWidth(persisted, DEFAULT_MIN_COLUMN_WIDTH) : fallback
      return {
        ...col,
        width: `${px}px`,
      }
    })
  })

  function handleColumnWidthUpdated(column) {
    if (!column?.key) return
    const nextPx = parseDefaultWidth(column.width, 0)
    if (!nextPx) return
    const clamped = clampColumnWidth(nextPx, DEFAULT_MIN_COLUMN_WIDTH)
    savedWidths.value = {
      ...savedWidths.value,
      [column.key]: clamped,
    }
    saveColumnWidths(viewKey, savedWidths.value)
  }

  function resetAllWidths() {
    savedWidths.value = {}
    clearColumnWidths(viewKey)
  }

  return {
    normalizedColumns,
    handleColumnWidthUpdated,
    resetAllWidths,
  }
}
