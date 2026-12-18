<template>
  <div class="flex h-full flex-col overflow-hidden bg-gray-50/70">
    <LayoutHeader>
      <template #left-header>
        <div class="flex items-center gap-2">
          <Button
            variant="ghost"
            icon="chevron-left"
            :aria-label="__('Back to Leads')"
            @click="router.push({ name: 'Leads' })"
          />
          <div class="flex min-w-0 items-center gap-1 text-lg-medium text-ink-gray-9">
            <button
              type="button"
              class="shrink-0 text-ink-gray-6 hover:text-ink-gray-9"
              @click="router.push({ name: 'Leads' })"
            >
              {{ __('Leads') }}
            </button>
            <span class="text-ink-gray-4">/</span>
            <span class="truncate">{{ __('Lead Assignment Rules') }}</span>
          </div>
        </div>
      </template>

      <template #right-header>
        <div class="flex flex-wrap items-center gap-2">
          <Button
            v-if="canManage"
            variant="subtle"
            iconLeft="play"
            @click="showPreview = !showPreview"
          >
            {{ __('Test Routing') }}
          </Button>
          <Button variant="subtle" icon="refresh-cw" :loading="loading" @click="loadRules" />
          <Button v-if="canManage" variant="solid" iconLeft="plus" @click="openCreate">
            {{ __('New Rule') }}
          </Button>
        </div>
      </template>
    </LayoutHeader>

    <div class="min-h-0 flex-1 overflow-y-auto p-4 sm:p-6">
      <div class="mx-auto max-w-6xl space-y-5">
        <div v-if="loading && !rules.length" class="space-y-3">
          <div class="h-20 animate-pulse rounded-xl bg-surface-gray-2" />
          <div class="h-56 animate-pulse rounded-xl bg-surface-gray-2" />
        </div>

        <div
          v-else-if="loadError"
          role="alert"
          class="space-y-3 rounded-xl border border-red-200 bg-red-50 p-5 text-sm text-red-700"
        >
          <p>{{ loadError }}</p>
          <Button v-if="!isPermissionError" variant="subtle" size="sm" @click="loadRules">
            {{ __('Retry') }}
          </Button>
        </div>

        <template v-else>
          <div
            v-if="!canManage"
            class="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800"
          >
            {{ __('Only Sales Manager or System Manager can manage Lead Assignment Rules. You are viewing in read-only mode.') }}
          </div>

          <!-- DRY-RUN PREVIEW PANEL -->
          <div v-if="canManage && showPreview" class="rounded-xl border border-outline-gray-2 bg-white p-5 space-y-4">
            <div class="flex items-center justify-between gap-2">
              <div>
                <h2 class="text-sm font-semibold text-ink-gray-9">{{ __('Simulate Lead Routing') }}</h2>
                <p class="text-xs text-ink-gray-5">
                  {{ __('Preview which rule matches without modifying Round Robin pointers.') }}
                </p>
              </div>
              <Button variant="solid" size="sm" :loading="previewing" @click="runPreview">
                {{ __('Run Preview') }}
              </Button>
            </div>

            <div class="grid grid-cols-1 gap-3 sm:grid-cols-4">
              <Link
                :value="previewForm.source"
                doctype="DoubleT Lead Source"
                size="control"
                :placeholder="__('Source')"
                @change="(val) => (previewForm.source = val || '')"
              />
              <Link
                :value="previewForm.campaign"
                doctype="DoubleT Campaign"
                size="control"
                :placeholder="__('Campaign')"
                @change="(val) => (previewForm.campaign = val || '')"
              />
              <input
                v-model="previewForm.utm_source"
                type="text"
                :placeholder="__('UTM Source')"
                class="h-9 w-full rounded-md border border-outline-gray-2 bg-white px-3 text-sm"
              />
              <input
                v-model="previewForm.company_name"
                type="text"
                :placeholder="__('Company Name')"
                class="h-9 w-full rounded-md border border-outline-gray-2 bg-white px-3 text-sm"
              />
            </div>

            <div
              v-if="previewResult"
              class="rounded-lg border px-4 py-3 text-xs"
              :class="
                previewResult.matched && previewResult.assigned_user
                  ? 'border-green-200 bg-green-50 text-green-800'
                  : 'border-amber-200 bg-amber-50 text-amber-800'
              "
            >
              <template v-if="previewResult.matched">
                <span class="font-semibold">{{ previewResult.rule_name }}</span>
                ({{ __(previewResult.assignment_mode) }}) →
                <span class="font-semibold">
                  {{ previewResult.assigned_user_label || previewResult.assigned_user || __('No eligible user') }}
                </span>
                <span v-if="previewResult.used_fallback" class="ml-1 font-medium">
                  ({{ __('Fallback') }})
                </span>
              </template>
              <template v-else>
                {{ previewResult.reason }}
              </template>
            </div>
          </div>

          <!-- RULES LIST -->
          <div class="rounded-xl border border-outline-gray-2 bg-white p-5">
            <div v-if="!rules.length" class="py-8 text-center text-sm text-ink-gray-5">
              {{ __('No Lead Assignment Rules configured yet.') }}
            </div>

            <template v-else>
              <!-- Desktop Table -->
              <div class="hidden overflow-x-auto sm:block">
                <table class="min-w-full divide-y divide-outline-gray-1 text-left text-xs">
                  <thead>
                    <tr class="text-ink-gray-5">
                      <th class="py-2.5 pr-3 font-medium">{{ __('Priority') }}</th>
                      <th class="py-2.5 pr-3 font-medium">{{ __('Rule Name') }}</th>
                      <th class="py-2.5 pr-3 font-medium">{{ __('Conditions') }}</th>
                      <th class="py-2.5 pr-3 font-medium">{{ __('Strategy') }}</th>
                      <th class="py-2.5 pr-3 font-medium">{{ __('Fallback') }}</th>
                      <th class="py-2.5 pr-3 font-medium">{{ __('Status') }}</th>
                      <th v-if="canManage" class="py-2.5 text-right font-medium">{{ __('Actions') }}</th>
                    </tr>
                  </thead>
                  <tbody class="divide-y divide-outline-gray-1">
                    <tr v-for="rule in rules" :key="rule.name">
                      <td class="py-3 pr-3 font-medium tabular-nums text-ink-gray-8">{{ rule.priority }}</td>
                      <td class="py-3 pr-3 font-medium text-ink-gray-9">{{ rule.rule_name }}</td>
                      <td class="py-3 pr-3">
                        <div class="flex flex-wrap gap-1">
                          <span v-if="rule.source" class="rounded bg-surface-gray-2 px-1.5 py-0.5 text-[11px]">
                            {{ __('Source') }}: {{ rule.source }}
                          </span>
                          <span v-if="rule.campaign" class="rounded bg-surface-gray-2 px-1.5 py-0.5 text-[11px]">
                            {{ __('Campaign') }}: {{ rule.campaign }}
                          </span>
                          <span v-if="rule.utm_source" class="rounded bg-surface-gray-2 px-1.5 py-0.5 text-[11px]">
                            UTM: {{ rule.utm_source }}
                          </span>
                          <span v-if="rule.company_keyword" class="rounded bg-surface-gray-2 px-1.5 py-0.5 text-[11px]">
                            {{ __('Company') }}: {{ rule.company_keyword }}
                          </span>
                          <span
                            v-if="!rule.source && !rule.campaign && !rule.utm_source && !rule.company_keyword"
                            class="text-ink-gray-5"
                          >
                            {{ __('All Leads') }}
                          </span>
                        </div>
                      </td>
                      <td class="py-3 pr-3 text-ink-gray-7">
                        <div v-if="rule.assignment_mode === 'Specific User'">
                          <span>{{ rule.assign_to_user_label || rule.assign_to_user }}</span>
                          <span v-if="!rule.assign_to_eligible" class="ml-1 text-red-600">({{ __('Inactive') }})</span>
                        </div>
                        <div v-else>
                          <span>{{ __('Round Robin') }} ({{ rule.members.length }})</span>
                          <div v-if="rule.last_assigned_user" class="text-[11px] text-ink-gray-5">
                            {{ __('Last') }}: {{ rule.last_assigned_user_label || rule.last_assigned_user }}
                          </div>
                        </div>
                      </td>
                      <td class="py-3 pr-3 text-ink-gray-7">
                        <span>{{ rule.fallback_user_label || rule.fallback_user || '—' }}</span>
                        <span v-if="rule.fallback_user && !rule.fallback_eligible" class="ml-1 text-red-600">
                          ({{ __('Inactive') }})
                        </span>
                      </td>
                      <td class="py-3 pr-3">
                        <span
                          class="inline-flex rounded-full border px-2 py-0.5 text-[11px] font-medium"
                          :class="
                            rule.enabled
                              ? 'border-green-200 bg-green-50 text-green-700'
                              : 'border-outline-gray-2 bg-surface-gray-1 text-ink-gray-6'
                          "
                        >
                          {{ rule.enabled ? __('Enabled') : __('Disabled') }}
                        </span>
                      </td>
                      <td v-if="canManage" class="py-3 text-right">
                        <div class="inline-flex items-center gap-1">
                          <Button variant="ghost" size="sm" icon="edit-2" @click="openEdit(rule)" />
                          <Button variant="ghost" size="sm" icon="trash-2" @click="confirmDelete(rule)" />
                        </div>
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>

              <!-- Mobile Cards -->
              <div class="space-y-3 sm:hidden">
                <div
                  v-for="rule in rules"
                  :key="rule.name"
                  class="space-y-2 rounded-xl border border-outline-gray-2 bg-gray-50/70 p-3.5 text-xs"
                >
                  <div class="flex items-start justify-between gap-2">
                    <div>
                      <div class="font-semibold text-ink-gray-9">{{ rule.rule_name }}</div>
                      <div class="text-ink-gray-5">
                        {{ __('Priority') }}: {{ rule.priority }} · {{ __(rule.assignment_mode) }}
                      </div>
                    </div>
                    <span
                      class="rounded-full border px-2 py-0.5 text-[11px] font-medium"
                      :class="
                        rule.enabled
                          ? 'border-green-200 bg-green-50 text-green-700'
                          : 'border-outline-gray-2 bg-surface-gray-1 text-ink-gray-6'
                      "
                    >
                      {{ rule.enabled ? __('Enabled') : __('Disabled') }}
                    </span>
                  </div>
                  <div v-if="canManage" class="flex justify-end gap-2 pt-1">
                    <Button variant="subtle" size="sm" @click="openEdit(rule)">{{ __('Edit') }}</Button>
                    <Button variant="subtle" size="sm" @click="confirmDelete(rule)">{{ __('Delete') }}</Button>
                  </div>
                </div>
              </div>
            </template>
          </div>
        </template>
      </div>
    </div>

    <LeadAssignmentRuleModal v-model="showModal" :rule="editingRule" @saved="onRuleSaved" />

    <!-- Delete Confirmation Modal -->
    <div
      v-if="deletingRule"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/35 px-4"
      role="dialog"
      aria-modal="true"
      @click.self="deletingRule = null"
    >
      <div class="w-full max-w-md rounded-2xl bg-white p-6 shadow-2xl" style="background-color: #ffffff;">
        <h3 class="text-base font-semibold text-ink-gray-9">{{ __('Delete Assignment Rule') }}</h3>
        <p class="mt-2 text-sm text-ink-gray-6">
          {{ __('Are you sure you want to delete this rule?') }}
          <span class="font-medium text-ink-gray-9">{{ deletingRule.rule_name }}</span>
        </p>
        <div class="mt-5 flex justify-end gap-3">
          <Button :label="__('Cancel')" variant="subtle" :disabled="deleting" @click="deletingRule = null" />
          <Button
            :label="__('Delete')"
            variant="solid"
            class="!bg-red-600 !text-white hover:!bg-red-700"
            :loading="deleting"
            @click="executeDelete"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Button, call, toast } from 'frappe-ui'
