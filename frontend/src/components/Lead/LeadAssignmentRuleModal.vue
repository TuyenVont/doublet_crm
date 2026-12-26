<template>
  <div
    v-if="modelValue"
    class="fixed inset-0 z-50 flex items-center justify-center bg-black/35 px-4 py-6"
    role="dialog"
    aria-modal="true"
    @click.self="closeModal"
  >
    <div
      class="flex max-h-[90vh] w-full max-w-[640px] flex-col overflow-hidden rounded-2xl bg-white shadow-2xl"
      style="background-color: #ffffff;"
    >
      <!-- Header -->
      <div class="flex items-center justify-between border-b border-outline-gray-2 px-6 py-4">
        <h2 class="text-base font-semibold text-ink-gray-9">
          {{ draft.name ? __('Edit Assignment Rule') : __('New Assignment Rule') }}
        </h2>
        <Button variant="ghost" icon="x" size="sm" :disabled="saving" @click="closeModal" />
      </div>

      <!-- Body -->
      <div class="min-h-0 flex-1 space-y-5 overflow-y-auto px-6 py-5">
        <p
          v-if="formError"
          role="alert"
          class="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700"
        >
          {{ formError }}
        </p>

        <!-- Basic -->
        <div class="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <label class="block space-y-1 sm:col-span-2">
            <span class="text-xs font-medium text-ink-gray-7">{{ __('Rule Name') }} *</span>
            <input
              v-model="draft.rule_name"
              type="text"
              :placeholder="__('e.g. Facebook Inbound Round Robin')"
              class="h-9 w-full rounded-md border border-outline-gray-2 bg-white px-3 text-sm"
            />
          </label>

          <label class="block space-y-1">
            <span class="text-xs font-medium text-ink-gray-7">{{ __('Priority') }} *</span>
            <input
              v-model.number="draft.priority"
              type="number"
              min="1"
              max="9999"
              class="h-9 w-full rounded-md border border-outline-gray-2 bg-white px-3 text-sm tabular-nums"
            />
          </label>
        </div>

        <label class="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-ink-gray-8">
          <input
            type="checkbox"
            :checked="Boolean(draft.enabled)"
            class="rounded border-outline-gray-3"
            @change="draft.enabled = $event.target.checked ? 1 : 0"
          />
          <span>{{ __('Enabled') }}</span>
        </label>

        <!-- Match Conditions -->
        <div class="space-y-3 rounded-xl border border-outline-gray-2 bg-gray-50/70 p-4">
          <div>
            <h3 class="text-xs font-semibold text-ink-gray-8">{{ __('Match Conditions (AND)') }}</h3>
            <p class="text-[11px] text-ink-gray-5">
              {{ __('Leave any condition blank to match all values.') }}
            </p>
          </div>

          <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div class="min-w-0 space-y-1">
              <span class="text-xs text-ink-gray-6">{{ __('Source') }}</span>
              <div class="max-w-full [&_*]:max-w-full">
                <Link
                  :value="draft.source"
                  doctype="DoubleT Lead Source"
                  size="control"
                  :placeholder="__('Any Source')"
                  @change="(val) => (draft.source = val || '')"
                />
              </div>
            </div>

            <div class="min-w-0 space-y-1">
              <span class="text-xs text-ink-gray-6">{{ __('Campaign') }}</span>
              <div class="max-w-full [&_*]:max-w-full">
                <Link
                  :value="draft.campaign"
                  doctype="DoubleT Campaign"
                  size="control"
                  :placeholder="__('Any Campaign')"
                  @change="(val) => (draft.campaign = val || '')"
                />
              </div>
            </div>

            <label class="block space-y-1">
              <span class="text-xs text-ink-gray-6">{{ __('UTM Source') }}</span>
              <input
                v-model="draft.utm_source"
                type="text"
                :placeholder="__('e.g. facebook, google, ai_chat')"
                class="h-9 w-full rounded-md border border-outline-gray-2 bg-white px-3 text-sm"
              />
            </label>

            <label class="block space-y-1">
              <span class="text-xs text-ink-gray-6">{{ __('Company Keyword') }}</span>
              <input
                v-model="draft.company_keyword"
                type="text"
                :placeholder="__('Matches substring in Company Name')"
                class="h-9 w-full rounded-md border border-outline-gray-2 bg-white px-3 text-sm"
              />
            </label>
          </div>
        </div>

        <!-- Strategy -->
        <div class="space-y-3 rounded-xl border border-outline-gray-2 bg-gray-50/70 p-4">
          <h3 class="text-xs font-semibold text-ink-gray-8">{{ __('Assignment Strategy') }}</h3>

          <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <label class="block space-y-1">
              <span class="text-xs text-ink-gray-6">{{ __('Assignment Mode') }} *</span>
              <select
                v-model="draft.assignment_mode"
                class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm"
              >
                <option v-for="mode in LEAD_ASSIGNMENT_MODES" :key="mode" :value="mode">
                  {{ __(mode) }}
                </option>
              </select>
            </label>

            <div class="space-y-1">
              <span class="text-xs text-ink-gray-6">{{ __('Fallback User') }}</span>
              <Link
                :value="draft.fallback_user"
                doctype="User"
                size="control"
                :placeholder="__('Optional fallback user')"
                @change="(val) => (draft.fallback_user = val || '')"
              />
            </div>
          </div>

          <div v-if="draft.assignment_mode === 'Specific User'" class="space-y-1">
            <span class="text-xs text-ink-gray-6">{{ __('Assign To User') }} *</span>
            <Link
              :value="draft.assign_to_user"
              doctype="User"
              size="control"
              :placeholder="__('Select User')"
              @change="(val) => (draft.assign_to_user = val || '')"
            />
          </div>

          <div v-else class="space-y-2">
            <div class="flex items-center justify-between">
              <span class="text-xs font-medium text-ink-gray-7">{{ __('Round Robin Members') }} *</span>
              <Button variant="subtle" size="sm" iconLeft="plus" @click="addMember">
                {{ __('Add Member') }}
              </Button>
            </div>

            <div v-if="!draft.members.length" class="text-xs text-ink-gray-5">
              {{ __('No members added yet.') }}
            </div>

            <div
              v-for="(member, idx) in draft.members"
              :key="member._key"
              class="flex flex-wrap items-center gap-2 rounded-lg border border-outline-gray-2 bg-white p-2.5"
            >
              <div class="min-w-[200px] flex-1">
                <Link
                  :value="member.user"
                  doctype="User"
                  size="control"
                  :placeholder="__('Select User')"
                  @change="(val) => (member.user = val || '')"
                />
              </div>

              <label class="inline-flex cursor-pointer items-center gap-1.5 text-xs text-ink-gray-7">
                <input
                  type="checkbox"
                  :checked="Boolean(member.enabled)"
                  class="rounded border-outline-gray-3"
                  @change="member.enabled = $event.target.checked ? 1 : 0"
                />
                <span>{{ __('Enabled') }}</span>
              </label>

              <Button
                variant="ghost"
                size="sm"
                icon="trash-2"
                :aria-label="__('Remove member')"
                @click="removeMember(idx)"
              />
            </div>
          </div>
        </div>

        <label class="block space-y-1">
          <span class="text-xs text-ink-gray-6">{{ __('Notes') }}</span>
          <textarea
            v-model="draft.notes"
            rows="2"
            class="w-full resize-y rounded-md border border-outline-gray-2 bg-white px-3 py-2 text-sm"
          />
        </label>
      </div>

      <!-- Footer -->
      <div class="flex items-center justify-end gap-3 border-t border-outline-gray-2 bg-surface-gray-1 px-6 py-4">
        <Button :label="__('Cancel')" variant="subtle" :disabled="saving" @click="closeModal" />
        <Button :label="__('Save Rule')" variant="solid" :loading="saving" :disabled="saving" @click="submitRule" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { Button, call, toast } from 'frappe-ui'
