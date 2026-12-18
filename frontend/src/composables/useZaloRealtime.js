import { getCurrentInstance, onBeforeUnmount, onMounted, ref } from 'vue'

const EVENT = 'doublet_zalo_changed'
const FALLBACK_INTERVAL = 15000
const RETRY_DELAYS = [1000, 2000, 4000]

export function useZaloRealtime(refresh) {
  const socket = getCurrentInstance()?.appContext?.config?.globalProperties?.$socket
  const connection = ref('offline')
  let timer
  let fallback
  let inFlight
  let failures = 0
  let pending = false
  let active = true

  function updateConnection() {
    connection.value = !navigator.onLine || (!socket?.active && !socket?.connected)
      ? 'offline'
      : socket.connected ? 'connected' : 'reconnecting'
  }

  function schedule(delay = failures > RETRY_DELAYS.length ? FALLBACK_INTERVAL : 100) {
    pending = true
    if (!active || document.hidden || !navigator.onLine || inFlight || timer != null) return
    timer = setTimeout(run, delay)
  }

  function run() {
    clearTimeout(timer)
    timer = undefined
    if (!active || document.hidden || !navigator.onLine || inFlight) return inFlight

    pending = false
    inFlight = Promise.resolve().then(refresh).then(
      result => result !== false,
      () => false,
    ).then((succeeded) => {
      inFlight = undefined
      if (!active) return
      if (succeeded) {
        failures = 0
        if (pending) schedule()
        return
      }

      failures = Math.min(failures + 1, RETRY_DELAYS.length + 1)
      const delay = RETRY_DELAYS[failures - 1]
      if (delay != null || pending) schedule(delay)
    })
    return inFlight
  }

  function retry() {
    failures = 0
    if (inFlight) pending = true
    return run()
  }

  function refreshAfterConnection() {
    updateConnection()
    schedule()
  }

  onMounted(() => {
    updateConnection()
    socket?.on(EVENT, scheduleRefresh)
    socket?.on('connect', refreshAfterConnection)
    socket?.on('disconnect', updateConnection)
    socket?.on('connect_error', updateConnection)
    window.addEventListener('focus', scheduleRefresh)
    window.addEventListener('online', refreshAfterConnection)
    window.addEventListener('offline', updateConnection)
    document.addEventListener('visibilitychange', scheduleRefresh)
    fallback = setInterval(() => {
      if (!socket?.connected) schedule()
    }, FALLBACK_INTERVAL)
  })

  function scheduleRefresh() {
    schedule()
  }

  onBeforeUnmount(() => {
    active = false
    clearTimeout(timer)
    clearInterval(fallback)
    socket?.off(EVENT, scheduleRefresh)
    socket?.off('connect', refreshAfterConnection)
    socket?.off('disconnect', updateConnection)
    socket?.off('connect_error', updateConnection)
    window.removeEventListener('focus', scheduleRefresh)
    window.removeEventListener('online', refreshAfterConnection)
    window.removeEventListener('offline', updateConnection)
    document.removeEventListener('visibilitychange', scheduleRefresh)
  })

  return { connection, retry }
}