import LayoutHeader from '@/components/LayoutHeader.vue'
import Link from '@/components/Controls/Link.vue'
import LeadAssignmentRuleModal from '@/components/Lead/LeadAssignmentRuleModal.vue'
import { isRecordPermissionError, recordErrorText } from '@/utils/recordErrors'

const router = useRouter()

const loading = ref(false)
const loadError = ref('')
const isPermissionError = ref(false)
const canManage = ref(false)
const rules = ref([])

const showModal = ref(false)
const editingRule = ref(null)
const deletingRule = ref(null)
const deleting = ref(false)

const showPreview = ref(false)
const previewing = ref(false)
const previewResult = ref(null)
const previewForm = reactive({
  source: '',
  campaign: '',
  utm_source: '',
  company_name: '',
})

async function loadRules() {
  loading.value = true
  loadError.value = ''
  isPermissionError.value = false
  try {
    const res = await call('doublet_crm.api.lead_routing.list_lead_assignment_rules')
    canManage.value = Boolean(res?.can_manage)
    rules.value = Array.isArray(res?.rules) ? res.rules : []
  } catch (e) {
    isPermissionError.value = isRecordPermissionError(e)
    loadError.value = recordErrorText(e) || __('Unable to load Lead Assignment Rules.')
  } finally {
    loading.value = false
  }
}

