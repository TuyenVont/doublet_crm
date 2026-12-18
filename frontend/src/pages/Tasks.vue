<template>
  <div class="flex h-full flex-col overflow-hidden bg-surface-white">
    <LayoutHeader>
      <template #left-header>
        <ViewBreadcrumbs routeName="Tasks" />
      </template>

      <template #right-header>
        <div class="flex flex-wrap items-center gap-2">
          <div
            v-if="!focusedTask"
            class="inline-flex rounded-md border border-outline-gray-2 bg-surface-white p-0.5"
          >
            <button
              type="button"
              class="rounded px-2.5 py-1 text-xs font-medium transition-colors"
              :class="taskViewMode === 'list' ? 'bg-surface-gray-2 text-ink-gray-9' : 'text-ink-gray-6 hover:text-ink-gray-9'"
              @click="setTaskViewMode('list')"
            >
              {{ __('List') }}
            </button>
            <button
              type="button"
              class="rounded px-2.5 py-1 text-xs font-medium transition-colors"
              :class="taskViewMode === 'triage' ? 'bg-ink-gray-9 text-white' : 'text-ink-gray-6 hover:text-ink-gray-9'"
              @click="setTaskViewMode('triage')"
            >
              {{ __('Triage Queue') }}
            </button>
          </div>
          <ListExportMenu
            v-if="!focusedTask"
            doctype="DoubleT Task"
            :filters="{ status: statusFilter, priority: priorityFilter }"
          />
          <Button
            v-if="canCreate && !focusedTask"
            variant="solid"
            :label="__('Create Task')"
            iconLeft="plus"
            @click="startCreate"
          />
        </div>
      </template>
    </LayoutHeader>

    <!-- Compact Summary Strip -->
    <div
      v-if="!focusedTask"
      class="grid grid-cols-3 gap-2 border-b border-outline-gray-2/60 bg-surface-white px-3 py-2.5 sm:gap-3 sm:px-5"
      :aria-busy="loading && !tasks.length"
    >
      <!-- Total tasks -->
      <div class="flex min-w-0 items-center justify-between gap-2 rounded-lg border border-outline-gray-2 bg-surface-white px-2.5 py-2 sm:px-3.5 sm:py-2.5">
        <div class="min-w-0">
          <div class="truncate text-xs font-medium text-ink-gray-6">
            {{ __('Total tasks') }}
          </div>
          <div
            v-if="loading && !tasks.length"
            class="mt-1 h-5 w-10 animate-pulse rounded bg-surface-gray-2"
          />
          <div
            v-else
            class="mt-0.5 text-lg font-semibold leading-tight text-ink-gray-9 tabular-nums"
          >
            {{ tasks.length }}
          </div>
        </div>
        <span class="hidden size-7 shrink-0 items-center justify-center rounded-md bg-surface-gray-2 text-ink-gray-7 sm:inline-flex">
          <FeatherIcon name="check-square" class="size-4" />
        </span>
      </div>

      <!-- In progress (quick filter) -->
      <button
        type="button"
        class="flex min-w-0 items-center justify-between gap-2 rounded-lg border px-2.5 py-2 text-left transition-colors sm:px-3.5 sm:py-2.5"
        :class="
          statusFilter === 'In Progress'
            ? 'border-blue-300 bg-blue-50/70 ring-1 ring-blue-200'
            : 'border-outline-gray-2 bg-surface-white hover:bg-surface-gray-1/60'
        "
        :aria-pressed="statusFilter === 'In Progress'"
        @click="statusFilter = statusFilter === 'In Progress' ? '' : 'In Progress'"
      >
        <div class="min-w-0">
          <div class="truncate text-xs font-medium text-ink-gray-6">
            {{ __('In progress') }}
          </div>
          <div
            v-if="loading && !tasks.length"
            class="mt-1 h-5 w-10 animate-pulse rounded bg-surface-gray-2"
          />
          <div
            v-else
            class="mt-0.5 text-lg font-semibold leading-tight text-ink-gray-9 tabular-nums"
          >
            {{ tasks.filter((t) => t.status === 'In Progress').length }}
          </div>
        </div>
        <span class="hidden size-7 shrink-0 items-center justify-center rounded-md bg-blue-50 text-blue-600 sm:inline-flex">
          <FeatherIcon name="clock" class="size-4" />
        </span>
      </button>

      <!-- Overdue (quick filter) -->
      <button
        type="button"
        class="flex min-w-0 items-center justify-between gap-2 rounded-lg border px-2.5 py-2 text-left transition-colors sm:px-3.5 sm:py-2.5"
        :class="
          dueFilter === 'Overdue'
            ? 'border-red-400 bg-red-50 ring-1 ring-red-300'
            : 'border-red-200/80 bg-red-50/60 hover:bg-red-50'
        "
        :aria-pressed="dueFilter === 'Overdue'"
        @click="dueFilter = dueFilter === 'Overdue' ? 'All' : 'Overdue'"
      >
        <div class="min-w-0">
          <div class="truncate text-xs font-medium text-red-600">
            {{ __('Overdue') }}
          </div>
          <div
            v-if="loading && !tasks.length"
            class="mt-1 h-5 w-10 animate-pulse rounded bg-red-100"
          />
          <div
            v-else
            class="mt-0.5 text-lg font-semibold leading-tight text-red-600 tabular-nums"
          >
            {{ tasks.filter((t) => isOverdue(t)).length }}
          </div>
        </div>
        <span class="hidden size-7 shrink-0 items-center justify-center rounded-md bg-red-100/80 text-red-600 sm:inline-flex">
          <FeatherIcon name="alert-circle" class="size-4" />
        </span>
      </button>
    </div>

    <!-- Filter Toolbar (synced with LeadsView.vue) -->
    <div
      class="flex flex-wrap items-center justify-between gap-2 border-b border-outline-gray-2/60 bg-surface-white px-3 py-2.5 sm:px-5 sm:py-3"
    >
      <div
        v-if="focusedTask"
        class="flex min-w-0 flex-wrap items-center gap-2"
      >
        <Button
          variant="subtle"
          iconLeft="arrow-left"
          :label="__('All tasks')"
          @click="clearFocusedTask"
        />
        <span class="truncate text-sm text-ink-gray-6">
          {{ __('Task') }} {{ focusedTask }}
        </span>
      </div>

      <div
        v-else
        class="flex min-w-0 flex-1 flex-wrap items-center gap-2"
      >
        <!-- My Tasks -->
        <button
          type="button"
          class="inline-flex h-7 cursor-pointer select-none items-center gap-1.5 rounded border px-2.5 text-sm font-medium transition-colors"
          :class="
            myTasks
              ? 'border-blue-300 bg-blue-50 text-blue-700 hover:bg-blue-100/70'
              : 'border-outline-gray-2 bg-surface-white text-ink-gray-7 hover:bg-surface-gray-1'
          "
          :aria-pressed="myTasks"
          @click="myTasks = !myTasks"
        >
          <FeatherIcon
            :name="myTasks ? 'check' : 'users'"
            class="size-3.5 shrink-0"
            :class="myTasks ? 'text-blue-600' : 'text-ink-gray-5'"
          />
          <span>{{ __('My Tasks') }}</span>
        </button>

        <!-- Status -->
        <Dropdown :options="statusDropdownOptions">
          <template #default="{ open }">
            <Button
              variant="subtle"
              :label="statusFilter ? __(statusFilter) : __('All Statuses')"
              :iconRight="open ? 'chevron-up' : 'chevron-down'"
            >
              <template #prefix>
                <FilterIcon class="h-4 w-4" />
              </template>
            </Button>
          </template>
        </Dropdown>

        <!-- Priority -->
        <Dropdown :options="priorityDropdownOptions">
          <template #default="{ open }">
            <Button
              variant="subtle"
              :label="priorityFilter ? __(priorityFilter) : __('All Priorities')"
              :iconRight="open ? 'chevron-up' : 'chevron-down'"
            />
          </template>
        </Dropdown>

        <!-- Due Date -->
        <Dropdown :options="dueDropdownOptions">
          <template #default="{ open }">
            <Button
              variant="subtle"
              :label="dueFilter === 'All' ? __('All Due Dates') : __(dueFilter)"
              :iconRight="open ? 'chevron-up' : 'chevron-down'"
            />
          </template>
        </Dropdown>

        <!-- Reset -->
        <Button
          v-if="hasActiveFilters"
          variant="subtle"
          iconLeft="x"
          :label="__('Reset')"
          @click="resetFilters"
        />
      </div>

      <!-- Refresh & Saved Views -->
      <div class="flex shrink-0 items-center gap-2">
        <SavedViewSelector
          v-if="!focusedTask"
          doctype-name="DoubleT Task"
          :current-filters="{ myTasks, status: statusFilter, priority: priorityFilter, due: dueFilter }"
          :view-mode="taskViewMode"
          @apply-view="applySavedView"
          @clear-view="clearSavedView"
        />
        <Button
          :tooltip="__('Refresh')"
          :aria-label="__('Refresh')"
          :icon="RefreshIcon"
          :loading="loading"
          @click="loadTasks"
        />
      </div>
    </div>

    <!-- Triage Queue Mode -->
    <TaskTriageQueue
      v-if="taskViewMode === 'triage' && !focusedTask"
      ref="triageQueueRef"
      @create-task-for-deal="startCreateForDeal"
      @task-updated="loadTasks"
    />

    <!-- List Content -->
    <div
      v-else
      class="relative flex-1 overflow-auto bg-surface-white"
    >
      <!-- Loading Skeleton -->
      <div
        v-if="loading && !tasks.length"
        class="divide-y divide-outline-gray-1 px-3 sm:px-5"
        :aria-label="__('Loading tasks...')"
      >
        <div
          v-for="idx in 6"
          :key="idx"
          class="flex items-center justify-between gap-4 py-3"
        >
          <div class="min-w-0 flex-1 space-y-2">
            <div class="h-4 w-48 max-w-full animate-pulse rounded bg-surface-gray-2" />
            <div class="h-3 w-72 max-w-full animate-pulse rounded bg-surface-gray-1" />
          </div>
          <div class="hidden h-5 w-20 animate-pulse rounded-full bg-surface-gray-2 sm:block" />
          <div class="hidden h-5 w-16 animate-pulse rounded-full bg-surface-gray-2 md:block" />
          <div class="hidden h-4 w-24 animate-pulse rounded bg-surface-gray-1 lg:block" />
          <div class="h-7 w-14 animate-pulse rounded bg-surface-gray-2" />
        </div>
      </div>

      <!-- Error State -->
      <div
        v-else-if="error"
        class="m-3 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-outline-red-2 bg-surface-red-1/50 px-4 py-3 text-sm text-ink-red-3 sm:m-5"
      >
        <span class="min-w-0 break-words">{{ error }}</span>
        <Button
          variant="subtle"
          :label="__('Retry')"
          @click="loadTasks"
        />
      </div>

      <!-- Empty State -->
      <div
        v-else-if="!tasks.length"
        class="flex h-full min-h-[320px] flex-col items-center justify-center px-4 py-10 text-center"
      >
        <EmptyState
          name="Tasks"
          icon="check-square"
          :title="__('No tasks found')"
          :description="
            focusedTask
              ? __('The requested task could not be found.')
              : hasActiveFilters
                ? __('No tasks match the selected filters.')
                : __('There are no tasks yet. Create one to get started.')
          "
          top="auto"
          width="lg"
          class="!h-auto"
        />
        <div class="mt-4 flex flex-wrap items-center justify-center gap-2">
          <Button
            v-if="!focusedTask && hasActiveFilters"
            variant="subtle"
            iconLeft="x"
            :label="__('Reset filters')"
            @click="resetFilters"
          />
          <Button
            v-if="canCreate && !focusedTask"
            variant="solid"
            iconLeft="plus"
            :label="__('Create Task')"
            @click="startCreate"
          />
        </div>
      </div>

      <!-- Task List -->
      <div v-else>
        <!-- Mobile Select All Strip (< 640px) -->
        <div class="flex items-center justify-between border-b border-outline-gray-1 px-3 py-2 text-xs text-ink-gray-6 sm:hidden">
          <label class="inline-flex cursor-pointer items-center gap-2 select-none">
            <input
              type="checkbox"
              class="size-4 rounded border-outline-gray-3 text-ink-gray-9"
              :checked="allTasksSelected"
              :aria-label="__('Select all tasks')"
              @change="(e) => toggleAllTasks(e.target.checked)"
            />
            <span>{{ __('Select all') }}</span>
          </label>
          <span v-if="selectedNames.length" class="font-medium text-ink-gray-9 tabular-nums">
            {{ __('{0} selected', [selectedNames.length]) }}
          </span>
        </div>

        <!-- Mobile Card List (< 640px) -->
        <div class="divide-y divide-outline-gray-1 sm:hidden">
          <article
            v-for="task in tasks"
            :key="`mobile-${task.name}`"
            class="min-w-0 space-y-2.5 px-3 py-3 transition-colors hover:bg-surface-gray-1/60"
          >
            <div class="flex min-w-0 items-start justify-between gap-2">
              <input
                type="checkbox"
                class="mt-1 size-4 shrink-0 rounded border-outline-gray-3 text-ink-gray-9"
                :checked="selectedTaskSet.has(task.name)"
                :aria-label="__('Select task {0}', [task.title || task.name])"
                @click.stop
                @change="(e) => toggleTask(task.name, e.target.checked)"
              />
              <div class="min-w-0 flex-1">
                <button
                  type="button"
                  class="line-clamp-2 break-words text-left text-sm font-medium text-ink-gray-9 hover:text-ink-gray-7 focus:outline-none focus-visible:underline"
                  @click="startEdit(task)"
                >
                  {{ task.title }}
                </button>
                <p
                  v-if="task.description"
                  class="mt-1 line-clamp-2 break-words text-xs text-ink-gray-5"
                >
                  {{ task.description }}
                </p>
                <p
                  v-if="task.callback_result"
                  class="mt-1 break-words text-xs text-ink-gray-5"
                >
                  {{ __('Last callback outcome') }} · {{ __(task.callback_result) }}
                </p>
                <p
                  v-if="task.callback_notes"
                  class="mt-1 whitespace-pre-wrap break-words text-xs text-ink-gray-5"
                >
                  {{ task.callback_notes }}
                </p>
              </div>
              <Button
                size="sm"
                variant="subtle"
                class="shrink-0"
                :label="__(task.callback_call_log ? (task.status === 'Done' ? 'View call' : 'Record callback') : 'Edit')"
                @click="startEdit(task)"
              />
            </div>

            <div class="flex flex-wrap items-center gap-1.5">
              <span
                class="inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-xs font-medium"
                :class="statusBadgeClass(task.status)"
              >
                <span class="size-1.5 rounded-full bg-current" />
                {{ __(task.status) }}
              </span>
              <span
                class="inline-flex items-center gap-1.5 text-xs font-medium"
                :class="priorityTextClass(task.priority)"
              >
                <span class="size-1.5 rounded-full bg-current" />
                {{ __(task.priority || 'Low') }}
              </span>
              <span
                class="text-xs tabular-nums"
                :class="isOverdue(task) ? 'font-medium text-red-600' : 'text-ink-gray-7'"
              >
                {{ displayDue(task.due_date) }}
              </span>
            </div>

            <div class="flex min-w-0 flex-wrap items-center justify-between gap-2 text-xs text-ink-gray-6">
              <span class="inline-flex min-w-0 max-w-full items-center gap-1.5">
                <span class="flex size-5 shrink-0 items-center justify-center rounded-full bg-surface-gray-2 text-[11px] font-semibold text-ink-gray-7">
                  {{ assigneeInitial(task) }}
                </span>
                <span class="truncate">
                  {{ assigneeName(task) }}
                </span>
              </span>
              <button
                v-if="task.reference_docname && routeFor(task)"
                type="button"
                class="inline-flex max-w-full items-center gap-1 truncate font-medium text-ink-gray-7 hover:text-ink-gray-9 hover:underline"
                :title="relatedRecordTooltip(task)"
                @click.stop="goToRecord(task)"
              >
                <span class="truncate">
                  {{ relatedLabel(task.reference_doctype) }}<template v-if="relatedRecordDisplay(task)">: {{ relatedRecordDisplay(task) }}</template>
                </span>
                <FeatherIcon name="arrow-up-right" class="size-3 shrink-0" />
              </button>
            </div>
          </article>
        </div>

        <!-- Desktop Table (>= 640px) -->
        <div class="hidden overflow-x-auto sm:block">
          <table class="w-full border-collapse text-left text-sm">
            <thead class="sticky top-0 z-10 border-b border-outline-gray-2/60 bg-surface-white text-xs font-medium text-ink-gray-5">
              <tr>
                <th class="w-10 py-2.5 pl-4 pr-2">
                  <input
                    type="checkbox"
                    class="size-4 rounded border-outline-gray-3 text-ink-gray-9"
                    :checked="allTasksSelected"
                    :aria-label="__('Select all tasks')"
                    @change="(e) => toggleAllTasks(e.target.checked)"
                  />
                </th>
                <th class="py-2.5 pl-2 pr-3 font-medium">{{ __('Task') }}</th>
                <th class="px-3 py-2.5 font-medium">{{ __('Status') }}</th>
                <th class="px-3 py-2.5 font-medium">{{ __('Priority') }}</th>
                <th class="px-3 py-2.5 font-medium">{{ __('Due Date') }}</th>
                <th class="px-3 py-2.5 font-medium">{{ __('Assigned To') }}</th>
                <th class="px-3 py-2.5 font-medium">{{ __('Related Record') }}</th>
                <th class="py-2.5 pl-3 pr-5 text-right font-medium" />
              </tr>
            </thead>

            <tbody class="divide-y divide-outline-gray-1">
              <tr
                v-for="task in tasks"
                :key="task.name"
                class="cursor-pointer transition-colors hover:bg-surface-gray-1/60"
                @click="startEdit(task)"
              >
                <td class="w-10 py-2.5 pl-4 pr-2 align-top" @click.stop>
                  <input
                    type="checkbox"
                    class="mt-0.5 size-4 rounded border-outline-gray-3 text-ink-gray-9"
                    :checked="selectedTaskSet.has(task.name)"
                    :aria-label="__('Select task {0}', [task.title || task.name])"
                    @click.stop
                    @change="(e) => toggleTask(task.name, e.target.checked)"
                  />
                </td>
                <td class="min-w-[220px] max-w-[360px] py-2.5 pl-2 pr-3 align-top">
                  <button
                    type="button"
                    class="line-clamp-2 break-words text-left font-medium text-ink-gray-9 hover:text-ink-gray-7 focus:outline-none focus-visible:underline"
                    @click.stop="startEdit(task)"
                  >
                    {{ task.title }}
                  </button>
                  <div
                    v-if="task.description"
                    class="mt-0.5 line-clamp-2 break-words text-xs text-ink-gray-5"
                  >
                    {{ task.description }}
                  </div>
                  <div
                    v-if="task.callback_result"
                    class="mt-0.5 break-words text-xs text-ink-gray-5"
                  >
                    {{ __('Last callback outcome') }} · {{ __(task.callback_result) }}
                  </div>
                  <p
                    v-if="task.callback_notes"
                    class="mt-0.5 line-clamp-2 whitespace-pre-wrap break-words text-xs text-ink-gray-5"
                  >
                    {{ task.callback_notes }}
                  </p>
                </td>

                <td class="whitespace-nowrap px-3 py-2.5 align-middle">
                  <span
                    class="inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium"
                    :class="statusBadgeClass(task.status)"
                  >
                    <span class="size-1.5 rounded-full bg-current" />
                    {{ __(task.status) }}
                  </span>
                </td>

                <td class="whitespace-nowrap px-3 py-2.5 align-middle">
                  <span
                    class="inline-flex items-center gap-1.5 text-xs font-medium"
                    :class="priorityTextClass(task.priority)"
                  >
                    <span class="size-1.5 rounded-full bg-current" />
                    {{ __(task.priority || 'Low') }}
                  </span>
                </td>

                <td class="whitespace-nowrap px-3 py-2.5 align-middle">
                  <span
                    class="text-xs tabular-nums"
                    :class="isOverdue(task) ? 'font-medium text-red-600' : 'text-ink-gray-7'"
                  >
                    {{ displayDue(task.due_date) }}
                  </span>
                </td>

                <td class="whitespace-nowrap px-3 py-2.5 align-middle">
                  <span class="inline-flex items-center gap-2 text-ink-gray-8">
                    <span class="flex size-6 shrink-0 items-center justify-center rounded-full bg-surface-gray-2 text-xs font-semibold text-ink-gray-7">
                      {{ assigneeInitial(task) }}
                    </span>
                    <span class="max-w-[160px] truncate text-sm">
                      {{ assigneeName(task) }}
                    </span>
                  </span>
                </td>

                <td class="whitespace-nowrap px-3 py-2.5 align-middle">
                  <button
                    v-if="task.reference_docname && routeFor(task)"
                    type="button"
                    class="inline-flex max-w-[220px] items-center gap-1 truncate text-sm font-medium text-ink-gray-7 hover:text-ink-gray-9 hover:underline focus:outline-none focus-visible:underline"
                    :title="relatedRecordTooltip(task)"
                    @click.stop="goToRecord(task)"
                  >
                    <span class="truncate">
                      {{ relatedLabel(task.reference_doctype) }}<template v-if="relatedRecordDisplay(task)">: {{ relatedRecordDisplay(task) }}</template>
                    </span>
                    <FeatherIcon name="arrow-up-right" class="size-3.5 shrink-0 text-ink-gray-5" />
                  </button>
                  <span v-else class="text-ink-gray-4">—</span>
                </td>

                <td class="whitespace-nowrap py-2.5 pl-3 pr-5 text-right align-middle">
                  <Button
                    size="sm"
                    variant="subtle"
                    :label="__(task.callback_call_log ? (task.status === 'Done' ? 'View call' : 'Record callback') : 'Edit')"
                    @click.stop="startEdit(task)"
                  />
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- Load More -->
        <div
          v-if="hasMore"
          class="flex justify-center border-t border-outline-gray-1 py-4"
        >
          <Button
            variant="subtle"
            :label="__('Load more')"
            :loading="loadingMore"
            @click="loadMore"
          />
        </div>
      </div>
    </div>

    <!-- Create / Edit Task Dialog (synced with LeadCreateModal size="2xl") -->
    <Dialog
      v-model:open="editorOpen"
      :title="editingName ? __('Edit Task') : __('Create Task')"
      size="2xl"
    >
      <template #default>
        <form
          id="task-editor-form"
          class="flex max-h-[68vh] flex-col gap-4 overflow-y-auto pr-1"
          @submit.prevent="saveTask"
        >
          <!-- Title -->
          <div class="min-w-0">
            <label
              for="task-title-input"
              class="mb-1.5 block text-sm text-ink-gray-5"
            >
              {{ __('Title') }} <span class="text-ink-red-3">*</span>
            </label>
            <input
              id="task-title-input"
              v-model.trim="form.title"
              required
              maxlength="140"
              :placeholder="__('What needs to be done?')"
              class="h-9 w-full min-w-0 rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm text-ink-gray-9 placeholder:text-ink-gray-4 focus:border-outline-gray-4 focus:outline-none"
            />
          </div>

          <!-- Description (expanded for multi-line Copilot / Guardrail drafts) -->
          <div class="min-w-0">
            <label
              for="task-description-input"
              class="mb-1.5 block text-sm text-ink-gray-5"
            >
              {{ __('Description') }}
            </label>
            <textarea
              id="task-description-input"
              v-model="form.description"
              rows="8"
              :placeholder="__('Add more details about this task...')"
              class="min-h-[180px] max-h-[50vh] w-full min-w-0 resize-y rounded-md border border-outline-gray-2 bg-surface-white px-3 py-2 text-sm leading-relaxed text-ink-gray-9 placeholder:text-ink-gray-4 focus:border-outline-gray-4 focus:outline-none"
            />
          </div>

          <!-- 2-Column Compact Metadata Grid -->
          <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <!-- Status -->
            <div class="min-w-0">
              <label
                for="task-status-select"
                class="mb-1.5 block text-sm text-ink-gray-5"
              >
                {{ __('Status') }}
              </label>
              <select
                id="task-status-select"
                v-model="form.status"
                class="h-9 w-full min-w-0 rounded-md border border-outline-gray-2 bg-surface-white px-2.5 text-sm text-ink-gray-9 focus:border-outline-gray-4 focus:outline-none"
              >
                <option
                  v-for="value in statuses"
                  :key="value"
                  :value="value"
                >
                  {{ __(value) }}
                </option>
              </select>
            </div>

            <!-- Priority -->
            <div class="min-w-0">
              <label
                for="task-priority-select"
                class="mb-1.5 block text-sm text-ink-gray-5"
              >
                {{ __('Priority') }}
              </label>
              <select
                id="task-priority-select"
                v-model="form.priority"
                class="h-9 w-full min-w-0 rounded-md border border-outline-gray-2 bg-surface-white px-2.5 text-sm text-ink-gray-9 focus:border-outline-gray-4 focus:outline-none"
              >
                <option
                  v-for="value in priorities"
                  :key="value"
                  :value="value"
                >
                  {{ __(value) }}
                </option>
              </select>
            </div>

            <!-- Due Date -->
            <div class="min-w-0">
              <label
                for="task-due-input"
                class="mb-1.5 block text-sm text-ink-gray-5"
              >
                {{ __('Due Date') }}
              </label>
              <input
                id="task-due-input"
                v-model="form.due_date"
                type="datetime-local"
                class="h-9 w-full min-w-0 rounded-md border border-outline-gray-2 bg-surface-white px-2.5 text-sm text-ink-gray-9 focus:border-outline-gray-4 focus:outline-none"
              />
            </div>

            <!-- Assign To -->
            <div class="min-w-0">
              <label
                for="task-assign-select"
                class="mb-1.5 block text-sm text-ink-gray-5"
              >
                {{ __('Assign To') }}
              </label>
              <select
                id="task-assign-select"
                v-model="form.assigned_to"
                class="h-9 w-full min-w-0 rounded-md border border-outline-gray-2 bg-surface-white px-2.5 text-sm text-ink-gray-9 focus:border-outline-gray-4 focus:outline-none"
              >
                <option value="">{{ __('Unassigned') }}</option>
                <option
                  v-for="u in users"
                  :key="u.name"
                  :value="u.name"
                >
                  {{ u.full_name || u.name }}
                </option>
              </select>
            </div>

            <!-- Related Type -->
            <div class="min-w-0">
              <label
                for="task-related-type-select"
                class="mb-1.5 block text-sm text-ink-gray-5"
              >
                {{ __('Related Type') }}
              </label>
              <select
                id="task-related-type-select"
                v-model="form.reference_doctype"
                class="h-9 w-full min-w-0 rounded-md border border-outline-gray-2 bg-surface-white px-2.5 text-sm text-ink-gray-9 focus:border-outline-gray-4 focus:outline-none"
                @change="form.reference_docname = ''"
              >
                <option value="">{{ __('None') }}</option>
                <option
                  v-for="value in referenceTypes"
                  :key="value"
                  :value="value"
                >
                  {{ relatedLabel(value) }}
                </option>
              </select>
            </div>

            <!-- Related Record -->
            <div class="min-w-0">
              <label
                for="task-related-record-select"
                class="mb-1.5 block text-sm text-ink-gray-5"
              >
                {{ __('Related Record') }}
                <span v-if="form.reference_doctype" class="text-ink-red-3">*</span>
              </label>
              <select
                id="task-related-record-select"
                v-model="form.reference_docname"
                :disabled="!form.reference_doctype"
                :required="Boolean(form.reference_doctype)"
                class="h-9 w-full min-w-0 rounded-md border border-outline-gray-2 bg-surface-white px-2.5 text-sm text-ink-gray-9 focus:border-outline-gray-4 focus:outline-none disabled:cursor-not-allowed disabled:bg-surface-gray-1 disabled:text-ink-gray-4"
              >
                <option value="">
                  {{ form.reference_doctype ? __('Select record') : __('Select type first') }}
                </option>
                <option
                  v-for="record in relatedRecords"
                  :key="record.name"
                  :value="record.name"
                >
                  {{ record.label }}
                </option>
              </select>
            </div>
          </div>

          <!-- Delete Confirmation Banner (replaces window.confirm per DLG-01) -->
          <div
            v-if="confirmingDelete"
            class="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-outline-red-2 bg-surface-red-1/60 px-3.5 py-2.5 text-sm text-ink-red-3"
          >
            <span>{{ __('Are you sure you want to delete this task? This action cannot be undone.') }}</span>
            <div class="flex shrink-0 items-center gap-2">
              <Button
                size="sm"
                variant="subtle"
                :label="__('Keep Task')"
                :disabled="saving"
                @click="confirmingDelete = false"
              />
              <Button
                size="sm"
                variant="solid"
                theme="red"
                :label="__('Confirm Delete')"
                :loading="saving"
                @click="deleteTask"
              />
            </div>
          </div>

          <!-- Error Message -->
          <ErrorMessage
            v-if="saveError"
            :message="saveError"
          />
        </form>
      </template>

      <template #actions>
        <div class="flex w-full flex-wrap items-center justify-between gap-2">
          <div>
            <Button
              v-if="editingName && !confirmingDelete"
              variant="subtle"
              theme="red"
              iconLeft="trash-2"
              :label="__('Delete')"
              :disabled="saving"
              @click="confirmingDelete = true"
            />
          </div>

          <div class="flex items-center gap-2">
            <Button
              :label="__('Cancel')"
              :disabled="saving"
              @click="closeEditor"
            />
            <Button
              variant="solid"
              type="submit"
              form="task-editor-form"
              :loading="saving"
              :label="editingName ? __('Save Changes') : __('Create Task')"
            />
          </div>
        </div>
      </template>
    </Dialog>

    <BulkActionBar
      doctype="DoubleT Task"
      :selected-names="selectedNames"
      :can-delete="bulkOptions.can_delete"
      :can-assign-owner="bulkOptions.can_assign_owner"
      :owners="bulkOptions.owners"
      :statuses="bulkOptions.statuses"
      :loading-options="loadingOptions"
      :running="runningBulk"
      :max-records="bulkOptions.max_records"
      :result="bulkResult"
      :error-message="bulkError"
      @clear="clearTaskSelections"
      @execute="runBulkAction"
      @dismiss-result="clearResult"
    />
  </div>
