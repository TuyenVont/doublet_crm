<template>
  <div class="flex h-full flex-col overflow-hidden bg-surface-white">
    <LayoutHeader>
      <template #left-header>
        <div class="flex items-center gap-2">
          <h1 class="text-lg-medium text-ink-gray-9">{{ __('Teams & Regions') }}</h1>
        </div>
      </template>

      <template #right-header>
        <div class="flex flex-wrap items-center gap-2">
          <Button
            v-if="canManage"
            variant="subtle"
            icon-left="plus"
            :label="__('New Region')"
            @click="openCreateRegion"
          />
          <Button
            v-if="canManage"
            variant="solid"
            icon-left="plus"
            :label="__('New Team')"
            @click="openCreateTeam"
          />
          <Button variant="subtle" icon="refresh-cw" :loading="loading" @click="loadAll" />
        </div>
      </template>
    </LayoutHeader>

    <div class="min-h-0 flex-1 overflow-y-auto bg-gray-50/70 p-4 sm:p-6">
      <div class="mx-auto max-w-6xl space-y-5">
        <div v-if="permissionDenied" class="rounded-xl border border-outline-gray-2 bg-white p-6 text-center" role="alert">
          <h2 class="font-semibold text-ink-gray-9">{{ __('Access denied') }}</h2>
          <p class="mt-1 text-sm text-ink-gray-5">{{ __('Only a CRM manager can change team structure.') }}</p>
        </div>

        <template v-else>
          <div v-if="errorMsg" class="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700" role="alert">
            {{ errorMsg }}
          </div>

          <div
            v-if="!canManage"
            class="rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-800"
            role="status"
          >
            {{ __('You can only see data within your team scope.') }}
          </div>

          <!-- Team Scope Settings -->
          <section class="rounded-xl border border-outline-gray-2 bg-white p-4 sm:p-5">
            <div class="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 class="text-base font-semibold text-ink-gray-9">{{ __('Team Scope Settings') }}</h2>
                <p class="mt-0.5 text-sm text-ink-gray-5">
                  {{ __('Control how Team Managers and Team Members access CRM records.') }}
                </p>
              </div>
              <Button
                v-if="canManage"
                variant="solid"
                size="sm"
                :loading="savingSettings"
                :label="__('Save Settings')"
                @click="saveSettings"
              />
            </div>

            <div class="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-3">
              <label class="flex items-center gap-2 text-sm text-ink-gray-8">
                <input
                  v-model="settings.team_scope_enabled"
                  type="checkbox"
                  :disabled="!canManage"
                  class="h-4 w-4 rounded border-outline-gray-3"
                />
                <span>{{ __('Enable Team Scope') }}</span>
              </label>

              <label class="flex items-center gap-2 text-sm text-ink-gray-8">
                <input
                  v-model="settings.team_manager_can_write"
                  type="checkbox"
                  :disabled="!canManage"
                  class="h-4 w-4 rounded border-outline-gray-3"
                />
                <span>{{ __('Team Manager Can Write') }}</span>
              </label>

              <label class="block space-y-1">
                <span class="text-xs font-medium text-ink-gray-6">{{ __('Member Peer Visibility') }}</span>
                <select
                  v-model="settings.member_peer_visibility"
                  :disabled="!canManage"
                  class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm disabled:bg-surface-gray-1"
                >
                  <option value="Own Only">{{ __('Own Only') }}</option>
                  <option value="Team Read-only">{{ __('Team Read-only') }}</option>
                </select>
              </label>
            </div>
          </section>

          <!-- Regions -->
          <section class="overflow-hidden rounded-xl border border-outline-gray-2 bg-white">
            <div class="border-b border-outline-gray-1 px-4 py-3 sm:px-5">
              <h2 class="text-base font-semibold text-ink-gray-9">{{ __('Regions') }}</h2>
            </div>

            <div v-if="loading && !regions.length" class="p-6 text-center text-sm text-ink-gray-5">
              {{ __('Loading...') }}
            </div>
            <div v-else-if="!regions.length" class="p-6 text-center text-sm text-ink-gray-5">
              {{ __('No regions configured yet.') }}
            </div>
            <div v-else class="overflow-x-auto">
              <table class="min-w-full divide-y divide-outline-gray-1 text-sm">
                <thead class="bg-surface-gray-1 text-left text-xs font-medium text-ink-gray-6">
                  <tr>
                    <th class="px-4 py-2.5">{{ __('Region Name') }}</th>
                    <th class="px-4 py-2.5">{{ __('Parent Region') }}</th>
                    <th class="px-4 py-2.5">{{ __('Status') }}</th>
                    <th v-if="canManage" class="px-4 py-2.5 text-right">{{ __('Actions') }}</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-outline-gray-1">
                  <tr v-for="r in regions" :key="r.name">
                    <td class="px-4 py-2.5 font-medium text-ink-gray-9">{{ r.region_name || r.name }}</td>
                    <td class="px-4 py-2.5 text-ink-gray-6">{{ r.parent_region || '—' }}</td>
                    <td class="px-4 py-2.5">
                      <span
                        class="inline-flex rounded-full px-2 py-0.5 text-xs font-medium"
                        :class="Number(r.enabled) ? 'bg-green-50 text-green-700' : 'bg-gray-100 text-gray-600'"
                      >
                        {{ Number(r.enabled) ? __('Enabled') : __('Disabled') }}
                      </span>
                    </td>
                    <td v-if="canManage" class="px-4 py-2.5 text-right">
                      <div class="inline-flex items-center gap-1">
                        <Button size="sm" variant="ghost" icon="edit-2" :aria-label="__('Edit')" @click="openEditRegion(r)" />
                        <Button size="sm" variant="ghost" icon="trash-2" :aria-label="__('Delete')" @click="askDelete('region', r)" />
                      </div>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </section>

          <!-- Teams -->
          <section class="overflow-hidden rounded-xl border border-outline-gray-2 bg-white">
            <div class="border-b border-outline-gray-1 px-4 py-3 sm:px-5">
              <h2 class="text-base font-semibold text-ink-gray-9">{{ __('Teams') }}</h2>
            </div>

            <div v-if="loading && !teams.length" class="p-6 text-center text-sm text-ink-gray-5">
              {{ __('Loading...') }}
            </div>
            <div v-else-if="!teams.length" class="p-6 text-center text-sm text-ink-gray-5">
              {{ __('No teams configured yet.') }}
            </div>
            <div v-else class="overflow-x-auto">
              <table class="min-w-full divide-y divide-outline-gray-1 text-sm">
                <thead class="bg-surface-gray-1 text-left text-xs font-medium text-ink-gray-6">
                  <tr>
                    <th class="px-4 py-2.5">{{ __('Team Name') }}</th>
                    <th class="px-4 py-2.5">{{ __('Region') }}</th>
                    <th class="px-4 py-2.5">{{ __('Parent Team') }}</th>
                    <th class="px-4 py-2.5">{{ __('Team Managers') }}</th>
                    <th class="px-4 py-2.5 text-right">{{ __('Active Members') }}</th>
                    <th class="px-4 py-2.5">{{ __('Status') }}</th>
                    <th v-if="canManage" class="px-4 py-2.5 text-right">{{ __('Actions') }}</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-outline-gray-1">
                  <tr v-for="t in teams" :key="t.name">
                    <td class="px-4 py-2.5 font-medium text-ink-gray-9">{{ t.team_name || t.name }}</td>
                    <td class="px-4 py-2.5 text-ink-gray-6">{{ t.region || '—' }}</td>
                    <td class="px-4 py-2.5 text-ink-gray-6">{{ t.parent_team || '—' }}</td>
                    <td class="px-4 py-2.5 text-ink-gray-7">
                      {{ t.manager_names?.length ? t.manager_names.join(', ') : '—' }}
                    </td>
                    <td class="px-4 py-2.5 text-right tabular-nums">{{ t.member_count ?? 0 }}</td>
                    <td class="px-4 py-2.5">
                      <span
                        class="inline-flex rounded-full px-2 py-0.5 text-xs font-medium"
                        :class="Number(t.enabled) ? 'bg-green-50 text-green-700' : 'bg-gray-100 text-gray-600'"
                      >
                        {{ Number(t.enabled) ? __('Enabled') : __('Disabled') }}
                      </span>
                    </td>
                    <td v-if="canManage" class="px-4 py-2.5 text-right">
                      <div class="inline-flex items-center gap-1">
                        <Button size="sm" variant="ghost" icon="edit-2" :aria-label="__('Edit')" @click="openEditTeam(t)" />
                        <Button size="sm" variant="ghost" icon="trash-2" :aria-label="__('Delete')" @click="askDelete('team', t)" />
                      </div>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </section>
        </template>
      </div>
    </div>

    <RegionModal
      v-model="regionModalOpen"
      :region="editingRegion"
      :all-regions="regions"
      @saved="loadAll"
    />

    <TeamModal
      v-model="teamModalOpen"
      :team="editingTeam"
      :all-teams="teams"
      :regions="regions"
      :candidates="candidates"
      @saved="loadAll"
    />

    <Dialog v-model="deleteDialogOpen" :options="{ size: 'sm' }">
      <template #body-title>
        <h3 class="text-base font-semibold text-ink-gray-9">{{ __('Confirm Delete') }}</h3>
      </template>
      <template #body-content>
        <p class="bg-white text-sm text-ink-gray-7">
          {{ deleteTarget?.kind === 'region'
            ? __('Are you sure you want to delete this region?')
            : __('Are you sure you want to delete this team?') }}
          <strong class="font-medium text-ink-gray-9">{{ deleteTarget?.label }}</strong>
        </p>
      </template>
      <template #actions>
        <div class="flex w-full items-center justify-end gap-2">
          <Button variant="subtle" :label="__('Cancel')" @click="deleteDialogOpen = false" />
          <Button variant="solid" theme="red" :loading="deleting" :label="__('Delete')" @click="executeDelete" />
        </div>
      </template>
    </Dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { Button, Dialog, call } from 'frappe-ui'
