<template>
  <Dialog v-model="open" :options="{ size: 'xl' }">
    <template #body-title>
      <h3 class="text-base font-semibold text-ink-gray-9">
        {{ team?.name ? __('Edit Team') : __('New Team') }}
      </h3>
    </template>

    <template #body-content>
      <div class="max-h-[70vh] space-y-4 overflow-y-auto bg-white pr-1">
        <div v-if="errorMsg" class="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700" role="alert">
          {{ errorMsg }}
        </div>

        <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <label class="block space-y-1">
            <span class="text-xs font-medium text-ink-gray-7">
              {{ __('Team Name') }} <span class="text-red-500">*</span>
            </span>
            <input
              v-model="form.team_name"
              type="text"
              :disabled="Boolean(form.name)"
              class="h-9 w-full rounded-md border border-outline-gray-2 bg-white px-3 text-sm disabled:bg-surface-gray-1"
              :placeholder="__('e.g. Enterprise North')"
            />
          </label>

          <label class="block space-y-1">
            <span class="text-xs font-medium text-ink-gray-7">{{ __('Region') }}</span>
            <select
              v-model="form.region"
              class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm"
            >
              <option value="">{{ __('No Region') }}</option>
              <option v-for="r in regions" :key="r.name" :value="r.name">
                {{ r.region_name || r.name }}
              </option>
            </select>
          </label>

          <label class="block space-y-1">
            <span class="text-xs font-medium text-ink-gray-7">{{ __('Parent Team') }}</span>
            <select
              v-model="form.parent_team"
              class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm"
            >
              <option value="">{{ __('None') }}</option>
              <option v-for="t in parentOptions" :key="t.name" :value="t.name">
                {{ t.team_name || t.name }}
              </option>
            </select>
          </label>

          <div class="flex flex-col justify-end gap-2 pb-1">
            <label class="flex items-center gap-2 text-sm text-ink-gray-8">
              <input v-model="form.enabled" type="checkbox" class="h-4 w-4 rounded border-outline-gray-3" />
              <span>{{ __('Enabled') }}</span>
            </label>
            <label class="flex items-center gap-2 text-sm text-ink-gray-8">
              <input v-model="form.include_child_teams" type="checkbox" class="h-4 w-4 rounded border-outline-gray-3" />
              <span>{{ __('Include child teams') }}</span>
            </label>
          </div>
        </div>

        <label class="block space-y-1">
          <span class="text-xs font-medium text-ink-gray-7">{{ __('Description') }}</span>
          <textarea
            v-model="form.description"
            rows="2"
            class="w-full rounded-md border border-outline-gray-2 bg-white px-3 py-2 text-sm"
          />
        </label>

        <!-- Members -->
        <div class="space-y-2 rounded-lg border border-outline-gray-2 p-3">
          <div class="flex items-center justify-between">
            <h4 class="text-sm font-medium text-ink-gray-9">{{ __('Team Members') }}</h4>
            <Button size="sm" variant="subtle" icon-left="plus" :label="__('Add Member')" @click="addMember" />
          </div>

          <div v-if="!form.members.length" class="py-4 text-center text-sm text-ink-gray-5">
            {{ __('No members added yet.') }}
          </div>

          <div v-else class="space-y-2">
            <div
              v-for="(member, idx) in form.members"
              :key="idx"
              class="grid grid-cols-1 items-center gap-2 rounded-md border border-outline-gray-1 bg-surface-gray-1 p-2 sm:grid-cols-12"
            >
              <div class="sm:col-span-6">
                <select
                  v-model="member.user"
                  class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm"
                >
                  <option value="">{{ __('Select User') }}</option>
                  <option v-for="c in candidates" :key="c.value" :value="c.value">
                    {{ c.label }} ({{ c.value }})
                  </option>
                </select>
              </div>
              <div class="sm:col-span-3">
                <select
                  v-model="member.team_role"
                  class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm"
                >
                  <option value="Member">{{ __('Team Member') }}</option>
                  <option value="Manager">{{ __('Team Manager') }}</option>
                </select>
              </div>
              <div class="flex items-center justify-between gap-2 sm:col-span-3">
                <label class="flex items-center gap-1.5 text-xs text-ink-gray-7">
                  <input v-model="member.is_active" type="checkbox" class="h-4 w-4 rounded border-outline-gray-3" />
                  <span>{{ __('Active') }}</span>
                </label>
                <Button
                  size="sm"
                  variant="ghost"
                  icon="trash-2"
                  :aria-label="__('Remove Member')"
                  @click="removeMember(idx)"
                />
              </div>
            </div>
          </div>
        </div>
      </div>
    </template>

    <template #actions>
      <div class="flex w-full items-center justify-end gap-2">
        <Button variant="subtle" :label="__('Cancel')" @click="open = false" />
        <Button variant="solid" :loading="saving" :label="__('Save Team')" @click="save" />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { Button, Dialog, call } from 'frappe-ui'
import { normalizeTeamPayload, validateTeamForm } from '@/utils/teamScope'
import { message } from '@/utils/quotation'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  team: { type: Object, default: null },
  allTeams: { type: Array, default: () => [] },
  regions: { type: Array, default: () => [] },
  candidates: { type: Array, default: () => [] },
})

const emit = defineEmits(['update:modelValue', 'saved'])

const open = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

const form = reactive({
  name: '',
  team_name: '',
  region: '',
  parent_team: '',
  enabled: true,
  include_child_teams: true,
  description: '',
  members: [],
})
const saving = ref(false)
const errorMsg = ref('')

const parentOptions = computed(() =>
  (props.allTeams || []).filter((t) => t.name !== form.name),
)

watch(
  () => [props.modelValue, props.team],
  ([isOpen]) => {
    if (!isOpen) return
    errorMsg.value = ''
    const t = props.team || {}
    form.name = t.name || ''
    form.team_name = t.team_name || ''
    form.region = t.region || ''
    form.parent_team = t.parent_team || ''
    form.enabled = t.enabled === undefined ? true : Boolean(Number(t.enabled))
    form.include_child_teams = t.include_child_teams === undefined ? true : Boolean(Number(t.include_child_teams))
    form.description = t.description || ''
    form.members = (t.members || []).map((m) => ({
      user: m.user || '',
      team_role: m.team_role || 'Member',
      is_active: m.is_active === undefined ? true : Boolean(Number(m.is_active)),
    }))
  },
  { immediate: true },
)

function addMember() {
  form.members.push({ user: '', team_role: 'Member', is_active: true })
}

function removeMember(idx) {
  form.members.splice(idx, 1)
}

async function save() {
  errorMsg.value = ''
  const errs = validateTeamForm(form)
  const firstErr = Object.values(errs)[0]
  if (firstErr) {
    errorMsg.value = __(firstErr)
    return
  }
  saving.value = true
  try {
    await call('doublet_crm.api.team_scope.save_team', {
      payload: normalizeTeamPayload(form),
    })
    emit('saved')
    open.value = false
  } catch (err) {
    errorMsg.value = message(err)
  } finally {
    saving.value = false
  }
}
</script>
