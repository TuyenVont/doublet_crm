<template>
  <div
    class="flex h-full flex-col overflow-hidden bg-surface-white"
  >
    <LayoutHeader>
      <template #left-header>
        <ViewBreadcrumbs
          routeName="Contacts"
        />
      </template>

      <template #right-header>
        <div class="flex flex-wrap items-center gap-2">
          <ListExportMenu
            doctype="DoubleT Contact"
            :filters="{ source: selectedSource }"
            :search="searchQuery"
            :tag="selectedTag"
          />
          <Button
            v-if="canCreate"
            variant="subtle"
            :label="__('Import')"
            iconLeft="upload"
            @click="showImportModal = true"
          />
          <Button
            v-if="canCreate"
            variant="solid"
            :label="__('Create')"
            iconLeft="plus"
            @click="openCreate"
          />
        </div>
      </template>
    </LayoutHeader>

    <div
      class="dt-list-toolbar flex flex-wrap items-center justify-between gap-2 border-b border-outline-gray-2/60 bg-surface-white px-4 py-3 sm:px-5"
    >
      <div
        class="flex min-w-0 flex-wrap flex-1 items-center gap-2"
      >
        <div class="w-full sm:w-64">
          <TextInput
            v-model="searchQuery"
            size="md"
            type="search"
            :placeholder="__('Search contacts...')"
          >
            <template #prefix>
              <FeatherIcon
                name="search"
                class="h-4 w-4 text-ink-gray-4"
              />
            </template>
          </TextInput>
        </div>

        <Dropdown
          :options="sourceDropdownOptions"
        >
          <template
            #default="{ open }"
          >
            <Button
              variant="subtle"
              :label="
                selectedSource ||
                __('All Sources')
              "
              :iconRight="
                open
                  ? 'chevron-up'
                  : 'chevron-down'
              "
            >
              <template #prefix>
                <FilterIcon
                  class="h-4 w-4"
                />
              </template>
            </Button>
          </template>
        </Dropdown>

        <TagFilterSelect
          v-model="selectedTag"
          doctype="DoubleT Contact"
          @docnames-resolved="taggedDocnames = $event"
        />

        <TeamRegionFilterSelect
          v-model:team="selectedTeam"
          v-model:region="selectedRegion"
          resolve-owners
          @owners-resolved="teamAllowedOwners = $event"
        />

        <SavedViewSelector
          doctype-name="DoubleT Contact"
          :current-filters="{ search: searchQuery, source: selectedSource, tag: selectedTag }"
          @apply-view="applySavedView"
          @clear-view="clearSavedView"
        />
      </div>

      <Button
        :tooltip="__('Refresh')"
        :icon="RefreshIcon"
        :loading="loading"
        @click="reload"
      />
    </div>

    <div
      class="relative flex min-h-0 flex-1 flex-col overflow-hidden"
    >
      <div
        v-if="
          loading &&
          !rows.length
        "
        class="flex h-64 items-center justify-center text-sm text-ink-gray-5"
      >
        <LoadingIndicator
          class="mr-2 size-5"
        />

        {{
          __('Loading contacts...')
        }}
      </div>

      <DealsListView
        v-else-if="filteredRows.length"
        doctype="DoubleT Contact"
        detailRoute="ContactDetail"
        detailParam="contactId"
        rowClickable
        :rows="filteredRows"
        :columns="columns"
        :rowCount="filteredRows.length"
        :totalCount="selectedTag || selectedTeam || selectedRegion ? filteredRows.length : totalCount"
        :options="{
          selectable: true,
          showTooltip: true,
          resizeColumn: true,
        }"
        @loadMore="loadMore"
      />

      <EmptyState
        v-else
        name="Contacts"
        :title="
          __('No Contacts Found')
        "
        :description="
          __(
            'No DoubleT contacts match the selected criteria.'
          )
        "
      />
    </div>

    <ContactCreateModal v-model="showCreateContact" @created="handleContactCreated" />
    <DataImportModal
      v-model="showImportModal"
      doctype="DoubleT Contact"
      @imported="reload"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import LayoutHeader from '@/components/LayoutHeader.vue'
import ViewBreadcrumbs from '@/components/ViewBreadcrumbs.vue'
import DealsListView from '@/components/ListViews/DealsListView.vue'
import EmptyState from '@/components/ListViews/EmptyState.vue'
import ContactCreateModal from '@/components/Modals/ContactCreateModal.vue'

import FilterIcon from '@/components/Icons/FilterIcon.vue'
import RefreshIcon from '@/components/Icons/RefreshIcon.vue'
import LoadingIndicator from '@/components/Icons/LoadingIndicator.vue'

import { useDoubleTContacts } from '@/composables/useDoubleTContacts'
import { getCreatePermission } from '@/utils/permissions'
import TagFilterSelect from '@/components/Common/TagFilterSelect.vue'
import TeamRegionFilterSelect from '@/components/Common/TeamRegionFilterSelect.vue'
import { filterRecordsByAllowedOwners } from '@/utils/teamScope'
import SavedViewSelector from '@/components/SavedViewSelector.vue'
import DataImportModal from '@/components/DataImportModal.vue'
import ListExportMenu from '@/components/ListExportMenu.vue'

import {
  Button,
  TextInput,
  Dropdown,
  FeatherIcon,
  call,
} from 'frappe-ui'

const router = useRouter()
const canCreate = ref(false)
const showCreateContact = ref(false)
const selectedTag = ref('')
const taggedDocnames = ref(null)
const selectedTeam = ref('')
const selectedRegion = ref('')
const teamAllowedOwners = ref(null)

const {
  loading,

  searchQuery,
  selectedSource,
  sourceOptions,

  columns,
  rows,

  totalCount,

  reload,
  loadMore,
} = useDoubleTContacts()

const showImportModal = ref(false)

function applySavedView(view) {
  const f = view?.filters || {}
  searchQuery.value = f.search || ''
  selectedSource.value = f.source || ''
  selectedTag.value = f.tag || ''
}

function clearSavedView() {
  searchQuery.value = ''
  selectedSource.value = ''
  selectedTag.value = ''
  selectedTeam.value = ''
  selectedRegion.value = ''
}

const filteredRows = computed(() => {
  let result = rows.value
  if (taggedDocnames.value !== null) {
    const allowed = new Set(taggedDocnames.value)
    result = result.filter((row) => allowed.has(row.name))
  }
  if (teamAllowedOwners.value !== null) {
    result = filterRecordsByAllowedOwners(result, teamAllowedOwners.value, 'contact_owner')
  }
  return result
})

const sourceDropdownOptions =
  computed(() => [
    {
      label: __('All Sources'),

      onClick: () => {
        selectedSource.value = ''
      },
    },

    ...sourceOptions.value.map(
      (source) => ({
        label: source,

        onClick: () => {
          selectedSource.value =
            source
        },
      })
    ),
  ])

function openCreate() {
  if (!canCreate.value) return
  showCreateContact.value = true
}

function handleContactCreated(contact) {
  reload()
  if (contact?.name) {
    router.push({ name: 'ContactDetail', params: { contactId: contact.name } })
  }
}

onMounted(async () => {
  const permission = await getCreatePermission(call, 'DoubleT Contact')
  canCreate.value = permission.allowed
})
</script>
