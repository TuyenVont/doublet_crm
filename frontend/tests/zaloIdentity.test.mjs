import assert from 'node:assert/strict'
import test from 'node:test'

import { zaloIdentityLabel } from '../src/utils/zaloInbox.js'

test('identity labels distinguish automatic, confirmed, and review states', () => {
  assert.equal(zaloIdentityLabel('Auto Linked'), 'Auto-linked Lead')
  assert.equal(zaloIdentityLabel('Confirmed'), 'Confirmed customer')
  assert.equal(zaloIdentityLabel('Conflict'), 'Identity conflict')
  assert.equal(zaloIdentityLabel('Pending'), 'Needs identity review')
})

test('legacy linked conversations remain visibly linked', () => {
  assert.equal(zaloIdentityLabel(undefined, true), 'Linked customer')
  assert.equal(zaloIdentityLabel(undefined, false), 'Needs identity review')
})