</template>

<script setup>
import { Button, Dialog, Dropdown, ErrorMessage, FeatherIcon, call } from 'frappe-ui'
import { storeToRefs } from 'pinia'
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import LayoutHeader from '@/components/LayoutHeader.vue'
import ViewBreadcrumbs from '@/components/ViewBreadcrumbs.vue'
import EmptyState from '@/components/ListViews/EmptyState.vue'
import FilterIcon from '@/components/Icons/FilterIcon.vue'
import RefreshIcon from '@/components/Icons/RefreshIcon.vue'
import BulkActionBar from '@/components/BulkActionBar.vue'
import TaskTriageQueue from '@/components/TaskTriageQueue.vue'
import SavedViewSelector from '@/components/SavedViewSelector.vue'
import ListExportMenu from '@/components/ListExportMenu.vue'
import { sessionStore } from '@/stores/session'
import { useBulkActions } from '@/composables/useBulkActions'
import { toggleAllSelectionItems, toggleSelectionItem } from '@/utils/bulkActions'
import { getCreatePermission } from '@/utils/permissions'
import {
  TASK_DUE_FILTERS,
  TASK_PRIORITIES,
  TASK_STATUSES,
  buildTaskFilterQuery,
  buildTaskFilters,
  defaultTaskFilterState,
  isDefaultTaskFilter,
  parseTaskFilterQuery,
} from '@/utils/taskFilters'