import Link from '@/components/Controls/Link.vue'
import { recordErrorText } from '@/utils/recordErrors'
import {
  LEAD_ASSIGNMENT_MODES,
  createEmptyAssignmentRule,
  normalizeRuleForEdit,
  validateAssignmentRule,
} from '@/utils/leadRouting'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  rule: { type: Object, default: null },
})

const emit = defineEmits(['update:modelValue', 'saved'])

const saving = ref(false)
const formError = ref('')
const draft = ref(createEmptyAssignmentRule())

watch(
  () => [props.modelValue, props.rule],
  ([open, rule]) => {
    if (!open) return
    formError.value = ''
    draft.value = rule ? normalizeRuleForEdit(rule) : createEmptyAssignmentRule()
  },
  { immediate: true },
)

function addMember() {
  draft.value.members.push({
    _key: `member-${Date.now()}-${draft.value.members.length}`,
    user: '',
    enabled: 1,
  })
}

function removeMember(idx) {
  draft.value.members.splice(idx, 1)
}

function closeModal() {
  if (saving.value) return
  emit('update:modelValue', false)
}

async function submitRule() {
  if (saving.value) return
  const check = validateAssignmentRule(draft.value, __)
  if (!check.valid) {
    formError.value = check.error
    return
  }

  saving.value = true
  formError.value = ''
  try {
    const res = await call('doublet_crm.api.lead_routing.save_lead_assignment_rule', {
      data: draft.value,
    })
    toast.success(__('Lead assignment rule saved'))
    emit('update:modelValue', false)
    emit('saved', res)
  } catch (e) {
    formError.value = recordErrorText(e) || __('Unable to save Lead Assignment Rule.')
  } finally {
    saving.value = false
  }
}
</script>
