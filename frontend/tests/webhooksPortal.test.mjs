import assert from 'node:assert/strict'
import test from 'node:test'

import {
  PRIORITY_WEBHOOK_DOCTYPES,
  WEBHOOK_DOCEVENTS,
  WEBHOOK_LOG_DATE_RANGE_OPTIONS,
  WEBHOOK_LOG_STATUS_OPTIONS,
  WEBHOOK_METHODS,
  buildDeskWebhookLogUrl,
  buildDeskWebhookUrl,
  buildWebhookPayload,
  formatWebhookFilterLabel,
  formatWebhookTimestamp,
  prettyPrintJsonOrText,
  validateWebhookForm,
} from '../src/utils/webhooks.js'

test('constants expose priority DocTypes, events and HTTP methods', () => {
  assert.deepEqual(PRIORITY_WEBHOOK_DOCTYPES, [
    'DoubleT Lead',
    'DoubleT Deal',
    'DoubleT Order',
    'DoubleT Contact',
    'DoubleT Quotation',
  ])
  assert.deepEqual(WEBHOOK_DOCEVENTS, [
    'after_insert',
    'on_update',
    'on_submit',
    'on_cancel',
    'on_trash',
    'on_update_after_submit',
    'on_change',
  ])
  assert.deepEqual(WEBHOOK_METHODS, ['POST', 'PUT', 'DELETE'])
})

test('buildDeskWebhookUrl and formatWebhookTimestamp handle normal and empty values', () => {
  assert.equal(buildDeskWebhookUrl('WH-001'), '/app/webhook/WH-001')
  assert.equal(buildDeskWebhookUrl('Lead Webhook/1'), '/app/webhook/Lead%20Webhook%2F1')
  assert.equal(buildDeskWebhookUrl(''), '/app/webhook')
  assert.equal(buildDeskWebhookLogUrl('LOG-001'), '/app/webhook-request-log/LOG-001')
  assert.equal(buildDeskWebhookLogUrl(''), '/app/webhook-request-log')
  assert.equal(
    formatWebhookFilterLabel({
      name: 'DoubleT Lead-after_insert-ABC123',
      webhook_doctype: 'DoubleT Lead',
      webhook_docevent: 'after_insert',
    }),
    'DoubleT Lead · after_insert (DoubleT Lead-after_in…)',
  )
  assert.equal(prettyPrintJsonOrText('{"a":1}'), '{\n  "a": 1\n}')
  assert.equal(prettyPrintJsonOrText('plain text'), 'plain text')
  assert.deepEqual(
    WEBHOOK_LOG_STATUS_OPTIONS.map((o) => o.value),
    ['', 'ok', 'error'],
  )
  assert.deepEqual(
    WEBHOOK_LOG_DATE_RANGE_OPTIONS.map((o) => o.value),
    ['', 'today', '7d', '30d'],
  )
  assert.equal(formatWebhookTimestamp('2026-12-25 14:05:00'), '25/12/2026 14:05')
  assert.equal(formatWebhookTimestamp(''), '—')
})

test('validateWebhookForm catches missing URL, credentials, bad method and missing JSON template', () => {
  const base = {
    webhook_doctype: 'DoubleT Lead',
    webhook_docevent: 'after_insert',
    request_url: 'https://example.com/hook',
    request_method: 'POST',
    request_structure: '',
    webhook_json: '',
  }
  assert.equal(validateWebhookForm(base), '')
  assert.equal(validateWebhookForm({ ...base, request_url: '' }), 'Request URL is required.')
  assert.equal(
    validateWebhookForm({ ...base, request_url: 'https://user:pass@example.com/hook' }),
    'Enter a valid HTTP or HTTPS Request URL without inline credentials.',
  )
  assert.equal(
    validateWebhookForm({ ...base, request_method: 'PATCH' }),
    'Invalid HTTP method.',
  )
  assert.equal(
    validateWebhookForm({ ...base, request_structure: 'JSON', webhook_json: '   ' }),
    'JSON template is required when Request Structure is JSON.',
  )
  assert.equal(
    validateWebhookForm({ ...base, webhook_headers: [{ key: '  ', value: 'abc' }] }),
    'Header key is required when value is provided.',
  )
})

test('buildWebhookPayload omits blank secret on edit, trims condition/headers and infers JSON structure', () => {
  const editPayload = buildWebhookPayload(
    {
      name: 'WH-001',
      webhook_doctype: 'DoubleT Deal',
      webhook_docevent: 'on_update',
      request_url: 'https://example.com/deal',
      request_method: 'POST',
      request_structure: '',
      webhook_json: '{"name":"{{ doc.name }}"}',
      condition: "  doc.status == 'Open'  ",
      webhook_headers: [
        { key: ' X-Source ', value: 'CRM' },
        { key: '', value: '   ' },
      ],
      enabled: true,
      enable_security: true,
      webhook_secret: '',
    },
    true,
  )
  assert.equal(editPayload.name, 'WH-001')
  assert.equal(editPayload.request_structure, 'JSON')
  assert.equal(editPayload.condition, "doc.status == 'Open'")
  assert.deepEqual(editPayload.webhook_headers, [{ key: 'X-Source', value: 'CRM' }])
  assert.equal('webhook_secret' in editPayload, false)
  assert.equal(editPayload.enabled, 1)
  assert.equal(editPayload.enable_security, 1)

  const createPayload = buildWebhookPayload(
    {
      webhook_doctype: 'DoubleT Order',
      webhook_docevent: 'after_insert',
      request_url: 'https://example.com/order',
      request_method: 'POST',
      request_structure: 'Form URL-Encoded',
      webhook_json: '{"ignored": true}',
      enabled: false,
      enable_security: true,
      webhook_secret: 'my-secret',
    },
    false,
  )
  assert.equal('name' in createPayload, false)
  assert.equal(createPayload.webhook_json, '')
  assert.equal(createPayload.webhook_secret, 'my-secret')
  assert.equal(createPayload.enabled, 0)
})