const TASK_DOCTYPE = 'DoubleT Task'
const statuses = TASK_STATUSES
const priorities = TASK_PRIORITIES
const dueFilters = TASK_DUE_FILTERS
const referenceTypes = ['DoubleT Lead', 'DoubleT Deal', 'DoubleT Contact', 'DoubleT Company']
const referenceRouteNames = {
  'DoubleT Lead': ['LeadDetail', 'leadId'],
  'DoubleT Deal': ['DealDetail', 'dealId'],
  'DoubleT Contact': ['ContactDetail', 'contactId'],
  'DoubleT Company': ['CompanyDetail', 'companyId'],
}
const referenceTitleFields = {
  'DoubleT Lead': ['first_name', 'last_name', 'company_name'],
  'DoubleT Deal': ['deal_title'],
  'DoubleT Contact': ['first_name', 'last_name'],
  'DoubleT Company': ['company_name'],
}

const route = useRoute()
const router = useRouter()
const { user } = storeToRefs(sessionStore())
const canCreate = ref(false)
const taskViewMode = ref(route.query.mode === 'triage' ? 'triage' : 'list')
const triageQueueRef = ref(null)

function setTaskViewMode(mode) {
  taskViewMode.value = mode
  clearTaskSelections()
}

function applySavedView(view) {
  const f = view?.filters || {}
  myTasks.value = f.myTasks !== undefined ? Boolean(f.myTasks) : true
  statusFilter.value = f.status || ''
  priorityFilter.value = f.priority || ''
  dueFilter.value = f.due || 'All'
  if (view?.view_mode === 'triage' || view?.view_mode === 'list') {
    setTaskViewMode(view.view_mode)
  } else {
    clearTaskSelections()
  }
}

