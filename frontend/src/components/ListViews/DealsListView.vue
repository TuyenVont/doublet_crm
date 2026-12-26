<template>
  <div class="flex h-full min-h-0 flex-col">
    <ListView
      class="min-h-0 flex-1 overflow-hidden [&_a:focus-visible]:outline [&_a:focus-visible]:outline-2 [&_a:focus-visible]:outline-offset-[-2px] [&_a:focus-visible]:outline-blue-500"
      :columns="normalizedColumns"
      :rows="rows"
      :options="{
        getRowRoute: rowClickable && detailRoute ? getRowRoute : null,
        selectable: options.selectable,
        showTooltip: options.showTooltip,
        resizeColumn: options.resizeColumn,
      }"
      row-key="name"
      @update:selections="(selections) => emit('selectionsChanged', selections)"
    >
      <ListHeader
        class="sm:mx-5 mx-3"
        @columnWidthUpdated="emit('columnWidthUpdated')"
      >
        <ListHeaderItem
          v-for="column in normalizedColumns"
          :key="column.key"
          :item="column"
          @columnWidthUpdated="onColumnWidthUpdated(column)"
        />
      </ListHeader>
      <ListRows
        v-slot="{ idx, column, item, row }"
        :rows="rows"
        :doctype="doctype"
      >
        <ListRowItem :item="item" :align="column.align" class="overflow-hidden">
          <template #prefix>
            <div v-if="column.key === 'stage'">
              <IndicatorIcon :class="item.color" />
            </div>
            <div v-else-if="column.key === 'deal_owner'">
              <Avatar
                v-if="item.full_name"
                class="flex items-center"
                :label="item.full_name"
                size="sm"
              />
            </div>
          </template>
          <template #default="{ label }">
            <div
              v-if="column.key === 'modified'"
              class="truncate text-base"
            >
              <Tooltip :text="item.label">
                <div>{{ item.timeAgo }}</div>
              </Tooltip>
            </div>
            <button
              v-else-if="label && column.key === normalizedColumns[0]?.key && detailRoute && !rowClickable"
              type="button"
              class="truncate text-left text-base hover:underline"
              @click.stop="openDetail(row.name)"
            >{{ label }}</button>
            <div v-else-if="label" class="truncate text-base">{{ label }}</div>
          </template>
        </ListRowItem>
      </ListRows>
      <ListSelectBanner>
        <template #actions="{ selections, unselectAll }">
          <Button
            variant="subtle"
            :label="__('Clear Selection')"
            @click="unselectAll"
          />
        </template>
      </ListSelectBanner>
    </ListView>
    <ListFooterBar
      v-if="showFooter && (rowCount || rows.length)"
      class="shrink-0"
      :shown="rowCount || rows.length"
      :total="totalCount || rowCount || rows.length"
      :entity-key="doctype"
      :has-more="hasMore"
      :loading="loading"
      @loadMore="emit('loadMore')"
    />
  </div>
</template>

<script setup>
import { toRef } from 'vue'
import { useRouter } from 'vue-router'

import IndicatorIcon from '@/components/Icons/IndicatorIcon.vue'
import ListRows from '@/components/ListViews/ListRows.vue'
import ListFooterBar from '@/components/ListViews/ListFooterBar.vue'
import { useListViewColumnResize } from '@/composables/useListViewColumnResize'
import {
  Avatar,
  ListView,
  ListHeader,
  ListHeaderItem,
  ListRowItem,
  ListSelectBanner,
  Tooltip,
  Button,
} from 'frappe-ui'

const router = useRouter()

const props = defineProps({
  doctype: { type: String, default: 'DoubleT Deal' },
  detailRoute: { type: String, default: '' },
  detailParam: { type: String, default: 'id' },
  rowClickable: { type: Boolean, default: false },
  rows: { type: Array, required: true },
  columns: { type: Array, required: true },
  rowCount: { type: Number, default: 0 },
  totalCount: { type: Number, default: 0 },
  showFooter: { type: Boolean, default: true },
  hasMore: { type: Boolean, default: false },
  loading: { type: Boolean, default: false },
  options: {
    type: Object,
    default: () => ({
      selectable: true,
      showTooltip: true,
      resizeColumn: false,
    }),
  },
})

const { normalizedColumns, handleColumnWidthUpdated } = useListViewColumnResize(
  `listview_${props.doctype.toLowerCase().replace(/\s+/g, '_')}`,
  toRef(props, 'columns')
)

function onColumnWidthUpdated(column) {
  handleColumnWidthUpdated(column)
  emit('columnWidthUpdated', column)
}

function openDetail(name) {
  const rowRoute = getRowRoute({ name })
  if (rowRoute) router.push(rowRoute)
}

function getRowRoute(row) {
  if (!props.detailRoute || !row?.name) return null

  return {
    name: props.detailRoute,
    params: { [props.detailParam]: row.name },
  }
}

const emit = defineEmits([
  'loadMore',
  'columnWidthUpdated',
  'selectionsChanged',
])
</script>
