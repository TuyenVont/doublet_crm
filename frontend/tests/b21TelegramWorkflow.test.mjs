import assert from 'node:assert/strict'
import { createHmac } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import test from 'node:test'

const require = createRequire(import.meta.url)
const flow = JSON.parse(readFileSync(new URL('../../docs/integrations/b21-telegram.workflow.json', import.meta.url)))
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor
const env = {
  DOUBLET_N8N_HMAC_SECRET: 'qa-only-fixture',
  DOUBLET_N8N_CALLBACK_URL: 'https://crm.example.invalid/api/method/doublet_crm.api.n8n_callbacks.notification',
  DOUBLET_TELEGRAM_CHAT_ID: 'synthetic',
}
const event = {
  schema_version: 1, event: 'lead.created', source: 'doublet_crm', lead_name: 'L-1', idempotency_key: 'a'.repeat(64),
  lead: { name: 'L-1', display_name: 'Ví dụ', url: 'https://crm.example.invalid/doublet-crm/leads/L-1', scoring: { score: 72 } },
}

async function code(name, input, { raw, previous } = {}) {
  const node = flow.nodes.find((item) => item.name === name)
  const run = new AsyncFunction('require', '$input', '$env', '$', '$json', node.parameters.jsCode)
  const data = await run.call(
    { helpers: { getBinaryDataBuffer: async () => raw } },
    require, { first: () => ({ json: input }) }, env, () => ({ first: () => ({ json: previous }) }), input,
  )
  return data[0].json
}

async function webhook(payload, { tampered = false, stale = false } = {}) {
  const original = Buffer.from(JSON.stringify(payload, null, 2))
  const raw = tampered ? Buffer.concat([original, Buffer.from(' ')]) : original
  const timestamp = String(Math.floor(Date.now() / 1000) - (stale ? 400 : 0))
  const signature = createHmac('sha256', env.DOUBLET_N8N_HMAC_SECRET).update(timestamp + '.').update(original).digest('hex')
  return code('Validate Signature and Format Message', {
    headers: { 'x-doublet-timestamp': timestamp, 'x-doublet-signature': 'sha256=' + signature, 'idempotency-key': payload.idempotency_key },
  }, { raw })
}

test('workflow authenticates exact bytes and formats an authorized Lead event', async () => {
  assert.equal((await webhook(event, { tampered: true })).responseCode, 403)
  assert.equal((await webhook(event, { stale: true })).responseCode, 403)
  const item = await webhook(event)
  assert.equal(item.route, 'claim')
  assert.match(item.text, /Score: 72/)
  assert.match(item.text, /https:\/\/crm.example.invalid\/doublet-crm\/leads\/L-1/)
  assert.match(item.claimToken, /^[0-9a-f]{32}$/)
  assert.equal((await webhook({ ...event, event: 'test' })).responseStatus, 'ready')
  const signed = await code('Sign Claim', {}, { previous: item })
  assert.equal(
    signed.signature,
    'sha256=' + createHmac('sha256', env.DOUBLET_N8N_HMAC_SECRET)
      .update('callback.' + signed.timestamp + '.').update(signed.body).digest('hex'),
  )
  assert.deepEqual(JSON.parse(signed.body), {
    operation: 'claim', idempotency_key: event.idempotency_key, claim_token: item.claimToken,
  })
})

test('Telegram node is reachable only after receiving the CRM claim', async () => {
  const respond = (status) => ({ statusCode: 200, body: { message: { status } } })
  assert.equal((await code('Check Claim Result', respond('claimed'))).route, 'send')
  assert.equal((await code('Check Claim Result', respond('pending'))).responseCode, 409)
  assert.equal((await code('Check Claim Result', respond('already_sent'))).responseStatus, 'already_sent')
  assert.equal((await code('Telegram Error', { error: { message: 'timeout' } })).responseStatus, 'pending')
  assert.equal((await code('Telegram Error', { error: { response: { body: { ok: false, error_code: 429 } } } })).route, 'release')
  assert.equal((await code('Telegram Error', { error: { response: { body: { ok: false, error_code: 500 } } } })).responseStatus, 'pending')
  const sources = Object.entries(flow.connections).filter(([, edge]) => edge.main.flat().some((link) => link.node === 'Send Telegram Notification'))
  assert.deepEqual(sources.map(([source]) => source), ['Send Telegram?'])
  assert.equal(flow.nodes.find((node) => node.name === 'Send Telegram Notification').retryOnFail, false)
  assert.equal(flow.active, false)
})