function clearSavedView() {
  resetFilters()
  clearTaskSelections()
}
const focusedTask = computed(() => (typeof route.query.task === 'string' ? route.query.task : ''))
const initialFilters = parseTaskFilterQuery(route.query)
const myTasks = ref(initialFilters.myTasks)
const statusFilter = ref(initialFilters.status)
const priorityFilter = ref(initialFilters.priority)
const dueFilter = ref(initialFilters.due)
const hasActiveFilters = computed(
  () =>
    !isDefaultTaskFilter({
      myTasks: myTasks.value,
      status: statusFilter.value,
      priority: priorityFilter.value,
      due: dueFilter.value,
    }),
)

const statusDropdownOptions = computed(() => [
  { label: __('All Statuses'), onClick: () => { statusFilter.value = '' } },
  ...statuses.map((status) => ({
    label: __(status),
    onClick: () => { statusFilter.value = status },
  })),
])

const priorityDropdownOptions = computed(() => [
  { label: __('All Priorities'), onClick: () => { priorityFilter.value = '' } },
  ...priorities.map((priority) => ({
    label: __(priority),
    onClick: () => { priorityFilter.value = priority },
  })),
])

const dueDropdownOptions = computed(() =>
  dueFilters.map((option) => ({
    label: option === 'All' ? __('All Due Dates') : __(option),
    onClick: () => { dueFilter.value = option },
  })),
)

