import assert from 'node:assert/strict'
import { EventEmitter } from 'node:events'
import test from 'node:test'
import { createRenderer } from 'vue'
import { useZaloRealtime } from '../src/composables/useZaloRealtime.js'

const renderer = createRenderer({ createComment: () => ({}), insert() {}, remove() {} })
const settle = async () => {
  for (let i = 0; i < 8; i++) await Promise.resolve()
}

test('connected refresh retries at bounded intervals, coalesces events, and stops on unmount', async t => {
  t.mock.timers.enable({ apis: ['setTimeout', 'setInterval'] })
  const original = Object.getOwnPropertyDescriptors(globalThis)
  const browser = {
    window: new EventTarget(),
    document: Object.assign(new EventTarget(), { hidden: false }),
    navigator: { onLine: true },
  }
  for (const [key, value] of Object.entries(browser)) {
    Object.defineProperty(globalThis, key, { configurable: true, value })
  }

  const socket = Object.assign(new EventEmitter(), { connected: true, active: true })
  let attempts = 0
  let shouldFail = true
  let realtime
  const app = renderer.createApp({
    setup() {
      realtime = useZaloRealtime(async () => {
        attempts++
        return !shouldFail
      })
      return () => null
    },
  })
  app.config.globalProperties.$socket = socket
  app.mount({})
  let mounted = true
  t.after(() => {
    if (mounted) app.unmount()
    for (const key of Object.keys(browser)) {
      if (original[key]) Object.defineProperty(globalThis, key, original[key])
      else delete globalThis[key]
    }
  })

  async function tick(delay) {
    t.mock.timers.tick(delay)
    await settle()
  }

  assert.equal(realtime.connection.value, 'connected')
  for (let i = 0; i < 20; i++) socket.emit('doublet_zalo_changed')
  await tick(100)
  assert.equal(attempts, 1)
  socket.emit('doublet_zalo_changed')
  await tick(999)
  assert.equal(attempts, 1)
  await tick(1)
  await tick(2000)
  await tick(4000)
  assert.equal(attempts, 4)
  await tick(15000)
  assert.equal(attempts, 4)

  shouldFail = false
  await realtime.retry()
  assert.equal(attempts, 5)
  socket.connected = false
  socket.emit('disconnect')
  assert.equal(realtime.connection.value, 'reconnecting')
  browser.navigator.onLine = false
  browser.window.dispatchEvent(new Event('offline'))
  assert.equal(realtime.connection.value, 'offline')
  browser.navigator.onLine = true
  socket.connected = true
  socket.emit('connect')
  await tick(100)
  assert.equal(attempts, 6)
  assert.equal(realtime.connection.value, 'connected')

  shouldFail = true
  await realtime.retry()
  assert.equal(attempts, 7)
  app.unmount()
  mounted = false
  await tick(30000)
  assert.equal(attempts, 7)
  assert.equal(socket.listenerCount('doublet_zalo_changed'), 0)
})
