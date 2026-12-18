import test from 'node:test'
import assert from 'node:assert/strict'

import {
  SAVED_VIEW_DOCTYPES,
  canEditSavedView,
  deleteSavedView,
  fetchSavedViews,
  normalizeSavedViewFilters,
  pickDefaultSavedView,
  saveSavedView,
  setDefaultSavedView,
} from '../src/utils/savedViews.js'

test('pickDefaultSavedView prioritizes Personal default over Shared default', () => {
  const sharedDefault = { name: 'V-SHARED', scope: 'Shared', is_default: 1 }
  const personalDefault = { name: 'V-PERSONAL', scope: 'Personal', is_default: 1 }

  assert.equal(pickDefaultSavedView([sharedDefault, personalDefault])?.name, 'V-PERSONAL')
  assert.equal(pickDefaultSavedView([sharedDefault])?.name, 'V-SHARED')
  assert.equal(pickDefaultSavedView([{ name: 'V-NONE', scope: 'Personal', is_default: 0 }]), null)
})

test('canEditSavedView enforces Personal owner and Shared manager rules', () => {
  const personalOwned = { scope: 'Personal', owner_user: 's1@example.com' }
  const sharedView = { scope: 'Shared', owner_user: 'mgr@example.com' }

  assert.equal(canEditSavedView(personalOwned, 's1@example.com', false), true)
  assert.equal(canEditSavedView(personalOwned, 's2@example.com', false), false)
  assert.equal(canEditSavedView(sharedView, 's1@example.com', false), false)
  assert.equal(canEditSavedView(sharedView, 'mgr@example.com', true), true)
})

test('normalizeSavedViewFilters strips blanks and preserves booleans', () => {
  assert.deepEqual(
    normalizeSavedViewFilters({ myTasks: true, status: ' Todo ', empty: '  ', nil: null }),
    { myTasks: true, status: 'Todo' },
  )
  assert.equal(SAVED_VIEW_DOCTYPES.length, 5)
})

test('savedViews RPC helpers call expected endpoints', async () => {
  const calls = []
  const mockCall = async (method, args) => {
    calls.push({ method, args })
    return { ok: true }
  }

  await fetchSavedViews(mockCall, 'DoubleT Lead')
  await saveSavedView(mockCall, {
    doctype_name: 'DoubleT Lead',
    view_name: 'Khách mới',
    filters: { status: 'New', tag: 'VIP' },
    is_default: true,
  })
  await setDefaultSavedView(mockCall, 'SV-1')
  await deleteSavedView(mockCall, 'SV-1')

  assert.equal(calls[0].method, 'doublet_crm.api.saved_views.list_saved_views')
  assert.equal(calls[1].method, 'doublet_crm.api.saved_views.save_saved_view')
  assert.equal(calls[1].args.is_default, 1)
  assert.equal(calls[2].method, 'doublet_crm.api.saved_views.set_default_saved_view')
  assert.equal(calls[3].method, 'doublet_crm.api.saved_views.delete_saved_view')
})