const tasks = ref([])
const {
  selectedNames,
  bulkOptions,
  loadingOptions,
  runningBulk,
  bulkResult,
  bulkError,
  setSelections,
  clearResult,
  runBulkAction,
} = useBulkActions(TASK_DOCTYPE, {
  onAfterSuccess: async () => {
    clearTaskSelections()
    await loadTasks()
  },
})

const selectedTaskSet = computed(() => new Set(selectedNames.value))
const allTasksSelected = computed(
  () =>
    tasks.value.length > 0 &&
    tasks.value.every((t) => selectedTaskSet.value.has(t.name)),
)

function toggleTask(name, checked) {
  setSelections(toggleSelectionItem(selectedNames.value, name, checked))
}

function toggleAllTasks(checked) {
  setSelections(
    toggleAllSelectionItems(
      selectedNames.value,
      tasks.value.map((t) => t.name),
      checked,
    ),
  )
}

function clearTaskSelections() {
  setSelections([])
}
const users = ref([])
const relatedRecords = ref([])
const relatedLabels = ref({})
const usersMap = computed(() =>
  Object.fromEntries(users.value.map((u) => [u.name, u.full_name || u.name])),
)

function assigneeName(task) {
  if (!task?.assigned_to) return __('Unassigned')
  return usersMap.value[task.assigned_to] || task.assigned_to
}