import LayoutHeader from '@/components/LayoutHeader.vue'
import RegionModal from '@/components/Settings/RegionModal.vue'
import TeamModal from '@/components/Settings/TeamModal.vue'
import { normalizeTeamScopeSettings } from '@/utils/teamScope'
import { isPermissionError } from '@/utils/reportFilters'
import { message } from '@/utils/quotation'

const loading = ref(false)
const savingSettings = ref(false)
const deleting = ref(false)
const permissionDenied = ref(false)
const errorMsg = ref('')
const canManage = ref(false)

const settings = reactive({
  team_scope_enabled: false,
  team_manager_can_write: true,
  member_peer_visibility: 'Own Only',
})

const regions = ref([])
const teams = ref([])
const candidates = ref([])

const regionModalOpen = ref(false)
const editingRegion = ref(null)
const teamModalOpen = ref(false)
const editingTeam = ref(null)
const deleteDialogOpen = ref(false)
const deleteTarget = ref(null)

async function loadAll() {
  loading.value = true
  errorMsg.value = ''
  permissionDenied.value = false
  try {
    const [settingsRes, regionsRes, teamsRes] = await Promise.all([
      call('doublet_crm.api.team_scope.get_team_scope_settings_api'),
      call('doublet_crm.api.team_scope.list_regions', { include_disabled: 1 }),
      call('doublet_crm.api.team_scope.list_teams', { include_disabled: 1 }),
    ])
    canManage.value = Boolean(settingsRes?.can_manage)
    Object.assign(settings, normalizeTeamScopeSettings(settingsRes?.settings || {}))
    regions.value = regionsRes?.regions || []
    teams.value = teamsRes?.teams || []

    if (canManage.value) {
      const candRes = await call('doublet_crm.api.team_scope.list_team_candidates')
      candidates.value = candRes?.candidates || []
    }
  } catch (err) {
    if (isPermissionError(err)) {
      permissionDenied.value = true
    } else {
      errorMsg.value = message(err)
    }
  } finally {
    loading.value = false
  }
}

