<template>
  <RecordLoadError
    v-if="loadError"
    :error="loadError"
    entity="Webhooks"
    list-route="Integrations"
    @retry="loadAll"
  />
  <div v-else class="mx-auto flex w-full min-w-0 max-w-6xl flex-col gap-5 p-4 sm:p-6">
    <header class="flex flex-col gap-3">
      <RouterLink
        :to="{ name: 'Integrations' }"
        class="inline-flex h-8 w-fit items-center gap-1.5 rounded-lg border border-outline-gray-2 bg-surface-white px-2.5 text-sm font-medium text-[#1D4ED8] shadow-sm transition hover:border-[var(--dt-royal)] hover:bg-blue-50/50"
      >
        <FeatherIcon name="arrow-left" class="size-4" aria-hidden="true" />
        <span>{{ __('Back to Integrations') }}</span>
      </RouterLink>

      <div class="flex flex-wrap items-start justify-between gap-3">
        <div class="flex min-w-0 items-start gap-3">
          <div
            class="flex size-10 shrink-0 items-center justify-center rounded-lg border border-blue-200 bg-blue-50 text-blue-600"
            aria-hidden="true"
          >
            <FeatherIcon name="zap" class="size-5" />
          </div>
          <div class="min-w-0">
            <div class="flex flex-wrap items-center gap-2.5">
              <h1 class="text-xl font-semibold text-ink-gray-9">{{ __('Webhooks') }}</h1>
              <Badge
                :label="statusBadge.args ? __(statusBadge.label, statusBadge.args) : __(statusBadge.label)"
                :theme="statusBadge.theme"
              />
            </div>
            <p class="mt-1 text-sm text-ink-gray-6">
              {{ __('Configure outgoing Frappe Webhooks for CRM DocType events and inspect delivery logs.') }}
            </p>
          </div>
        </div>

        <div class="flex shrink-0 flex-wrap items-center gap-2">
          <Button
            variant="subtle"
            icon="refresh-cw"
            class="h-9"
            :loading="loading || logsLoading"
            :disabled="busy"
            :aria-label="__('Refresh')"
            @click="refreshCurrentTab"
          />
          <Button
            variant="solid"
            icon-left="plus"
            class="h-9"
            :disabled="busy"
            :label="__('Create Webhook')"
            @click="openCreate"
          />
        </div>
      </div>
    </header>

    <div
      role="tablist"
      :aria-label="__('Webhooks sections')"
      class="flex flex-wrap gap-1 border-b border-outline-gray-2"
    >
      <button
        type="button"
        role="tab"
        :aria-selected="activeTab === 'webhooks'"
        class="inline-flex min-h-[40px] touch-manipulation select-none items-center gap-2 border-b-2 px-3 py-2 text-sm font-medium transition-colors duration-150"
        :class="
          activeTab === 'webhooks'
            ? 'border-ink-gray-9 text-ink-gray-9'
            : 'border-transparent text-ink-gray-6 hover:text-ink-gray-9'
        "
        @click="switchTab('webhooks')"
      >
        <FeatherIcon name="zap" class="size-4" aria-hidden="true" />
        <span>{{ __('Webhooks') }}</span>
        <span class="rounded-full bg-surface-gray-2 px-2 py-0.5 text-xs font-medium text-ink-gray-7 tabular-nums">
          {{ webhooks.length }}
        </span>
      </button>
      <button
        type="button"
        role="tab"
        :aria-selected="activeTab === 'logs'"
        class="inline-flex min-h-[40px] touch-manipulation select-none items-center gap-2 border-b-2 px-3 py-2 text-sm font-medium transition-colors duration-150"
        :class="
          activeTab === 'logs'
            ? 'border-ink-gray-9 text-ink-gray-9'
            : 'border-transparent text-ink-gray-6 hover:text-ink-gray-9'
        "
        @click="switchTab('logs')"
      >
        <FeatherIcon name="activity" class="size-4" aria-hidden="true" />
        <span>{{ __('Request Logs') }}</span>
        <span class="rounded-full bg-surface-gray-2 px-2 py-0.5 text-xs font-medium text-ink-gray-7 tabular-nums">
          {{ logs.length }}
        </span>
      </button>
    </div>

    <ErrorMessage v-if="actionError" :message="actionError" />

    <!-- Tab 1: Webhooks -->
    <section v-if="activeTab === 'webhooks'" class="min-w-0">
      <div
        v-if="loading"
        role="status"
        class="rounded-xl border border-outline-gray-2 bg-surface-white p-6 text-sm text-ink-gray-6"
      >
        {{ __('Loading webhooks…') }}
      </div>

      <div
        v-else-if="!webhooks.length"
        class="rounded-xl border border-dashed border-outline-gray-3 bg-surface-white px-5 py-12 text-center"
      >
        <h2 class="font-semibold text-ink-gray-9">{{ __('No webhooks configured') }}</h2>
        <p class="mt-1 text-sm text-ink-gray-6">
          {{ __('Create your first Frappe Webhook to notify external endpoints when CRM records change.') }}
        </p>
        <Button
          class="mt-4 h-9"
          variant="solid"
          icon-left="plus"
          :label="__('Create Webhook')"
          @click="openCreate"
        />
      </div>

      <div v-else class="overflow-hidden rounded-xl border border-outline-gray-2 bg-surface-white shadow-sm">
        <div class="overflow-x-auto">
          <table class="w-full table-fixed divide-y divide-outline-gray-1 text-sm">
            <thead class="bg-surface-gray-1 text-left text-xs font-medium text-ink-gray-6">
              <tr>
                <th class="w-[18%] px-3 py-2.5">{{ __('Name') }}</th>
                <th class="w-[13%] px-3 py-2.5">{{ __('DocType') }}</th>
                <th class="w-[11%] px-3 py-2.5">{{ __('Event') }}</th>
                <th class="w-[21%] px-3 py-2.5">{{ __('Endpoint') }}</th>
                <th class="w-[7%] px-2 py-2.5">{{ __('Enabled') }}</th>
                <th class="w-[12%] px-3 py-2.5">{{ __('Updated') }}</th>
                <th class="w-[18%] px-3 py-2.5 text-right">{{ __('Actions') }}</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-outline-gray-1">
              <tr
                v-for="row in webhooks"
                :key="row.name"
                class="cursor-pointer transition-colors hover:bg-surface-gray-1/70"
                @click="openWebhookDetail(row)"
              >
                <td class="truncate px-3 py-2.5 font-medium text-ink-gray-9" :title="row.name">
                  {{ row.name }}
                </td>
                <td class="truncate px-3 py-2.5 text-ink-gray-8" :title="__(row.webhook_doctype)">
                  {{ __(row.webhook_doctype) }}
                </td>
                <td class="whitespace-nowrap px-3 py-2.5">
                  <span class="inline-block max-w-full truncate rounded bg-surface-gray-2 px-1.5 py-0.5 font-mono text-[11px] text-ink-gray-8" :title="row.webhook_docevent">
                    {{ row.webhook_docevent }}
                  </span>
                </td>
                <td class="px-3 py-2.5">
                  <div class="flex min-w-0 items-center gap-1.5">
                    <span class="shrink-0 rounded bg-blue-50 px-1.5 py-0.5 font-mono text-[10px] font-medium text-blue-700">
                      {{ row.request_method }}
                    </span>
                    <span class="min-w-0 truncate font-mono text-xs text-ink-gray-7" :title="row.request_url">
                      {{ row.request_url }}
                    </span>
                  </div>
                </td>
                <td class="whitespace-nowrap px-2 py-2.5" @click.stop>
                  <button
                    type="button"
                    role="switch"
                    :aria-checked="Boolean(row.enabled)"
                    :aria-label="row.enabled ? __('Disable webhook') : __('Enable webhook')"
                    :disabled="busy"
                    class="relative inline-flex h-5 w-9 shrink-0 cursor-pointer touch-manipulation items-center rounded-full border-2 border-transparent transition-colors duration-150 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink-gray-9 disabled:cursor-not-allowed disabled:opacity-50"
                    :class="row.enabled ? 'bg-ink-gray-9' : 'bg-surface-gray-4'"
                    @click="toggleRow(row)"
                  >
                    <span
                      aria-hidden="true"
                      class="pointer-events-none inline-block size-4 rounded-full bg-white shadow-sm transition-transform duration-150"
                      :class="row.enabled ? 'translate-x-4' : 'translate-x-0'"
                    />
                  </button>
                </td>
                <td class="whitespace-nowrap px-3 py-2.5 text-xs tabular-nums text-ink-gray-6">
                  {{ formatWebhookTimestamp(row.modified) }}
                </td>
                <td class="whitespace-nowrap px-3 py-2.5 text-right" @click.stop>
                  <div class="inline-flex items-center justify-end gap-1">
                    <Button
                      size="sm"
                      variant="subtle"
                      icon="eye"
                      :title="__('View')"
                      :aria-label="__('View')"
                      :disabled="busy"
                      @click="openWebhookDetail(row)"
                    />
                    <Button
                      size="sm"
                      variant="subtle"
                      icon="edit-2"
                      :title="__('Edit')"
                      :aria-label="__('Edit')"
                      :disabled="busy"
                      @click="openEdit(row)"
                    />
                    <Button
                      size="sm"
                      variant="subtle"
                      theme="red"
                      icon="trash-2"
                      :title="__('Delete')"
                      :aria-label="__('Delete')"
                      :disabled="busy"
                      @click="confirmDeleteWebhook(row)"
                    />
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- Tab 2: Request Logs -->
    <section v-else class="min-w-0 space-y-4">
      <div class="space-y-3 rounded-xl border border-outline-gray-2 bg-surface-white p-3.5 shadow-sm">
        <div class="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <label class="block space-y-1 text-sm">
            <span class="block text-xs font-medium text-ink-gray-6">{{ __('Search') }}</span>
            <TextInput
              v-model="logSearch"
              type="search"
              class="h-9"
              :placeholder="__('URL, webhook, document, response…')"
              :disabled="logsLoading"
              @input="scheduleLogSearch"
              @keyup.enter="loadLogs"
            />
          </label>

          <label class="block space-y-1 text-sm">
            <span class="block text-xs font-medium text-ink-gray-6">{{ __('Status') }}</span>
            <select
              v-model="selectedStatusFilter"
              class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm text-ink-gray-9"
              :disabled="logsLoading"
              @change="loadLogs"
            >
              <option v-for="opt in WEBHOOK_LOG_STATUS_OPTIONS" :key="opt.value" :value="opt.value">
                {{ __(opt.label) }}
              </option>
            </select>
          </label>

          <label class="block space-y-1 text-sm">
            <span class="block text-xs font-medium text-ink-gray-6">{{ __('Time range') }}</span>
            <select
              v-model="selectedDateRange"
              class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm text-ink-gray-9"
              :disabled="logsLoading"
              @change="loadLogs"
            >
              <option v-for="opt in WEBHOOK_LOG_DATE_RANGE_OPTIONS" :key="opt.value" :value="opt.value">
                {{ __(opt.label) }}
              </option>
            </select>
          </label>

          <label class="block space-y-1 text-sm">
            <span class="block text-xs font-medium text-ink-gray-6">{{ __('Webhook') }}</span>
            <select
              v-model="selectedWebhookFilter"
              class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm text-ink-gray-9"
              :disabled="logsLoading"
              @change="loadLogs"
            >
              <option value="">{{ __('All Webhooks') }}</option>
              <option v-for="wh in webhooks" :key="wh.name" :value="wh.name">
                {{ formatWebhookFilterLabel(wh) }}
              </option>
            </select>
          </label>
        </div>

        <div class="flex flex-wrap items-center justify-between gap-2 border-t border-outline-gray-1 pt-2.5">
          <span class="text-xs text-ink-gray-5 tabular-nums">{{ __('Showing {0} logs', [logs.length]) }}</span>
          <div class="flex items-center gap-2">
            <Button
              v-if="hasActiveLogFilters"
              variant="ghost"
              icon-left="x"
              class="h-8"
              :disabled="logsLoading"
              :label="__('Clear filters')"
              @click="clearLogFilters"
            />
            <Button
              variant="subtle"
              icon-left="refresh-cw"
              class="h-8"
              :loading="logsLoading"
              :label="__('Refresh Logs')"
              @click="loadLogs"
            />
          </div>
        </div>
      </div>

      <div
        v-if="logsLoading"
        role="status"
        class="rounded-xl border border-outline-gray-2 bg-surface-white p-6 text-sm text-ink-gray-6"
      >
        {{ __('Loading request logs…') }}
      </div>

      <div
        v-else-if="!logs.length"
        class="rounded-xl border border-dashed border-outline-gray-3 bg-surface-white px-5 py-12 text-center"
      >
        <h2 class="font-semibold text-ink-gray-9">{{ __('No webhook request logs found') }}</h2>
        <p class="mt-1 text-sm text-ink-gray-6">
          {{
            hasActiveLogFilters
              ? __('No logs match your current filters.')
              : __('Delivery attempts recorded by Frappe Webhook Request Log will appear here.')
          }}
        </p>
        <Button
          v-if="hasActiveLogFilters"
          class="mt-4 h-9"
          variant="subtle"
          :label="__('Clear filters')"
          @click="clearLogFilters"
        />
      </div>

      <div v-else class="overflow-hidden rounded-xl border border-outline-gray-2 bg-surface-white shadow-sm">
        <div class="overflow-x-auto">
          <table class="min-w-full divide-y divide-outline-gray-1 text-sm">
            <thead class="bg-surface-gray-1 text-left text-xs font-medium text-ink-gray-6">
              <tr>
                <th class="px-4 py-3">{{ __('Time') }}</th>
                <th class="px-4 py-3">{{ __('Webhook') }}</th>
                <th class="px-4 py-3">{{ __('URL') }}</th>
                <th class="px-4 py-3">{{ __('Status') }}</th>
                <th class="px-4 py-3">{{ __('Response / Error') }}</th>
                <th class="px-4 py-3 text-right">{{ __('Actions') }}</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-outline-gray-1">
              <tr
                v-for="log in logs"
                :key="log.name"
                class="cursor-pointer transition-colors hover:bg-surface-gray-1/70"
                @click="openLogDetail(log)"
              >
                <td class="whitespace-nowrap px-4 py-3 text-xs tabular-nums text-ink-gray-6">
                  {{ formatWebhookTimestamp(log.creation) }}
                </td>
                <td class="whitespace-nowrap px-4 py-3">
                  <div class="font-medium text-ink-gray-9">{{ log.webhook || '—' }}</div>
                </td>
                <td class="max-w-[220px] truncate px-4 py-3 font-mono text-xs text-ink-gray-7" :title="log.url">
                  {{ log.url || '—' }}
                </td>
                <td class="whitespace-nowrap px-4 py-3">
                  <Badge
                    :label="log.error ? __('Error') : __('OK')"
                    :theme="log.error ? 'red' : 'green'"
                  />
                </td>
                <td class="max-w-[280px] px-4 py-3 font-mono text-xs text-ink-gray-7">
                  <span
                    class="block truncate"
                    :title="log.error || log.response || ''"
                  >
                    {{ log.error || log.response || '—' }}
                  </span>
                </td>
                <td class="whitespace-nowrap px-4 py-3 text-right" @click.stop>
                  <Button
                    size="sm"
                    variant="subtle"
                    icon-left="eye"
                    :label="__('View')"
                    @click="openLogDetail(log)"
                  />
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- Request Log Detail Dialog -->
    <Dialog v-model="logDetailOpen" :options="{ size: '2xl' }">
      <template #body-title>
        <div class="flex flex-wrap items-center gap-2">
          <h2 class="text-base font-semibold text-ink-gray-9">{{ __('Request Log Details') }}</h2>
          <Badge
            v-if="logDetail"
            :label="logDetail.error ? __('Error') : __('OK')"
            :theme="logDetail.error ? 'red' : 'green'"
          />
        </div>
      </template>

      <template #body-content>
        <div v-if="logDetailLoading" role="status" class="bg-white py-8 text-center text-sm text-ink-gray-6">
          {{ __('Loading request log details…') }}
        </div>
        <div
          v-else-if="logDetailError"
          role="alert"
          class="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700"
        >
          {{ logDetailError }}
        </div>
        <div v-else-if="logDetail" class="space-y-4 bg-white">
          <dl class="grid grid-cols-1 gap-3 rounded-lg border border-outline-gray-2 bg-surface-gray-1/50 p-3.5 text-sm sm:grid-cols-2">
            <div>
              <dt class="text-xs font-medium text-ink-gray-5">{{ __('Time') }}</dt>
              <dd class="mt-0.5 tabular-nums text-ink-gray-9">{{ formatWebhookTimestamp(logDetail.creation) }}</dd>
            </div>
            <div>
              <dt class="text-xs font-medium text-ink-gray-5">{{ __('Webhook') }}</dt>
              <dd class="mt-0.5 font-medium text-ink-gray-9">{{ logDetail.webhook || '—' }}</dd>
            </div>
            <div v-if="logDetail.reference_document || logDetail.reference_doctype">
              <dt class="text-xs font-medium text-ink-gray-5">{{ __('Reference Document') }}</dt>
              <dd class="mt-0.5 font-mono text-xs text-ink-gray-9">
                {{ [logDetail.reference_doctype, logDetail.reference_document].filter(Boolean).join(' · ') }}
              </dd>
            </div>
            <div v-if="logDetail.user">
              <dt class="text-xs font-medium text-ink-gray-5">{{ __('User') }}</dt>
              <dd class="mt-0.5 text-ink-gray-9">{{ logDetail.user }}</dd>
            </div>
            <div class="sm:col-span-2">
              <dt class="text-xs font-medium text-ink-gray-5">{{ __('URL') }}</dt>
              <dd class="mt-0.5 break-all font-mono text-xs text-ink-gray-9">{{ logDetail.url || '—' }}</dd>
            </div>
          </dl>

          <div class="space-y-1.5">
            <div class="flex items-center justify-between gap-2">
              <h3 class="text-xs font-semibold uppercase tracking-wide text-ink-gray-6">
                {{ __('Request Headers') }}
              </h3>
              <Button
                v-if="formattedLogHeaders"
                size="sm"
                variant="subtle"
                icon-left="copy"
                :label="__('Copy')"
                @click="copyLogText(formattedLogHeaders, __('Headers copied.'))"
              />
            </div>
            <pre class="max-h-40 overflow-auto rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-3 font-mono text-xs text-ink-gray-9">{{ formattedLogHeaders || '—' }}</pre>
          </div>

          <div class="space-y-1.5">
            <div class="flex items-center justify-between gap-2">
              <h3 class="text-xs font-semibold uppercase tracking-wide text-ink-gray-6">
                {{ __('Request Payload') }}
              </h3>
              <Button
                v-if="formattedLogPayload"
                size="sm"
                variant="subtle"
                icon-left="copy"
                :label="__('Copy')"
                @click="copyLogText(formattedLogPayload, __('Payload copied.'))"
              />
            </div>
            <pre class="max-h-56 overflow-auto rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-3 font-mono text-xs text-ink-gray-9">{{ formattedLogPayload || '—' }}</pre>
          </div>

          <div v-if="logDetail.error" class="space-y-1.5">
            <h3 class="text-xs font-semibold uppercase tracking-wide text-red-700">
              {{ __('Error') }}
            </h3>
            <pre class="max-h-48 overflow-auto whitespace-pre-wrap rounded-lg border border-red-200 bg-red-50 p-3 font-mono text-xs text-red-800">{{ logDetail.error }}</pre>
          </div>

          <div class="space-y-1.5">
            <div class="flex items-center justify-between gap-2">
              <h3 class="text-xs font-semibold uppercase tracking-wide text-ink-gray-6">
                {{ __('Response') }}
              </h3>
              <Button
                v-if="formattedLogResponse"
                size="sm"
                variant="subtle"
                icon-left="copy"
                :label="__('Copy')"
                @click="copyLogText(formattedLogResponse, __('Response copied.'))"
              />
            </div>
            <pre class="max-h-56 overflow-auto rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-3 font-mono text-xs text-ink-gray-9">{{ formattedLogResponse || '—' }}</pre>
          </div>
        </div>
      </template>

      <template #actions>
        <div class="flex w-full justify-end">
          <Button variant="subtle" :label="__('Close')" @click="logDetailOpen = false" />
        </div>
      </template>
    </Dialog>

    <!-- Webhook Details Dialog (Read-only) -->
    <Dialog v-model="webhookDetailOpen" :options="{ size: '2xl' }">
      <template #body-title>
        <div class="flex flex-wrap items-center gap-2">
          <h2 class="text-base font-semibold text-ink-gray-9">{{ __('Webhook Details') }}</h2>
          <Badge
            v-if="selectedWebhookDetail"
            :label="selectedWebhookDetail.enabled ? __('Enabled') : __('Disabled')"
            :theme="selectedWebhookDetail.enabled ? 'green' : 'gray'"
          />
        </div>
      </template>

      <template #body-content>
        <div v-if="selectedWebhookDetail" class="space-y-4 bg-white">
          <dl class="grid grid-cols-1 gap-3 rounded-lg border border-outline-gray-2 bg-surface-gray-1/50 p-3.5 text-sm sm:grid-cols-2">
            <div class="sm:col-span-2">
              <dt class="text-xs font-medium text-ink-gray-5">{{ __('Name') }}</dt>
              <dd class="mt-0.5 break-all font-medium text-ink-gray-9">{{ selectedWebhookDetail.name }}</dd>
            </div>
            <div>
              <dt class="text-xs font-medium text-ink-gray-5">{{ __('DocType') }}</dt>
              <dd class="mt-0.5 text-ink-gray-9">{{ __(selectedWebhookDetail.webhook_doctype) }}</dd>
            </div>
            <div>
              <dt class="text-xs font-medium text-ink-gray-5">{{ __('Document Event') }}</dt>
              <dd class="mt-0.5">
                <span class="rounded bg-surface-gray-2 px-2 py-0.5 font-mono text-xs text-ink-gray-8">
                  {{ selectedWebhookDetail.webhook_docevent }}
                </span>
              </dd>
            </div>
            <div>
              <dt class="text-xs font-medium text-ink-gray-5">{{ __('Request Method') }}</dt>
              <dd class="mt-0.5">
                <span class="rounded bg-blue-50 px-2 py-0.5 font-mono text-xs font-medium text-blue-700">
                  {{ selectedWebhookDetail.request_method }}
                </span>
              </dd>
            </div>
            <div>
              <dt class="text-xs font-medium text-ink-gray-5">{{ __('Request Structure') }}</dt>
              <dd class="mt-0.5 text-ink-gray-9">
                {{ selectedWebhookDetail.request_structure || __('Default') }}
              </dd>
            </div>
            <div>
              <dt class="text-xs font-medium text-ink-gray-5">{{ __('Security') }}</dt>
              <dd class="mt-0.5 text-ink-gray-9">
                <span v-if="selectedWebhookDetail.enable_security">
                  {{ selectedWebhookDetail.has_secret ? __('Enabled (Secret saved)') : __('Enabled (No secret set)') }}
                </span>
                <span v-else class="text-ink-gray-6">{{ __('Disabled') }}</span>
              </dd>
            </div>
            <div>
              <dt class="text-xs font-medium text-ink-gray-5">{{ __('Updated') }}</dt>
              <dd class="mt-0.5 tabular-nums text-ink-gray-9">
                {{ formatWebhookTimestamp(selectedWebhookDetail.modified) }}
              </dd>
            </div>
            <div class="sm:col-span-2">
              <div class="flex items-center justify-between gap-2">
                <dt class="text-xs font-medium text-ink-gray-5">{{ __('Request URL') }}</dt>
                <Button
                  v-if="selectedWebhookDetail.request_url"
                  size="sm"
                  variant="subtle"
                  icon-left="copy"
                  :label="__('Copy')"
                  @click="copyLogText(selectedWebhookDetail.request_url, __('URL copied.'))"
                />
              </div>
              <dd class="mt-1 break-all rounded-md border border-outline-gray-2 bg-white px-2.5 py-1.5 font-mono text-xs text-ink-gray-9">
                {{ selectedWebhookDetail.request_url || '—' }}
              </dd>
            </div>
            <div class="sm:col-span-2">
              <dt class="text-xs font-medium text-ink-gray-5">{{ __('Condition') }}</dt>
              <dd class="mt-0.5 font-mono text-xs text-ink-gray-9">
                {{ selectedWebhookDetail.condition || '—' }}
              </dd>
            </div>
          </dl>

          <div class="space-y-1.5">
            <h3 class="text-xs font-semibold uppercase tracking-wide text-ink-gray-6">
              {{ __('Webhook Headers') }}
            </h3>
            <div
              v-if="selectedWebhookDetail.webhook_headers?.length"
              class="overflow-hidden rounded-lg border border-outline-gray-2"
            >
              <table class="min-w-full divide-y divide-outline-gray-1 text-xs">
                <thead class="bg-surface-gray-1 text-left font-medium text-ink-gray-6">
                  <tr>
                    <th class="px-3 py-2">{{ __('Header Key') }}</th>
                    <th class="px-3 py-2">{{ __('Header Value') }}</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-outline-gray-1 bg-white">
                  <tr v-for="(h, idx) in selectedWebhookDetail.webhook_headers" :key="idx">
                    <td class="px-3 py-2 font-mono font-medium text-ink-gray-9">{{ h.key }}</td>
                    <td class="break-all px-3 py-2 font-mono text-ink-gray-7">{{ h.value }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
            <p v-else class="text-xs text-ink-gray-5">{{ __('No custom headers configured.') }}</p>
          </div>

          <div v-if="formattedWebhookTemplate" class="space-y-1.5">
            <div class="flex items-center justify-between gap-2">
              <h3 class="text-xs font-semibold uppercase tracking-wide text-ink-gray-6">
                {{ __('JSON Template') }}
              </h3>
              <Button
                size="sm"
                variant="subtle"
                icon-left="copy"
                :label="__('Copy')"
                @click="copyLogText(formattedWebhookTemplate, __('Template copied.'))"
              />
            </div>
            <pre class="max-h-56 overflow-auto rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-3 font-mono text-xs text-ink-gray-9">{{ formattedWebhookTemplate }}</pre>
          </div>
        </div>
      </template>

      <template #actions>
        <div class="flex w-full flex-wrap items-center justify-between gap-2">
          <div class="flex flex-wrap items-center gap-2">
            <Button
              v-if="selectedWebhookDetail"
              variant="subtle"
              icon-left="activity"
              :label="__('View Logs')"
              @click="viewLogsForWebhook(selectedWebhookDetail)"
            />
            <Button
              v-if="selectedWebhookDetail"
              variant="subtle"
              theme="red"
              icon-left="trash-2"
              :disabled="busy"
              :label="__('Delete')"
              @click="confirmDeleteWebhook(selectedWebhookDetail)"
            />
          </div>
          <div class="flex flex-wrap items-center gap-2">
            <Button
              v-if="selectedWebhookDetail"
              variant="solid"
              icon-left="edit-2"
              :disabled="busy"
              :label="__('Edit')"
              @click="editFromDetail"
            />
            <Button variant="subtle" :label="__('Close')" @click="webhookDetailOpen = false" />
          </div>
        </div>
      </template>
    </Dialog>

    <!-- Delete Webhook Confirmation Dialog -->
    <Dialog v-model="deleteOpen" :options="{ size: 'sm' }">
      <template #body-title>
        <h2 class="text-base font-semibold text-ink-gray-9">{{ __('Delete Webhook') }}</h2>
      </template>
      <template #body-content>
        <p class="bg-white text-sm text-ink-gray-7">
          {{ __('Are you sure you want to delete webhook {0}? This action cannot be undone.', [deletingWebhook?.name || '']) }}
        </p>
      </template>
      <template #actions>
        <div class="flex w-full justify-between gap-2">
          <Button variant="subtle" :label="__('Cancel')" :disabled="deleting" @click="deleteOpen = false" />
          <Button
            variant="solid"
            theme="red"
            :label="__('Delete')"
            :loading="deleting"
            @click="executeDeleteWebhook"
          />
        </div>
      </template>
    </Dialog>

    <!-- Create / Edit Webhook Dialog -->
    <Dialog v-model="modalOpen" :options="{ size: '4xl' }">
      <template #body-title>
        <h2 class="text-base font-semibold text-ink-gray-9">
          {{ isEdit ? __('Edit Webhook') : __('Create Webhook') }}
        </h2>
      </template>

      <template #body-content>
        <form class="space-y-4 bg-white" @submit.prevent="submitWebhook">
          <div
            v-if="formError"
            role="alert"
            class="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700"
          >
            {{ formError }}
          </div>

          <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <label class="block space-y-1">
              <span class="block text-sm font-medium text-ink-gray-8">{{ __('DocType') }} *</span>
              <select
                v-model="form.webhook_doctype"
                class="dt-filter-select block h-9 w-full rounded-lg border border-outline-gray-2 bg-white text-sm text-ink-gray-9 disabled:bg-surface-gray-1 disabled:text-ink-gray-6"
                :disabled="saving || isEdit"
              >
                <optgroup v-if="crmDoctypeOptions.length" :label="__('DoubleT CRM')">
                  <option v-for="dt in crmDoctypeOptions" :key="dt" :value="dt">{{ __(dt) }}</option>
                </optgroup>
                <optgroup v-if="otherDoctypeOptions.length" :label="__('Other DocTypes')">
                  <option v-for="dt in otherDoctypeOptions" :key="dt" :value="dt">{{ dt }}</option>
                </optgroup>
                <template v-if="!crmDoctypeOptions.length && !otherDoctypeOptions.length">
                  <option v-for="dt in fallbackDoctypeOptions" :key="dt" :value="dt">{{ __(dt) }}</option>
                </template>
              </select>
            </label>

            <label class="block space-y-1">
              <span class="block text-sm font-medium text-ink-gray-8">{{ __('Document Event') }} *</span>
              <select
                v-model="form.webhook_docevent"
                class="dt-filter-select block h-9 w-full rounded-lg border border-outline-gray-2 bg-white text-sm text-ink-gray-9 disabled:bg-surface-gray-1 disabled:text-ink-gray-6"
                :disabled="saving || isEdit"
              >
                <option v-for="ev in eventOptions" :key="ev" :value="ev">{{ ev }}</option>
              </select>
            </label>

            <label class="block space-y-1 sm:col-span-2">
              <span class="text-sm font-medium text-ink-gray-8">{{ __('Request URL') }} *</span>
              <TextInput
                v-model="form.request_url"
                type="url"
                class="h-9"
                placeholder="https://example.com/webhooks/crm"
                :disabled="saving"
              />
            </label>

            <label class="block space-y-1">
              <span class="block text-sm font-medium text-ink-gray-8">{{ __('Request Method') }}</span>
              <select
                v-model="form.request_method"
                class="dt-filter-select block h-9 w-full rounded-lg border border-outline-gray-2 bg-white text-sm text-ink-gray-9"
                :disabled="saving"
              >
                <option v-for="m in WEBHOOK_METHODS" :key="m" :value="m">{{ m }}</option>
              </select>
            </label>

            <label class="block space-y-1">
              <span class="block text-sm font-medium text-ink-gray-8">{{ __('Request Structure') }}</span>
              <select
                v-model="form.request_structure"
                class="dt-filter-select block h-9 w-full rounded-lg border border-outline-gray-2 bg-white text-sm text-ink-gray-9"
                :disabled="saving"
              >
                <option value="">{{ __('Default') }}</option>
                <option value="Form URL-Encoded">Form URL-Encoded</option>
                <option value="JSON">JSON</option>
              </select>
            </label>

            <label class="block space-y-1 sm:col-span-2">
              <span class="text-sm font-medium text-ink-gray-8">
                {{ __('JSON Template') }}
                <span v-if="form.request_structure === 'JSON'" class="text-ink-red-3">*</span>
                <span v-else class="font-normal text-ink-gray-5">({{ __('optional') }})</span>
              </span>
              <textarea
                v-model="form.webhook_json"
                rows="12"
                class="form-textarea min-h-[260px] w-full rounded-lg border border-outline-gray-2 bg-surface-white p-3 font-mono text-xs leading-relaxed text-ink-gray-9"
                placeholder='{ "name": "{{ doc.name }}" }'
                :disabled="saving"
              />
            </label>

            <label class="block space-y-1 sm:col-span-2">
              <span class="text-sm font-medium text-ink-gray-8">
                {{ __('Condition') }}
                <span class="font-normal text-ink-gray-5">({{ __('optional') }})</span>
              </span>
              <TextInput
                v-model="form.condition"
                type="text"
                class="h-9 font-mono text-xs"
                placeholder="doc.status == 'Open'"
                :disabled="saving"
              />
            </label>

            <div class="space-y-2 sm:col-span-2">
              <div class="flex flex-wrap items-center justify-between gap-2">
                <span class="text-sm font-medium text-ink-gray-8">
                  {{ __('Webhook Headers') }}
                  <span class="font-normal text-ink-gray-5">({{ __('optional') }})</span>
                </span>
                <Button
                  type="button"
                  size="sm"
                  variant="subtle"
                  icon-left="plus"
                  :disabled="saving"
                  :label="__('Add Header')"
                  @click="addHeaderRow"
                />
              </div>
              <div v-if="form.webhook_headers.length" class="space-y-2">
                <div
                  v-for="(header, idx) in form.webhook_headers"
                  :key="idx"
                  class="flex items-center gap-2"
                >
                  <TextInput
                    v-model="header.key"
                    type="text"
                    class="h-9 min-w-0 flex-1 font-mono text-xs"
                    :placeholder="__('Header Key')"
                    :aria-label="__('Header Key')"
                    :disabled="saving"
                  />
                  <TextInput
                    v-model="header.value"
                    type="text"
                    class="h-9 min-w-0 flex-1 font-mono text-xs"
                    :placeholder="__('Header Value')"
                    :aria-label="__('Header Value')"
                    :disabled="saving"
                  />
                  <Button
                    type="button"
                    size="sm"
                    variant="subtle"
                    icon="trash-2"
                    :disabled="saving"
                    :aria-label="__('Remove Header')"
                    @click="removeHeaderRow(idx)"
                  />
                </div>
              </div>
              <p v-else class="text-xs text-ink-gray-5">
                {{ __('No custom headers configured.') }}
              </p>
            </div>

            <div class="flex flex-wrap items-center gap-5 sm:col-span-2">
              <label class="inline-flex cursor-pointer items-center gap-2 text-sm text-ink-gray-9">
                <input v-model="form.enabled" type="checkbox" class="size-4 rounded border-outline-gray-3" :disabled="saving" />
                <span>{{ __('Enable Webhook') }}</span>
              </label>
              <label class="inline-flex cursor-pointer items-center gap-2 text-sm text-ink-gray-9">
                <input v-model="form.enable_security" type="checkbox" class="size-4 rounded border-outline-gray-3" :disabled="saving" />
                <span>{{ __('Enable Security') }}</span>
              </label>
            </div>

            <label v-if="form.enable_security" class="block space-y-1 sm:col-span-2">
              <span class="text-sm font-medium text-ink-gray-8">
                {{ isEdit && form.has_secret ? __('Replace Webhook Secret (optional)') : __('Webhook Secret') }}
              </span>
              <div class="relative">
                <TextInput
                  v-model="form.webhook_secret"
                  :type="showWebhookSecret ? 'text' : 'password'"
                  class="h-9 pr-10"
                  autocomplete="new-password"
                  :disabled="saving"
                />
                <button
                  type="button"
                  class="absolute inset-y-0 right-0 flex w-9 items-center justify-center rounded-r-md text-ink-gray-6 hover:text-[var(--dt-royal)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--dt-royal)] disabled:opacity-50"
                  :aria-label="showWebhookSecret ? __('Hide secret') : __('Show secret')"
                  :title="showWebhookSecret ? __('Hide secret') : __('Show secret')"
                  :aria-pressed="showWebhookSecret"
                  :disabled="saving"
                  @click="showWebhookSecret = !showWebhookSecret"
                >
                  <FeatherIcon :name="showWebhookSecret ? 'eye-off' : 'eye'" class="size-4" />
                </button>
              </div>
              <span v-if="isEdit && form.has_secret" class="block text-xs text-ink-gray-6">
                {{ __('A secret is already saved. Leave blank to keep the existing secret.') }}
              </span>
            </label>
          </div>
        </form>
      </template>

      <template #actions>
        <div class="flex w-full justify-between gap-2">
          <Button variant="subtle" :label="__('Cancel')" :disabled="saving" @click="modalOpen = false" />
          <Button
            variant="solid"
            :label="isEdit ? __('Save') : __('Create Webhook')"
            :loading="saving"
            @click="submitWebhook"
          />
        </div>
      </template>
    </Dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { Badge, Button, Dialog, ErrorMessage, FeatherIcon, TextInput, call, toast } from 'frappe-ui'
import RecordLoadError from '@/components/RecordLoadError.vue'
import { webhooksProviderStatus } from '@/utils/integrations'
import {
  PRIORITY_WEBHOOK_DOCTYPES,
  WEBHOOK_DOCEVENTS,
  WEBHOOK_LOG_DATE_RANGE_OPTIONS,
  WEBHOOK_LOG_STATUS_OPTIONS,
  WEBHOOK_METHODS,
  buildWebhookPayload,
  formatWebhookFilterLabel,
  formatWebhookTimestamp,
  prettyPrintJsonOrText,
  validateWebhookForm,
} from '@/utils/webhooks'

const activeTab = ref('webhooks')
const webhooks = ref([])
const webhookDoctypes = ref([])
const logs = ref([])
const selectedWebhookFilter = ref('')
const selectedStatusFilter = ref('')
const selectedDateRange = ref('')
const logSearch = ref('')
let logSearchTimer = null

const logDetailOpen = ref(false)
const logDetailLoading = ref(false)
const logDetailError = ref('')
const logDetail = ref(null)

const webhookDetailOpen = ref(false)
const selectedWebhookDetail = ref(null)

const deleteOpen = ref(false)
const deletingWebhook = ref(null)
const deleting = ref(false)

const loading = ref(true)
const logsLoading = ref(false)
const saving = ref(false)
const togglingName = ref('')
const loadError = ref(null)
const actionError = ref('')

const modalOpen = ref(false)
const isEdit = ref(false)
const formError = ref('')

const showWebhookSecret = ref(false)
const form = reactive({
  name: '',
  webhook_doctype: PRIORITY_WEBHOOK_DOCTYPES[0],
  webhook_docevent: WEBHOOK_DOCEVENTS[0],
  request_url: '',
  request_method: 'POST',
  request_structure: '',
  webhook_json: '',
  condition: '',
  webhook_headers: [],
  enabled: true,
  enable_security: false,
  has_secret: false,
  webhook_secret: '',
})

const busy = computed(() => saving.value || deleting.value || Boolean(togglingName.value))
const statusBadge = computed(() => webhooksProviderStatus(webhooks.value))
const formattedWebhookTemplate = computed(() =>
  prettyPrintJsonOrText(selectedWebhookDetail.value?.webhook_json)
)
const hasActiveLogFilters = computed(() =>
  Boolean(
    selectedWebhookFilter.value ||
      selectedStatusFilter.value ||
      selectedDateRange.value ||
      logSearch.value.trim()
  )
)
const formattedLogHeaders = computed(() => prettyPrintJsonOrText(logDetail.value?.headers))
const formattedLogPayload = computed(() => prettyPrintJsonOrText(logDetail.value?.data))
const formattedLogResponse = computed(() => prettyPrintJsonOrText(logDetail.value?.response))

const crmDoctypeOptions = computed(() =>
  webhookDoctypes.value
    .filter((item) => item.module === 'DoubleT CRM')
    .map((item) => item.name)
)

const otherDoctypeOptions = computed(() => {
  const list = webhookDoctypes.value
    .filter((item) => item.module !== 'DoubleT CRM')
    .map((item) => item.name)
  if (
    form.webhook_doctype &&
    !crmDoctypeOptions.value.includes(form.webhook_doctype) &&
    !list.includes(form.webhook_doctype)
  ) {
    list.unshift(form.webhook_doctype)
  }
  return list
})

const fallbackDoctypeOptions = computed(() => {
  const list = [...PRIORITY_WEBHOOK_DOCTYPES]
  if (form.webhook_doctype && !list.includes(form.webhook_doctype)) {
    list.push(form.webhook_doctype)
  }
  return list
})

const eventOptions = computed(() => {
  const list = [...WEBHOOK_DOCEVENTS]
  if (form.webhook_docevent && !list.includes(form.webhook_docevent)) {
    list.push(form.webhook_docevent)
  }
  return list
})

function extractError(err, fallback) {
  return err?.messages?.[0] || err?.message || fallback
}

async function loadWebhooks() {
  loading.value = true
  try {
    const res = await call('doublet_crm.api.webhooks.list_webhooks')
    webhooks.value = Array.isArray(res) ? res : []
  } finally {
    loading.value = false
  }
}

function scheduleLogSearch() {
  if (logSearchTimer) clearTimeout(logSearchTimer)
  logSearchTimer = setTimeout(() => {
    loadLogs()
  }, 300)
}

function clearLogFilters() {
  if (logSearchTimer) clearTimeout(logSearchTimer)
  selectedWebhookFilter.value = ''
  selectedStatusFilter.value = ''
  selectedDateRange.value = ''
  logSearch.value = ''
  loadLogs()
}

async function openLogDetail(log) {
  if (!log?.name) return
  logDetailOpen.value = true
  logDetailLoading.value = true
  logDetailError.value = ''
  logDetail.value = null
  try {
    const res = await call('doublet_crm.api.webhooks.get_webhook_log_detail', {
      name: log.name,
    })
    logDetail.value = res || null
  } catch (err) {
    logDetailError.value = extractError(err, __('Unable to load request log details.'))
  } finally {
    logDetailLoading.value = false
  }
}

async function copyLogText(text, successMsg) {
  if (!text) return
  try {
    await navigator.clipboard.writeText(text)
    toast.success(successMsg)
  } catch {
    toast.error(__('Unable to copy to clipboard.'))
  }
}

async function loadLogs() {
  logsLoading.value = true
  actionError.value = ''
  try {
    const params = { limit: 50 }
    if (selectedWebhookFilter.value) {
      params.webhook = selectedWebhookFilter.value
    }
    if (selectedStatusFilter.value) {
      params.status = selectedStatusFilter.value
    }
    if (selectedDateRange.value) {
      params.date_range = selectedDateRange.value
    }
    if (logSearch.value.trim()) {
      params.search = logSearch.value.trim()
    }
    const res = await call('doublet_crm.api.webhooks.list_webhook_logs', params)
    logs.value = Array.isArray(res) ? res : []
  } catch (err) {
    actionError.value = extractError(err, __('Unable to load webhook request logs.'))
  } finally {
    logsLoading.value = false
  }
}

async function loadWebhookDoctypes() {
  const res = await call('doublet_crm.api.webhooks.list_webhook_doctypes')
  webhookDoctypes.value = Array.isArray(res) ? res : []
}

async function loadAll() {
  loadError.value = null
  actionError.value = ''
  try {
    await Promise.all([loadWebhooks(), loadWebhookDoctypes(), loadLogs()])
  } catch (err) {
    loadError.value = err
  }
}

function switchTab(tab) {
  activeTab.value = tab
  if (tab === 'logs') {
    loadLogs()
  }
}

function refreshCurrentTab() {
  if (activeTab.value === 'logs') {
    loadLogs()
  } else {
    loadWebhooks().catch((err) => {
      actionError.value = extractError(err, __('Unable to load webhooks.'))
    })
  }
}

function addHeaderRow() {
  form.webhook_headers.push({ key: '', value: '' })
}

function removeHeaderRow(idx) {
  form.webhook_headers.splice(idx, 1)
}

function openCreate() {
  isEdit.value = false
  formError.value = ''
  Object.assign(form, {
    name: '',
    webhook_doctype: PRIORITY_WEBHOOK_DOCTYPES[0],
    webhook_docevent: WEBHOOK_DOCEVENTS[0],
    request_url: '',
    request_method: 'POST',
    request_structure: '',
    webhook_json: '',
    condition: '',
    webhook_headers: [],
    enabled: true,
    enable_security: false,
    has_secret: false,
    webhook_secret: '',
  })
  modalOpen.value = true
}

function openEdit(row) {
  isEdit.value = true
  formError.value = ''
  Object.assign(form, {
    name: row.name,
    webhook_doctype: row.webhook_doctype || PRIORITY_WEBHOOK_DOCTYPES[0],
    webhook_docevent: row.webhook_docevent || WEBHOOK_DOCEVENTS[0],
    request_url: row.request_url || '',
    request_method: row.request_method || 'POST',
    request_structure: row.request_structure || '',
    webhook_json: row.webhook_json || '',
    condition: row.condition || '',
    webhook_headers: Array.isArray(row.webhook_headers)
      ? row.webhook_headers.map((h) => ({ key: h?.key || '', value: h?.value || '' }))
      : [],
    enabled: Boolean(row.enabled),
    enable_security: Boolean(row.enable_security),
    has_secret: Boolean(row.has_secret),
    webhook_secret: '',
  })
  modalOpen.value = true
}

function openWebhookDetail(row) {
  selectedWebhookDetail.value = row
  webhookDetailOpen.value = true
}

function editFromDetail() {
  if (!selectedWebhookDetail.value) return
  const target = selectedWebhookDetail.value
  webhookDetailOpen.value = false
  openEdit(target)
}

function viewLogsForWebhook(row) {
  if (!row?.name) return
  webhookDetailOpen.value = false
  selectedWebhookFilter.value = row.name
  selectedStatusFilter.value = ''
  selectedDateRange.value = ''
  logSearch.value = ''
  activeTab.value = 'logs'
  loadLogs()
}

function confirmDeleteWebhook(row) {
  if (!row?.name) return
  deletingWebhook.value = row
  deleteOpen.value = true
}

async function executeDeleteWebhook() {
  const target = deletingWebhook.value
  if (!target?.name) return
  deleting.value = true
  actionError.value = ''
  try {
    await call('doublet_crm.api.webhooks.delete_webhook', { name: target.name })
    deleteOpen.value = false
    deletingWebhook.value = null
    if (selectedWebhookDetail.value?.name === target.name) {
      webhookDetailOpen.value = false
      selectedWebhookDetail.value = null
    }
    if (selectedWebhookFilter.value === target.name) {
      selectedWebhookFilter.value = ''
    }
    toast.success(__('Webhook deleted.'))
    await loadWebhooks()
  } catch (err) {
    actionError.value = extractError(err, __('Unable to delete webhook.'))
    deleteOpen.value = false
  } finally {
    deleting.value = false
  }
}

async function submitWebhook() {
  formError.value = ''
  const validationErr = validateWebhookForm(form)
  if (validationErr) {
    formError.value = __(validationErr)
    return
  }

  saving.value = true
  try {
    await call('doublet_crm.api.webhooks.save_webhook', {
      payload: buildWebhookPayload(form, isEdit.value),
    })
    modalOpen.value = false
    toast.success(isEdit.value ? __('Webhook updated.') : __('Webhook created.'))
    await loadWebhooks()
  } catch (err) {
    formError.value = extractError(err, __('Unable to save webhook.'))
  } finally {
    saving.value = false
  }
}

async function toggleRow(row) {
  if (busy.value) return
  actionError.value = ''
  togglingName.value = row.name
  try {
    const updated = await call('doublet_crm.api.webhooks.toggle_webhook', {
      name: row.name,
      enabled: row.enabled ? 0 : 1,
    })
    const idx = webhooks.value.findIndex((item) => item.name === row.name)
    if (idx >= 0 && updated) {
      webhooks.value[idx] = updated
    }
    toast.success(updated?.enabled ? __('Webhook enabled.') : __('Webhook disabled.'))
  } catch (err) {
    actionError.value = extractError(err, __('Unable to toggle webhook.'))
  } finally {
    togglingName.value = ''
  }
}

onMounted(loadAll)
</script>
