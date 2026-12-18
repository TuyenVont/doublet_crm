<template>
  <div v-if="visible" class="flex flex-wrap items-center gap-2">
    <select
      v-if="regions.length"
      :value="region"
      class="h-9 rounded-md border border-outline-gray-2 bg-white px-3 text-sm text-ink-gray-8"
      :aria-label="__('Filter by Region')"
      @change="onRegionChange"
    >
      <option value="">{{ __('All Regions') }}</option>
      <option v-for="item in regions" :key="item.value" :value="item.value">
        {{ item.label }}
      </option>
    </select>

    <select
      v-if="filteredTeams.length"
      :value="team"
      class="h-9 rounded-md border border-outline-gray-2 bg-white px-3 text-sm text-ink-gray-8"
      :aria-label="__('Filter by Team')"
      @change="onTeamChange"
    >
      <option value="">{{ __('All Teams') }}</option>
      <option v-for="item in filteredTeams" :key="item.value" :value="item.value">
        {{ item.label }}
      </option>
    </select>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { call } from 'frappe-ui'
import { canAccessTeamRegionFilters, filterTeamsByRegion } from '@/utils/teamScope'

const props = defineProps({
  team: { type: String, default: '' },
  region: { type: String, default: '' },
  resolveOwners: { type: Boolean, default: false },
})

const emit = defineEmits(['update:team', 'update:region', 'owners-resolved', 'scope-loaded'])

const myScope = ref(null)
const teams = ref([])
const regions = ref([])
const lastKey = ref(null)

const visible = computed(() => canAccessTeamRegionFilters(myScope.value) && (teams.value.length > 0 || regions.value.length > 0))
const filteredTeams = computed(() => filterTeamsByRegion(teams.value, props.region))

async function loadMyScope() {
  try {
    const res = await call('doublet_crm.api.team_scope.get_my_team_scope')
    myScope.value = res || null
    teams.value = res?.teams || []
    regions.value = res?.regions || []
    emit('scope-loaded', res || null)
  } catch {
    myScope.value = null
    teams.value = []
    regions.value = []
  }
}

async function resolveFilterOwners(teamVal, regionVal) {
  if (!props.resolveOwners) return
  const key = `${teamVal || ''}::${regionVal || ''}`
  if (lastKey.value === key) return
  lastKey.value = key
  if (!teamVal && !regionVal) {
    emit('owners-resolved', null)
    return
  }
  try {
    const res = await call('doublet_crm.api.team_scope.get_team_region_filter_owners', {
      team: teamVal || null,
      region: regionVal || null,
    })
    if (lastKey.value === key) {
      emit('owners-resolved', res?.owners ?? [])
    }
  } catch {
    if (lastKey.value === key) {
      emit('owners-resolved', [])
    }
  }
}

function onRegionChange(event) {
  const val = event.target.value || ''
  emit('update:region', val)
  if (props.team && val) {
    const stillValid = filterTeamsByRegion(teams.value, val).some((t) => t.value === props.team)
    if (!stillValid) emit('update:team', '')
  }
}

function onTeamChange(event) {
  emit('update:team', event.target.value || '')
}

watch(
  () => [props.team, props.region],
  ([t, r]) => {
    resolveFilterOwners(t, r)
  },
  { immediate: true },
)

onMounted(loadMyScope)
</script>