function assigneeInitial(task) {
  return (assigneeName(task) || '?').charAt(0).toUpperCase()
}

function relatedRecordDisplay(task) {
  if (!task?.reference_docname) return ''
  const key = `${task.reference_doctype}:${task.reference_docname}`
  return relatedLabels.value[key] || ''
}

function relatedRecordTooltip(task) {
  if (!task?.reference_docname) return ''
  const label = relatedRecordDisplay(task)
  return label
    ? `${relatedLabel(task.reference_doctype)}: ${label}`
    : relatedLabel(task.reference_doctype)
}

function statusBadgeClass(status) {
  switch (status) {
    case 'Todo':
      return 'bg-blue-50 text-blue-700'
    case 'In Progress':
      return 'bg-orange-50 text-orange-700'
    case 'Done':
      return 'bg-green-50 text-green-700'
    case 'Canceled':
      return 'bg-red-50 text-red-700'
    default:
      return 'bg-surface-gray-2 text-ink-gray-6'
  }
}

function priorityTextClass(priority) {
  switch (priority) {
    case 'Urgent':
      return 'text-red-600'
    case 'High':
      return 'text-orange-600'
    case 'Medium':
      return 'text-blue-600'
    default:
      return 'text-ink-gray-6'
  }
}

const loading = ref(false)
const loadingMore = ref(false)
const error = ref('')
const editorOpen = ref(false)
const editingName = ref('')
const saving = ref(false)
const saveError = ref('')
const confirmingDelete = ref(false)
const pageSize = 100
const page = ref(0)
const hasMore = ref(false)
const emptyForm = () => ({
  title: '',
  description: '',
  status: 'Backlog',
  priority: 'Low',
  due_date: '',
  assigned_to: user.value || '',
  reference_doctype: '',
  reference_docname: '',
})
const form = ref(emptyForm())

