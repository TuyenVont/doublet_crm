import { onMounted, ref } from 'vue'
import { call } from 'frappe-ui'
import { normalizeSelectedNames } from '@/utils/bulkActions'

export function useBulkActions(doctype, { onAfterSuccess } = {}) {
  const selectedNames = ref([])
  const bulkOptions = ref({
    can_delete: false,
    can_assign_owner: false,
    owners: [],
    statuses: [],
    max_records: 100,
  })
  const loadingOptions = ref(false)
  const runningBulk = ref(false)
  const bulkResult = ref(null)
  const bulkError = ref('')

  async function loadBulkOptions() {
    loadingOptions.value = true
    try {
      const res = await call('doublet_crm.api.bulk_actions.get_bulk_action_options', {
        doctype,
      })
      if (res) {
        bulkOptions.value = {
          can_delete: Boolean(res.can_delete),
          can_assign_owner: Boolean(res.can_assign_owner ?? res.can_assign),
          owners: Array.isArray(res.owners) ? res.owners : [],
          statuses: Array.isArray(res.statuses) ? res.statuses : [],
          max_records: Number(res.max_records || 100),
        }
      }
    } catch {
      bulkOptions.value = {
        can_delete: false,
        can_assign_owner: false,
        owners: [],
        statuses: [],
        max_records: 100,
      }
    } finally {
      loadingOptions.value = false
    }
  }

  function setSelections(selections) {
    selectedNames.value = normalizeSelectedNames(selections)
  }

  function clearResult() {
    bulkResult.value = null
    bulkError.value = ''
  }

  async function runBulkAction({ action, value = null, lost_reason = null }) {
    if (runningBulk.value || !selectedNames.value.length) return null
    runningBulk.value = true
    bulkError.value = ''
    try {
      const res = await call('doublet_crm.api.bulk_actions.execute_bulk_action', {
        doctype,
        action,
        names: selectedNames.value,
        value,
        lost_reason,
      })
      bulkResult.value = res || null
      if (typeof onAfterSuccess === 'function') {
        await onAfterSuccess(res)
      }
      return res
    } catch (err) {
      bulkError.value =
        err?.messages?.join?.('; ') ||
        err?.message ||
        'Bulk action failed. Please try again.'
      return null
    } finally {
      runningBulk.value = false
    }
  }

  onMounted(() => {
    loadBulkOptions()
  })

  return {
    selectedNames,
    bulkOptions,
    loadingOptions,
    runningBulk,
    bulkResult,
    bulkError,
    setSelections,
    clearResult,
    loadBulkOptions,
    runBulkAction,
  }
}
