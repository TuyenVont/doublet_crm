import { onBeforeUnmount, ref } from 'vue'
import {
  DEFAULT_MIN_COLUMN_WIDTH,
  clampColumnWidth,
  clearColumnWidths,
  loadColumnWidths,
  saveColumnWidths,
} from '@/utils/columnWidths'

export function useResizableColumns(viewKey, defaultWidths = {}, minWidths = {}) {
  const columnWidths = ref(loadColumnWidths(viewKey, defaultWidths))
  const resizingKey = ref(null)
  let activeCleanup = null

  function getMinWidth(key) {
    return minWidths[key] || DEFAULT_MIN_COLUMN_WIDTH
  }

  function getColumnStyle(key) {
    const width = columnWidths.value[key] ?? defaultWidths[key]
    const minWidth = getMinWidth(key)
    if (!width) return { minWidth: `${minWidth}px` }
    return {
      width: `${width}px`,
      minWidth: `${minWidth}px`,
    }
  }

  function stopResize() {
    if (activeCleanup) {
      activeCleanup()
      activeCleanup = null
    }
  }

  function startResize(key, event) {
    if (!event || event.button !== 0) return
    event.preventDefault()
    event.stopPropagation()
    stopResize()

    const th = event.currentTarget?.closest?.('th')
    const startX = event.clientX
    const startWidth = th?.getBoundingClientRect?.().width || columnWidths.value[key] || defaultWidths[key] || 140
    const minW = getMinWidth(key)

    resizingKey.value = key
    const prevUserSelect = document.body.style.userSelect
    const prevCursor = document.body.style.cursor
    document.body.style.userSelect = 'none'
    document.body.style.cursor = 'col-resize'

    const onPointerMove = (moveEvent) => {
      const nextWidth = clampColumnWidth(startWidth + (moveEvent.clientX - startX), minW)
      columnWidths.value = {
        ...columnWidths.value,
        [key]: nextWidth,
      }
    }

    const onPointerUp = () => {
      stopResize()
      saveColumnWidths(viewKey, columnWidths.value)
    }

    window.addEventListener('pointermove', onPointerMove)
    window.addEventListener('pointerup', onPointerUp)

    activeCleanup = () => {
      window.removeEventListener('pointermove', onPointerMove)
      window.removeEventListener('pointerup', onPointerUp)
      resizingKey.value = null
      document.body.style.userSelect = prevUserSelect
      document.body.style.cursor = prevCursor
    }
  }

  function resetColumnWidth(key) {
    stopResize()
    if (key && Object.prototype.hasOwnProperty.call(defaultWidths, key)) {
      columnWidths.value = {
        ...columnWidths.value,
        [key]: defaultWidths[key],
      }
      saveColumnWidths(viewKey, columnWidths.value)
      return
    }
    columnWidths.value = { ...defaultWidths }
    clearColumnWidths(viewKey)
  }

  onBeforeUnmount(stopResize)

  return {
    columnWidths,
    resizingKey,
    getColumnStyle,
    startResize,
    resetColumnWidth,
  }
}