function dateValue(value) {
  return value ? new Date(value.replace(' ', 'T')) : null
}

function isOverdue(task) {
  const value = dateValue(task.due_date)
  return Boolean(value && value < new Date() && !['Done', 'Canceled'].includes(task.status))
}

function displayDue(value) {
  const date = dateValue(value)
  return date && !Number.isNaN(date.getTime()) ? date.toLocaleString() : '—'
}

function relatedLabel(value) {
  return value?.replace('DoubleT ', '') || ''
}

function routeFor(task) {
  const target = referenceRouteNames[task.reference_doctype]
  return task.reference_docname && target
    ? { name: target[0], params: { [target[1]]: task.reference_docname } }
    : null
}

function goToRecord(task) {
  const target = routeFor(task)
  if (target) router.push(target)
}

const filters = computed(() =>
  buildTaskFilters({
    focusedTask: focusedTask.value,
    myTasks: myTasks.value,
    user: user.value,
    status: statusFilter.value,
    priority: priorityFilter.value,
    due: dueFilter.value,
  }),
)

const taskFields = [
  'name',
  'title',
  'description',
  'status',
  'priority',
  'due_date',
  'assigned_to',
  'reference_doctype',
  'reference_docname',
  'modified',
  'callback_call_log',
  'callback_result',
  'callback_notes',
]

async function fetchPage(index) {
  return call('frappe.client.get_list', {
    doctype: TASK_DOCTYPE,
    fields: taskFields,
    filters: filters.value,
    order_by: 'modified desc',
    limit_start: index * pageSize,
    limit_page_length: pageSize,
  })
}

let fetchId = 0
async function loadTasks() {
  const currentId = ++fetchId
  loading.value = true
  loadingMore.value = false
  error.value = ''
  page.value = 0
  hasMore.value = false
  try {
    const result = await fetchPage(0)
    if (currentId !== fetchId) return
    tasks.value = result || []
    const visibleSet = new Set(tasks.value.map((t) => t.name))
    setSelections(selectedNames.value.filter((name) => visibleSet.has(name)))
    page.value = 1
    hasMore.value = tasks.value.length === pageSize
    await loadRelatedLabels(tasks.value)
  } catch (e) {
    if (currentId === fetchId) error.value = e.message || __('Unable to load tasks')
  } finally {
    if (currentId === fetchId) loading.value = false
  }
}

async function loadMore() {
  if (loadingMore.value || loading.value || !hasMore.value) return

  const currentId = ++fetchId
  const currentPage = page.value
  loadingMore.value = true
  error.value = ''
  try {
    const result = await fetchPage(currentPage)
    if (currentId !== fetchId) return

    const nextTasks = result || []
    const loadedNames = new Set(tasks.value.map((task) => task.name))
    tasks.value = [
      ...tasks.value,
      ...nextTasks.filter((task) => !loadedNames.has(task.name)),
    ]
    page.value = currentPage + 1
    hasMore.value = nextTasks.length === pageSize
    await loadRelatedLabels(tasks.value)
  } catch (e) {
    if (currentId === fetchId) error.value = e.message || __('Unable to load more tasks')
  } finally {
    if (currentId === fetchId) loadingMore.value = false
  }
}

watch([myTasks, statusFilter, priorityFilter, dueFilter], () => {
  router.replace({
    query: buildTaskFilterQuery(route.query, {
      myTasks: myTasks.value,
      status: statusFilter.value,
      priority: priorityFilter.value,
      due: dueFilter.value,
    }),
  })
  loadTasks()
})

