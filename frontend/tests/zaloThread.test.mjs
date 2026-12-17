import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import test from 'node:test'
import { setImmediate } from 'node:timers/promises'
import { compileScript, parse } from '@vue/compiler-sfc'
import { effectScope, reactive } from 'vue'

const file = new URL('../src/components/Zalo/ZaloConversationThread.vue', import.meta.url)
const parsed = parse(await readFile(file, 'utf8'), { filename: file.pathname })
assert.deepEqual(parsed.errors, [])

const moduleURL = code => 'data:text/javascript;base64,' + Buffer.from(code).toString('base64')
const mockAPI = moduleURL('export const Button = {}; export const call = (...args) => globalThis.zaloThreadCall(...args)')
const mockPicker = moduleURL('export default {}')
const script = compileScript(parsed.descriptor, { id: 'zalo-thread-test' }).content
  .replace(/(['"])vue\1/g, JSON.stringify(import.meta.resolve('vue')))
  .replace(/(['"])frappe-ui\1/g, JSON.stringify(mockAPI))
  .replace(/(['"])@\/components\/ContactCenter\/MentionAutocomplete\.vue\1/g, JSON.stringify(mockPicker))
  .replace(/(['"])@\/components\/Templates\/QuickReplyPicker\.vue\1/g, JSON.stringify(mockPicker))
  .replace(/(['"])@\/utils\/internalNotes\1/g, JSON.stringify(new URL('../src/utils/internalNotes.js', import.meta.url).href))
  .replace(/(['"])@\/utils\/messageTemplates\1/g, JSON.stringify(new URL('../src/utils/messageTemplates.js', import.meta.url).href))
  .replace(/(['"])@\/utils\/zaloInbox\1/g, JSON.stringify(new URL('../src/utils/zaloInbox.js', import.meta.url).href))
const { default: Thread } = await import(moduleURL(script))

function mountThread(t, call) {
  const scope = effectScope()
  const originalTranslate = globalThis.__
  globalThis.__ = message => message
  globalThis.zaloThreadCall = call
  t.after(() => {
    scope.stop()
    globalThis.__ = originalTranslate
    delete globalThis.zaloThreadCall
  })

  const props = reactive({ conversation: { name: 'A' }, requestContext: {}, messageMethod: 'get_messages' })
  let controls
  const events = []
  const state = scope.run(() => Thread.setup(props, {
    emit: (...args) => events.push(args),
    expose: value => { controls = value },
  }))
  return { props, state, controls, events }
}

function page(names, hasMore = false) {
  return { messages: names.map(name => ({ name })), has_more: hasMore, can_reply: true, can_note: true }
}

test('invalidation during a regular fetch refreshes the snapshot after it completes', async t => {
  const snapshot = Promise.withResolvers()
  let calls = 0
  const { state, controls } = mountThread(t, async () => {
    calls++
    return calls === 1 ? snapshot.promise : page(['old', 'new'])
  })

  const refresh = controls.loadThread()
  assert.equal(calls, 1)
  snapshot.resolve(page(['old']))
  await refresh
  assert.equal(calls, 2)
  assert.deepEqual(state.messages.value.map(row => row.name), ['old', 'new'])
})

test('invalidations during one regular fetch share a single trailing refresh', async t => {
  const snapshot = Promise.withResolvers()
  let calls = 0
  const { state, controls } = mountThread(t, async () => {
    calls++
    if (calls === 1) return page(['old'])
    if (calls === 2) return snapshot.promise
    return page(['old', 'new'])
  })

  await controls.initialLoad()
  const regular = controls.loadThread()
  const invalidations = Array.from({ length: 10 }, () => controls.loadThread())
  assert.equal(calls, 2)
  snapshot.resolve(page(['old']))
  await Promise.all([regular, ...invalidations])
  assert.equal(calls, 3)
  assert.deepEqual(state.messages.value.map(row => row.name), ['old', 'new'])
})

for (const change of ['conversation', 'record context']) {
  test(`switching ${change} discards a queued refresh from a regular fetch`, async t => {
    const snapshot = Promise.withResolvers()
    const calls = []
    const { props, state, controls } = mountThread(t, async (_method, { conversation, reference_name }) => {
      calls.push([conversation, reference_name])
      return calls.length === 1 ? snapshot.promise : page(['current'])
    })

    const pending = controls.initialLoad()
    const refresh = controls.loadThread()
    if (change === 'conversation') props.conversation = { name: 'B' }
    else props.requestContext = { reference_name: 'other-record' }
    await setImmediate()
    await controls.initialLoad()
    snapshot.resolve(page(['stale']))
    await Promise.all([pending, refresh])
    const expected = change === 'conversation' ? ['B', undefined] : ['A', 'other-record']
    assert.deepEqual(calls, [['A', undefined], expected])
    assert.deepEqual(state.messages.value.map(row => row.name), ['current'])
  })
}

test('realtime waits for load older, then replaces overlapping pages without duplicate IDs', async t => {
  const requests = []
  const older = Promise.withResolvers()
  const { state, controls } = mountThread(t, async (_method, { before }) => {
    requests.push(before)
    if (requests.length === 1) return page(['3', '4'], true)
    if (before === '3') return older.promise
    if (!before) return page(['4', '5'], true)
    if (before === '4') return page(['2', '3'], true)
    assert.equal(before, '2')
    return page(['1'])
  })

  await controls.initialLoad()
  const prepend = controls.loadThread(true)
  const refresh = controls.loadThread()
  await setImmediate()
  assert.deepEqual(requests, [undefined, '3'])
  older.resolve(page(['1', '2']))
  await Promise.all([prepend, refresh])
  assert.deepEqual(requests, [undefined, '3', undefined, '4', '2'])
  assert.deepEqual(state.messages.value.map(row => row.name), ['1', '2', '3', '4', '5'])
})

test('an older page and queued refresh for A cannot overwrite B', async t => {
  const requests = []
  const older = Promise.withResolvers()
  const { props, state, controls } = mountThread(t, async (_method, { conversation, before }) => {
    requests.push([conversation, before])
    if (conversation === 'B') return page(['B1', 'B2'])
    return before ? older.promise : page(['A3', 'A4'], true)
  })

  await controls.initialLoad()
  const prepend = controls.loadThread(true)
  const refresh = controls.loadThread()
  props.conversation = { name: 'B' }
  await setImmediate()
  older.resolve(page(['A1', 'A2']))
  await Promise.all([prepend, refresh])
  assert.deepEqual(requests, [['A', undefined], ['A', 'A3'], ['B', undefined]])
  assert.deepEqual(state.messages.value.map(row => row.name), ['B1', 'B2'])
})

test('temporarily unavailable thread becomes retryable, then a Frappe 403 clears history and draft', async t => {
  let attempt = 0
  const denial = Promise.withResolvers()
  const { state, controls, events } = mountThread(t, async () => {
    attempt++
    if (attempt === 1) return page(['A1'])
    if (attempt === 2) throw Object.assign(new Error('Unavailable'), { httpStatusCode: 503 })
    return denial.promise
  })

  await controls.initialLoad()
  state.draft.value = 'mock draft'
  assert.equal(await controls.loadThread(), false)
  assert.equal(state.threadError.value, 'Could not load messages. Try again.')
  assert.deepEqual(events, [])
  const recheck = controls.loadThread()
  const refresh = controls.loadThread()
  denial.reject(Object.assign(new Error('Forbidden'), { httpStatusCode: 403 }))
  await Promise.all([recheck, refresh])
  assert.equal(attempt, 3)
  assert.deepEqual(events, [['access-lost', 'A']])
  assert.deepEqual(state.messages.value, [])
  assert.equal(state.draft.value, '')
  assert.equal(state.canReply.value, false)
})