async function saveSettings() {
  errorMsg.value = ''
  savingSettings.value = true
  try {
    const res = await call('doublet_crm.api.team_scope.save_team_scope_settings', {
      payload: {
        team_scope_enabled: settings.team_scope_enabled ? 1 : 0,
        team_manager_can_write: settings.team_manager_can_write ? 1 : 0,
        member_peer_visibility: settings.member_peer_visibility,
      },
    })
    Object.assign(settings, normalizeTeamScopeSettings(res?.settings || {}))
  } catch (err) {
    errorMsg.value = message(err)
  } finally {
    savingSettings.value = false
  }
}

function openCreateRegion() {
  editingRegion.value = null
  regionModalOpen.value = true
}

function openEditRegion(region) {
  editingRegion.value = region
  regionModalOpen.value = true
}

function openCreateTeam() {
  editingTeam.value = null
  teamModalOpen.value = true
}

function openEditTeam(team) {
  editingTeam.value = team
  teamModalOpen.value = true
}

function askDelete(kind, item) {
  deleteTarget.value = {
    kind,
    name: item.name,
    label: item.team_name || item.region_name || item.name,
  }
  deleteDialogOpen.value = true
}

async function executeDelete() {
  if (!deleteTarget.value) return
  deleting.value = true
  errorMsg.value = ''
  try {
    const method =
      deleteTarget.value.kind === 'region'
        ? 'doublet_crm.api.team_scope.delete_region'
        : 'doublet_crm.api.team_scope.delete_team'
    await call(method, { name: deleteTarget.value.name })
    deleteDialogOpen.value = false
    deleteTarget.value = null
    await loadAll()
  } catch (err) {
    errorMsg.value = message(err)
    deleteDialogOpen.value = false
  } finally {
    deleting.value = false
  }
}

onMounted(loadAll)
</script>