function openCreate() {
  editingRule.value = null
  showModal.value = true
}

function openEdit(rule) {
  editingRule.value = rule
  showModal.value = true
}

function onRuleSaved(res) {
  canManage.value = Boolean(res?.can_manage)
  rules.value = Array.isArray(res?.rules) ? res.rules : []
}

function confirmDelete(rule) {
  deletingRule.value = rule
}

async function executeDelete() {
  if (!deletingRule.value || deleting.value) return
  deleting.value = true
  try {
    const res = await call('doublet_crm.api.lead_routing.delete_lead_assignment_rule', {
      name: deletingRule.value.name,
    })
    rules.value = Array.isArray(res?.rules) ? res.rules : []
    deletingRule.value = null
    toast.success(__('Lead assignment rule deleted'))
  } catch (e) {
    toast.error(recordErrorText(e) || __('Unable to delete Lead Assignment Rule.'))
  } finally {
    deleting.value = false
  }
}

async function runPreview() {
  if (previewing.value) return
  previewing.value = true
  try {
    previewResult.value = await call('doublet_crm.api.lead_routing.preview_lead_assignment', previewForm)
  } catch (e) {
    toast.error(recordErrorText(e) || __('Unable to preview routing.'))
  } finally {
    previewing.value = false
  }
}

onMounted(loadRules)
</script>