function resetFilters() {
  const defaults = defaultTaskFilterState()
  myTasks.value = defaults.myTasks
  statusFilter.value = defaults.status
  priorityFilter.value = defaults.priority
  dueFilter.value = defaults.due
}

async function loadUsers() {
  try {
    users.value =
      (await call('frappe.client.get_list', {
        doctype: 'User',
        fields: ['name', 'full_name'],
        filters: [
          ['enabled', '=', 1],
          ['name', '!=', 'Guest'],
        ],
        limit_page_length: 500,
      })) || []
  } catch {
    users.value = user.value ? [{ name: user.value, full_name: user.value }] : []
  }
}

function formatReferenceLabel(doctype, row) {
  if (!row) return ''
  if (doctype === 'DoubleT Deal') return row.deal_title || row.name
  if (doctype === 'DoubleT Company') return row.company_name || row.name
  return [row.first_name, row.last_name].filter(Boolean).join(' ') || row.company_name || row.name
}

let referenceFetchId = 0
watch(
  () => form.value.reference_doctype,
  async (doctype) => {
    const currentId = ++referenceFetchId
    relatedRecords.value = []
    if (!doctype) return
    try {
      const titleFields = referenceTitleFields[doctype] || []
      const data = await call('frappe.client.get_list', {
        doctype,
        fields: ['name', ...titleFields],
        limit_page_length: 500,
        order_by: 'modified desc',
      })
      if (currentId !== referenceFetchId) return
      relatedRecords.value = (data || []).map((item) => ({
        name: item.name,
        label: formatReferenceLabel(doctype, item) || item.name,
      }))
      if (
        form.value.reference_docname &&
        !relatedRecords.value.some((r) => r.name === form.value.reference_docname)
      ) {
        const key = `${doctype}:${form.value.reference_docname}`
        relatedRecords.value.unshift({
          name: form.value.reference_docname,
          label: relatedLabels.value[key] || relatedLabel(doctype),
        })
      }
    } catch (e) {
      saveError.value = e.message || __('Unable to load related records')
    }
  },
)

function startCreate() {
  editingName.value = ''
  form.value = emptyForm()
  saveError.value = ''
  confirmingDelete.value = false
  editorOpen.value = true
  loadUsers()
}

function startCreateForDeal(deal) {
  startCreate()
  if (deal?.name) {
    form.value.reference_doctype = 'DoubleT Deal'
    form.value.reference_docname = deal.name
  }
}

function startEdit(task) {
  if (task.callback_call_log) {
    router.push({
      name: 'CallDetail',
      params: { callId: task.callback_call_log },
      query: { from: 'task' },
    })
    return
  }
  editingName.value = task.name
  form.value = {
    ...emptyForm(),
    ...task,
    due_date: task.due_date ? task.due_date.replace(' ', 'T').slice(0, 16) : '',
  }
  saveError.value = ''
  confirmingDelete.value = false
  editorOpen.value = true
  loadUsers()
}

function closeEditor() {
  if (saving.value) return
  confirmingDelete.value = false
  editorOpen.value = false
}

async function saveTask() {
  saving.value = true
  saveError.value = ''
  try {
    const data = { ...form.value }
    delete data.name
    delete data.modified
    delete data.callback_call_log
    delete data.callback_result
    delete data.callback_notes
    data.due_date = data.due_date ? `${data.due_date.replace('T', ' ')}:00` : null
    if (!data.reference_doctype) data.reference_docname = ''
    if (editingName.value) {
      await call('frappe.client.set_value', {
        doctype: TASK_DOCTYPE,
        name: editingName.value,
        fieldname: data,
      })
    } else {
      await call('frappe.client.insert', {
        doc: { doctype: TASK_DOCTYPE, ...data },
      })
    }
    editorOpen.value = false
    await loadTasks()
  } catch (e) {
    saveError.value = e.message || __('Unable to save task')
  } finally {
    saving.value = false
  }
}

async function deleteTask() {
  if (!editingName.value) return
  saving.value = true
  saveError.value = ''
  try {
    await call('frappe.client.delete', {
      doctype: TASK_DOCTYPE,
      name: editingName.value,
    })
    confirmingDelete.value = false
    editorOpen.value = false
    await loadTasks()
  } catch (e) {
    saveError.value = e.message || __('Unable to delete task')
  } finally {
    saving.value = false
  }
}

function clearFocusedTask() {
  const { task, ...query } = route.query
  return router.push({ name: 'Tasks', query })
}

watch(focusedTask, () => loadTasks())

let relatedLabelsFetchId = 0
async function loadRelatedLabels(taskRows) {
  const currentId = ++relatedLabelsFetchId
  const grouped = {}
  for (const task of taskRows || []) {
    if (!task?.reference_doctype || !task?.reference_docname) continue
    if (!referenceTitleFields[task.reference_doctype]) continue
    const key = `${task.reference_doctype}:${task.reference_docname}`
    if (relatedLabels.value[key]) continue
    if (!grouped[task.reference_doctype]) grouped[task.reference_doctype] = new Set()
    grouped[task.reference_doctype].add(task.reference_docname)
  }
  const entries = Object.entries(grouped)
  if (!entries.length) return
  const updates = {}
  await Promise.all(
    entries.map(async ([doctype, nameSet]) => {
      const names = [...nameSet]
      try {
        const rows = await call('frappe.client.get_list', {
          doctype,
          fields: ['name', ...referenceTitleFields[doctype]],
          filters: [['name', 'in', names]],
          limit_page_length: Math.max(names.length, 20),
        })
        for (const row of rows || []) {
          updates[`${doctype}:${row.name}`] = formatReferenceLabel(doctype, row) || row.name
        }
      } catch {
        // Restricted records fall back to generic type label without exposing raw IDs.
      }
    }),
  )
  if (currentId === relatedLabelsFetchId && Object.keys(updates).length) {
    relatedLabels.value = { ...relatedLabels.value, ...updates }
  }
}

onMounted(async () => {
  loadUsers()
  loadTasks()
  canCreate.value = (await getCreatePermission(call, TASK_DOCTYPE)).allowed
})
</script>
