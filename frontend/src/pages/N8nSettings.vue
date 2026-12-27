<template>
  <RecordLoadError
    v-if="loadError"
    :error="loadError"
    entity="n8n integration"
    list-route="Integrations"
    @retry="loadPage"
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
            class="flex size-10 shrink-0 items-center justify-center rounded-lg border border-orange-200 bg-orange-50 text-orange-600"
            aria-hidden="true"
          >
            <FeatherIcon name="git-branch" class="size-5" />
          </div>
          <div class="min-w-0">
            <div class="flex flex-wrap items-center gap-2.5">
              <h1 class="text-xl font-semibold text-ink-gray-9">{{ __('n8n Integration') }}</h1>
              <Badge :label="__(n8nProviderStatus(settings).label)" :theme="n8nProviderStatus(settings).theme" />
            </div>
            <p class="mt-1 text-sm text-ink-gray-6">
              {{ __('Dispatch DoubleT Lead events to an n8n webhook without blocking Lead saves.') }}
            </p>
          </div>
        </div>

        <button
          type="button"
          class="inline-flex h-9 shrink-0 touch-manipulation select-none items-center gap-1.5 rounded-lg border border-outline-gray-2 bg-surface-white px-3 text-sm font-medium text-ink-gray-9 shadow-sm transition-colors duration-150 hover:border-[var(--dt-royal)] hover:bg-surface-gray-1 active:scale-[0.97]"
          @click="openInN8n"
        >
          <span>{{ __('Open in n8n') }}</span>
          <FeatherIcon name="arrow-up-right" class="size-4 text-ink-gray-6" aria-hidden="true" />
        </button>
      </div>
    </header>

    <!-- 4-Step Pipeline Preview -->
    <section
      v-if="!loading"
      class="rounded-xl border border-outline-gray-2 bg-surface-white p-3.5 shadow-sm"
      :aria-label="__('Pipeline Preview')"
    >
      <div class="mb-2.5 flex items-center justify-between gap-2">
        <span class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">
          {{ __('Pipeline Preview') }}
        </span>
        <span class="text-xs text-ink-gray-6">
          {{ form.enabled ? __('Live configuration') : __('Webhook disabled') }}
        </span>
      </div>
      <div class="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-4">
        <div
          v-for="(step, idx) in pipelineSteps"
          :key="step.key"
          class="relative flex min-w-0 items-center justify-between gap-2 rounded-lg border px-3 py-2 transition-colors duration-150"
          :class="
            step.active
              ? 'border-emerald-200 bg-emerald-50/50 text-ink-gray-9'
              : 'border-outline-gray-2 bg-surface-gray-1/60 text-ink-gray-5'
          "
        >
          <div class="flex min-w-0 items-center gap-2">
            <span
              class="flex size-5 shrink-0 items-center justify-center rounded-full text-[11px] font-semibold tabular-nums"
              :class="step.active ? 'bg-emerald-600 text-white' : 'bg-surface-gray-3 text-ink-gray-6'"
            >
              {{ idx + 1 }}
            </span>
            <div class="min-w-0">
              <p class="truncate text-xs font-medium">{{ __(step.title) }}</p>
              <p class="truncate text-[11px] text-ink-gray-6 tabular-nums">{{ step.detail }}</p>
            </div>
          </div>
          <Badge
            :label="step.active ? __('Active') : __('Off')"
            :theme="step.active ? 'green' : 'gray'"
            class="shrink-0"
          />
        </div>
      </div>
    </section>

    <p v-if="loading" role="status" class="rounded-xl border border-outline-gray-2 bg-surface-white p-6 text-sm text-ink-gray-6">
      {{ __('Loading n8n settings…') }}
    </p>

    <template v-else>
      <!-- Tabs: Configuration & Policy | Delivery Logs -->
      <div
        role="tablist"
        :aria-label="__('n8n sections')"
        class="flex flex-wrap gap-1 border-b border-outline-gray-2"
      >
        <button
          type="button"
          role="tab"
          :aria-selected="activeTab === 'config'"
          class="inline-flex min-h-[40px] touch-manipulation select-none items-center gap-2 border-b-2 px-3 py-2 text-sm font-medium transition-colors duration-150"
          :class="
            activeTab === 'config'
              ? 'border-ink-gray-9 text-ink-gray-9'
              : 'border-transparent text-ink-gray-6 hover:text-ink-gray-9'
          "
          @click="activeTab = 'config'"
        >
          <FeatherIcon name="sliders" class="size-4" aria-hidden="true" />
          <span>{{ __('Configuration & Policy') }}</span>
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
          @click="activeTab = 'logs'"
        >
          <FeatherIcon name="activity" class="size-4" aria-hidden="true" />
          <span>{{ __('Delivery Logs') }}</span>
          <span class="rounded-full bg-surface-gray-2 px-2 py-0.5 text-xs font-medium text-ink-gray-7 tabular-nums">
            {{ logs.length }}
          </span>
        </button>
      </div>

      <!-- Tab 1: Configuration & Policy -->
      <form v-if="activeTab === 'config'" class="space-y-5" @submit.prevent="save">
        <ErrorMessage v-if="formError" :message="formError" />
        <div
          v-if="saveMessage"
          role="status"
          class="flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-900"
        >
          <FeatherIcon name="check-circle" class="size-4 shrink-0 text-emerald-600" aria-hidden="true" />
          <span>{{ saveMessage }}</span>
        </div>

        <!-- Card 1: Connection & Workflow -->
        <section class="min-w-0 space-y-4 rounded-xl border border-outline-gray-2 bg-surface-white p-4 shadow-sm sm:p-5">
          <div class="flex flex-wrap items-center justify-between gap-3 border-b border-outline-gray-1 pb-3">
            <div>
              <h2 class="text-base font-medium text-ink-gray-9">{{ __('Connection & Workflow') }}</h2>
              <p class="text-xs text-ink-gray-6">
                {{ __('Configure webhook endpoint, n8n workflow link and request signing.') }}
              </p>
            </div>
            <div class="flex items-center gap-3">
              <span id="enable-n8n-label" class="text-sm font-medium text-ink-gray-9">
                {{ __('Enable n8n webhook') }}
              </span>
              <button
                type="button"
                role="switch"
                aria-labelledby="enable-n8n-label"
                :aria-checked="form.enabled"
                :disabled="busy"
                class="relative inline-flex h-6 w-11 shrink-0 cursor-pointer touch-manipulation items-center rounded-full border-2 border-transparent transition-colors duration-150 ease-[cubic-bezier(0.23,1,0.32,1)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink-gray-9 disabled:cursor-not-allowed disabled:opacity-50"
                :class="form.enabled ? 'bg-ink-gray-9' : 'bg-surface-gray-4'"
                @click="form.enabled = !form.enabled"
              >
                <span
                  aria-hidden="true"
                  class="pointer-events-none inline-block size-5 rounded-full bg-white shadow-sm transition-transform duration-150 ease-[cubic-bezier(0.23,1,0.32,1)]"
                  :class="form.enabled ? 'translate-x-5' : 'translate-x-0'"
                />
              </button>
            </div>
          </div>

          <div class="grid gap-4 sm:grid-cols-2">
            <label class="flex flex-col gap-1.5 text-sm sm:col-span-2">
              <span class="font-medium text-ink-gray-8">
                {{ __('Webhook URL') }}
                <span v-if="form.enabled" class="text-ink-red-3">*</span>
              </span>
              <TextInput
                v-model="form.webhookUrl"
                type="url"
                class="h-9"
                placeholder="https://n8n.example.com/webhook/lead"
                :disabled="busy"
              />
            </label>

            <label class="flex flex-col gap-1.5 text-sm sm:col-span-2">
              <span class="font-medium text-ink-gray-8">
                {{ __('n8n Workflow URL') }}
                <span class="font-normal text-ink-gray-5">({{ __('optional') }})</span>
              </span>
              <div class="flex flex-col gap-2 sm:flex-row sm:items-center">
                <TextInput
                  v-model="form.workflowUrl"
                  type="url"
                  class="h-9 min-w-0 flex-1"
                  placeholder="https://n8n.example.com/workflow/lead-scoring"
                  :disabled="busy"
                />
                <a
                  v-if="isValidWorkflowUrl"
                  :href="normalizedWorkflowUrl"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="inline-flex h-9 shrink-0 touch-manipulation select-none items-center justify-center gap-1.5 rounded-md border border-outline-gray-2 bg-surface-gray-1 px-3 text-xs font-medium text-ink-gray-9 transition-colors duration-150 hover:bg-surface-gray-2"
                >
                  <span>{{ __('Open in n8n') }}</span>
                  <FeatherIcon name="arrow-up-right" class="size-3.5" aria-hidden="true" />
                </a>
              </div>
              <span class="text-xs text-ink-gray-6">
                {{ __('Link to the n8n workflow canvas for quick inspection alongside delivery logs.') }}
              </span>
            </label>

            <div class="flex flex-col gap-1.5 text-sm">
              <span class="font-medium text-ink-gray-8">{{ __('Authentication') }}</span>
              <Autocomplete
                :model-value="authModeOption"
                :options="authModeOptions"
                size="sm"
                :disabled="busy"
                :placeholder="__('Authentication')"
                @update:model-value="val => { if (val?.value) form.authMode = val.value }"
              />
            </div>

            <label v-if="form.authMode === 'Header'" class="flex flex-col gap-1.5 text-sm">
              <span class="font-medium text-ink-gray-8">{{ __('Auth Header Name') }}</span>
              <TextInput
                v-model="form.authHeaderName"
                class="h-9"
                placeholder="X-DoubleT-Secret"
                :disabled="busy"
              />
            </label>

            <label class="flex flex-col gap-1.5 text-sm" :class="form.authMode === 'HMAC-SHA256' ? '' : 'sm:col-span-2'">
              <span class="font-medium text-ink-gray-8">
                {{ settings?.auth_secret_configured ? __('Replace Auth Secret (optional)') : __('Auth Secret') }}
              </span>
              <div class="relative">
                <TextInput
                  v-model="form.authSecret"
                  :type="showAuthSecret ? 'text' : 'password'"
                  class="h-9 pr-10"
                  autocomplete="new-password"
                  :disabled="busy"
                />
                <button
                  type="button"
                  class="absolute inset-y-0 right-0 flex w-9 items-center justify-center rounded-r-md text-ink-gray-6 hover:text-[var(--dt-royal)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--dt-royal)] disabled:opacity-50"
                  :aria-label="showAuthSecret ? __('Hide secret') : __('Show secret')"
                  :title="showAuthSecret ? __('Hide secret') : __('Show secret')"
                  :aria-pressed="showAuthSecret"
                  :disabled="busy"
                  @click="showAuthSecret = !showAuthSecret"
                >
                  <FeatherIcon :name="showAuthSecret ? 'eye-off' : 'eye'" class="size-4" />
                </button>
              </div>
              <span class="text-xs text-ink-gray-6">
                {{
                  settings?.auth_secret_configured
                    ? __('A secret is already saved. Leave blank to keep the existing secret.')
                    : __('Required to enable delivery. Select signed requests for the Telegram workflow.')
                }}
              </span>
            </label>
          </div>

          <div class="border-t border-outline-gray-1 pt-3">
            <p class="mb-2 text-xs font-medium uppercase tracking-wide text-ink-gray-5">
              {{ __('Lead Events') }}
            </p>
            <div class="flex flex-wrap gap-x-6 gap-y-2">
              <label class="inline-flex min-h-[36px] cursor-pointer items-center gap-2 text-sm text-ink-gray-9">
                <input v-model="form.triggerOnLeadCreate" type="checkbox" class="size-4 rounded" :disabled="busy" />
                <span>{{ __('Trigger on Lead Create') }}</span>
              </label>
              <label class="inline-flex min-h-[36px] cursor-pointer items-center gap-2 text-sm text-ink-gray-9">
                <input v-model="form.triggerOnLeadUpdate" type="checkbox" class="size-4 rounded" :disabled="busy" />
                <span>{{ __('Trigger on Lead Update') }}</span>
              </label>
            </div>
          </div>
        </section>

        <!-- Card 2: Automation Policy -->
        <section
          class="min-w-0 space-y-4 rounded-xl border border-outline-gray-2 bg-surface-white p-4 shadow-sm sm:p-5"
          aria-labelledby="automation-policy-title"
        >
          <div class="border-b border-outline-gray-1 pb-3">
            <h2 id="automation-policy-title" class="text-base font-medium text-ink-gray-9">
              {{ __('Automation Policy') }}
            </h2>
            <p class="text-xs text-ink-gray-6">
              {{ __('The CRM owns these rules and sends them with every signed webhook. n8n only executes them.') }}
            </p>
          </div>

          <!-- Score Tier Visual Bar -->
          <div class="space-y-2 rounded-lg border border-outline-gray-2 bg-surface-gray-1/60 p-3">
            <div class="flex flex-wrap items-center justify-between gap-2 text-xs">
              <span class="font-medium text-ink-gray-8">{{ __('Lead Score Tiers (0–100)') }}</span>
              <span class="text-ink-gray-6 tabular-nums">
                {{ __('Cold') }}: &lt;{{ scoreBands.warm }} · {{ __('Warm') }}: {{ scoreBands.warm }}–{{ scoreBands.warmEnd }} · {{ __('Hot') }}: {{ scoreBands.hot }}–100
              </span>
            </div>
            <div class="flex h-3 w-full overflow-hidden rounded-full bg-surface-gray-2" role="img" :aria-label="__('Score tier distribution bar')">
              <div
                class="h-full bg-slate-400 transition-[width] duration-200 ease-out"
                :style="{ width: `${scoreBands.coldPct}%` }"
              />
              <div
                class="h-full bg-amber-400 transition-[width] duration-200 ease-out"
                :style="{ width: `${scoreBands.warmPct}%` }"
              />
              <div
                class="h-full bg-rose-500 transition-[width] duration-200 ease-out"
                :style="{ width: `${scoreBands.hotPct}%` }"
              />
            </div>
            <div class="flex flex-wrap gap-4 text-xs text-ink-gray-7 tabular-nums">
              <span class="inline-flex items-center gap-1.5">
                <span class="size-2.5 rounded-full bg-slate-400" aria-hidden="true" />
                {{ __('Cold') }} (0–{{ scoreBands.coldEnd }})
              </span>
              <span class="inline-flex items-center gap-1.5">
                <span class="size-2.5 rounded-full bg-amber-400" aria-hidden="true" />
                {{ __('Warm') }} ({{ scoreBands.warm }}–{{ scoreBands.warmEnd }})
              </span>
              <span class="inline-flex items-center gap-1.5">
                <span class="size-2.5 rounded-full bg-rose-500" aria-hidden="true" />
                {{ __('Hot') }} ({{ scoreBands.hot }}–100)
              </span>
            </div>
          </div>

          <div class="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <label class="flex flex-col gap-1.5 text-sm">
              <span class="font-medium text-ink-gray-8">{{ __('Warm threshold') }}</span>
              <TextInput
                v-model="form.warmThreshold"
                type="number"
                inputmode="numeric"
                class="h-9 tabular-nums"
                min="0"
                max="99"
                :disabled="busy"
              />
            </label>
            <label class="flex flex-col gap-1.5 text-sm">
              <span class="font-medium text-ink-gray-8">{{ __('Hot threshold') }}</span>
              <TextInput
                v-model="form.hotThreshold"
                type="number"
                inputmode="numeric"
                class="h-9 tabular-nums"
                min="1"
                max="100"
                :disabled="busy"
              />
            </label>
            <label class="flex flex-col gap-1.5 text-sm">
              <span class="font-medium text-ink-gray-8">{{ __('Warm SLA (hours)') }}</span>
              <TextInput
                v-model="form.warmSlaHours"
                type="number"
                inputmode="numeric"
                class="h-9 tabular-nums"
                min="1"
                :disabled="busy"
              />
            </label>
            <label class="flex flex-col gap-1.5 text-sm">
              <span class="font-medium text-ink-gray-8">{{ __('Hot SLA (hours)') }}</span>
              <TextInput
                v-model="form.hotSlaHours"
                type="number"
                inputmode="numeric"
                class="h-9 tabular-nums"
                min="1"
                :disabled="busy"
              />
            </label>
          </div>
          <p class="text-xs text-ink-gray-6">
            {{ __('Required: 0 ≤ Warm < Hot ≤ 100 and SLA hours greater than 0.') }}
          </p>

          <div class="space-y-3 border-t border-outline-gray-1 pt-3">
            <div class="flex items-center justify-between gap-4">
              <div class="min-w-0">
                <span id="enable-ai-copilot-label" class="block text-sm font-medium text-ink-gray-9">
                  {{ __('Enable AI Sales Copilot (Draft Tasks)') }}
                </span>
                <span class="text-xs text-ink-gray-6">
                  {{ __('Generates draft follow-up summaries and next-best-action tasks for sales.') }}
                </span>
              </div>
              <button
                type="button"
                role="switch"
                aria-labelledby="enable-ai-copilot-label"
                :aria-checked="form.enableAiCopilot"
                :disabled="busy"
                class="relative inline-flex h-6 w-11 shrink-0 cursor-pointer touch-manipulation items-center rounded-full border-2 border-transparent transition-colors duration-150 ease-[cubic-bezier(0.23,1,0.32,1)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink-gray-9 disabled:cursor-not-allowed disabled:opacity-50"
                :class="form.enableAiCopilot ? 'bg-ink-gray-9' : 'bg-surface-gray-4'"
                @click="form.enableAiCopilot = !form.enableAiCopilot"
              >
                <span
                  aria-hidden="true"
                  class="pointer-events-none inline-block size-5 rounded-full bg-white shadow-sm transition-transform duration-150 ease-[cubic-bezier(0.23,1,0.32,1)]"
                  :class="form.enableAiCopilot ? 'translate-x-5' : 'translate-x-0'"
                />
              </button>
            </div>

            <div class="flex items-start justify-between gap-4">
              <div class="min-w-0">
                <span id="enable-telegram-label" class="block text-sm font-medium text-ink-gray-9">
                  {{ __('Enable Telegram alert for Managers (optional)') }}
                </span>
                <p class="mt-0.5 text-xs text-ink-gray-6">
                  {{
                    __('Telegram is an optional out-of-band alert for Managers, off by default. It only carries the Lead code, score tier and a CRM link — never customer personal data. Sales users are notified inside the CRM.')
                  }}
                </p>
              </div>
              <button
                type="button"
                role="switch"
                aria-labelledby="enable-telegram-label"
                :aria-checked="form.enableTelegramAlert"
                :disabled="busy"
                class="relative mt-0.5 inline-flex h-6 w-11 shrink-0 cursor-pointer touch-manipulation items-center rounded-full border-2 border-transparent transition-colors duration-150 ease-[cubic-bezier(0.23,1,0.32,1)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink-gray-9 disabled:cursor-not-allowed disabled:opacity-50"
                :class="form.enableTelegramAlert ? 'bg-ink-gray-9' : 'bg-surface-gray-4'"
                @click="form.enableTelegramAlert = !form.enableTelegramAlert"
              >
                <span
                  aria-hidden="true"
                  class="pointer-events-none inline-block size-5 rounded-full bg-white shadow-sm transition-transform duration-150 ease-[cubic-bezier(0.23,1,0.32,1)]"
                  :class="form.enableTelegramAlert ? 'translate-x-5' : 'translate-x-0'"
                />
              </button>
            </div>
          </div>
        </section>

        <!-- Test Connection Result -->
        <div
          v-if="testResult"
          role="status"
          class="rounded-xl border border-outline-gray-2 bg-surface-white p-3.5 text-sm shadow-sm"
        >
          <div class="flex flex-wrap items-center gap-2">
            <Badge
              :label="testResult.ok ? __('Connection OK') : __('Connection Failed')"
              :theme="testResult.ok ? 'green' : 'red'"
            />
            <span v-if="testResult.http_status" class="text-xs text-ink-gray-6 tabular-nums">
              HTTP {{ testResult.http_status }}
            </span>
          </div>
          <p v-if="testResult.error_message" class="mt-1.5 text-xs text-ink-red-3">
            {{ testResult.error_message }}
          </p>
          <p v-else-if="testResult.response_body" class="mt-1.5 break-all text-xs text-ink-gray-6">
            {{ testResult.response_body }}
          </p>
        </div>

        <div class="flex flex-wrap items-center justify-end gap-2.5 pt-1">
          <Button
            type="button"
            variant="subtle"
            class="h-9 touch-manipulation"
            :label="__('Test Connection')"
            :loading="testing"
            :disabled="busy"
            @click="runTestConnection"
          />
          <Button
            type="submit"
            variant="solid"
            class="h-9 touch-manipulation"
            :label="__('Save')"
            :loading="saving"
            :disabled="busy"
          />
        </div>
      </form>

      <!-- Tab 2: Delivery Logs -->
      <section v-else class="min-w-0 space-y-3 rounded-xl border border-outline-gray-2 bg-surface-white p-4 shadow-sm sm:p-5">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 class="text-base font-medium text-ink-gray-9">{{ __('Recent deliveries (last 20)') }}</h2>
            <p class="text-xs text-ink-gray-6">
              {{ __('Failed deliveries can be retried without modifying Lead records. Click a row to inspect details.') }}
            </p>
          </div>
          <Button
            variant="subtle"
            class="h-9 touch-manipulation"
            :label="__('Refresh')"
            :loading="loadingLogs"
            :disabled="busy"
            @click="loadLogs"
          />
        </div>

        <ErrorMessage v-if="logsError" :message="logsError" />
        <p v-else-if="!logs.length" class="py-4 text-sm text-ink-gray-6">
          {{ __('No webhook deliveries recorded yet.') }}
        </p>

        <div v-else class="overflow-x-auto">
          <table class="w-full min-w-[680px] text-left text-sm">
            <thead class="border-b border-outline-gray-2 text-xs text-ink-gray-6">
              <tr>
                <th class="w-8 p-2" :aria-label="__('Expand')" />
                <th class="p-2">{{ __('Lead') }}</th>
                <th class="p-2">{{ __('Event') }}</th>
                <th class="p-2">{{ __('Status') }}</th>
                <th class="p-2 text-right">{{ __('HTTP') }}</th>
                <th class="p-2 text-right">{{ __('Retries') }}</th>
                <th class="p-2">{{ __('Time') }}</th>
                <th class="p-2 text-right">{{ __('Action') }}</th>
              </tr>
            </thead>
            <tbody>
              <template v-for="row in logs" :key="row.name">
                <tr
                  class="cursor-pointer border-b border-outline-gray-1 transition-colors duration-100 hover:bg-surface-gray-1/60"
                  @click="toggleExpandLog(row.name)"
                >
                  <td class="p-2 text-ink-gray-5">
                    <button
                      type="button"
                      class="flex size-6 items-center justify-center rounded hover:bg-surface-gray-2"
                      :aria-expanded="expandedLogName === row.name"
                      :aria-label="__('Toggle log details')"
                      @click.stop="toggleExpandLog(row.name)"
                    >
                      <FeatherIcon
                        name="chevron-right"
                        class="size-4 transition-transform duration-150 ease-[cubic-bezier(0.23,1,0.32,1)]"
                        :class="expandedLogName === row.name ? 'rotate-90' : ''"
                      />
                    </button>
                  </td>
                  <td class="p-2" @click.stop>
                    <RouterLink
                      v-if="row.lead_name"
                      :to="{ name: 'LeadDetail', params: { leadId: row.lead_name } }"
                      class="block font-medium text-[#1D4ED8] hover:underline"
                    >
                      {{ leadLabels[row.lead_name] || row.lead_name }}
                    </RouterLink>
                    <span v-if="row.lead_name && leadLabels[row.lead_name] && leadLabels[row.lead_name] !== row.lead_name" class="block text-[11px] text-ink-gray-5">
                      {{ row.lead_name }}
                    </span>
                    <span v-else-if="!row.lead_name">—</span>
                  </td>
                  <td class="p-2 text-ink-gray-8">{{ row.event || '—' }}</td>
                  <td class="p-2">
                    <Badge
                      :label="__(row.status)"
                      :theme="row.status === 'Success' ? 'green' : row.status === 'Failed' ? 'red' : 'gray'"
                    />
                  </td>
                  <td class="p-2 text-right tabular-nums text-ink-gray-8">{{ row.http_status || '—' }}</td>
                  <td class="p-2 text-right tabular-nums text-ink-gray-8">{{ row.retry_count ?? 0 }}</td>
                  <td class="p-2 text-xs text-ink-gray-6" :title="row.creation">
                    {{ formatRelativeTime(row.creation) }}
                  </td>
                  <td class="p-2 text-right" @click.stop>
                    <Button
                      v-if="row.can_retry"
                      size="sm"
                      variant="subtle"
                      class="touch-manipulation"
                      :label="__('Retry')"
                      :loading="retrying === row.name"
                      :disabled="busy"
                      @click="retry(row.name)"
                    />
                  </td>
                </tr>
                <tr v-if="expandedLogName === row.name" class="border-b border-outline-gray-2 bg-surface-gray-1/70">
                  <td colspan="8" class="p-3">
                    <div class="grid gap-2 text-xs sm:grid-cols-2">
                      <div>
                        <span class="font-medium text-ink-gray-7">{{ __('HTTP Status') }}: </span>
                        <span class="tabular-nums text-ink-gray-9">{{ row.http_status || '—' }}</span>
                      </div>
                      <div>
                        <span class="font-medium text-ink-gray-7">{{ __('Timestamp') }}: </span>
                        <span class="tabular-nums text-ink-gray-9">{{ row.creation || '—' }}</span>
                      </div>
                      <div class="sm:col-span-2">
                        <span class="font-medium text-ink-gray-7">{{ __('Response') }}: </span>
                        <span class="break-all text-ink-gray-9">{{ row.response_body || '—' }}</span>
                      </div>
                      <div v-if="row.error_message || (row.notification_state === 'Claimed' && row.status === 'Failed')" class="sm:col-span-2">
                        <span class="font-medium text-ink-red-3">{{ __('Error') }}: </span>
                        <span class="break-all text-ink-red-3">
                          {{
                            row.notification_state === 'Claimed' && row.status === 'Failed'
                              ? __('Check Telegram delivery before retrying.')
                              : row.error_message
                          }}
                        </span>
                      </div>
                    </div>
                  </td>
                </tr>
              </template>
            </tbody>
          </table>
        </div>
      </section>
    </template>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { Badge, Button, ErrorMessage, FeatherIcon, TextInput, call } from 'frappe-ui'
import RecordLoadError from '@/components/RecordLoadError.vue'
import Autocomplete from '@/components/frappe-ui/Autocomplete.vue'
import { n8nProviderStatus } from '@/utils/integrations'
import { globalStore } from '@/stores/global'

const settings = ref(null)
const logs = ref([])
const activeTab = ref('config')
const expandedLogName = ref('')
const loading = ref(true)
const loadingLogs = ref(false)
const saving = ref(false)
const testing = ref(false)
const retrying = ref('')
const loadError = ref(null)
const formError = ref('')
const logsError = ref('')
const saveMessage = ref('')
const testResult = ref(null)

const showAuthSecret = ref(false)
const form = reactive({
  enabled: false,
  webhookUrl: '',
  workflowUrl: '',
  authMode: 'HMAC-SHA256',
  authHeaderName: 'X-DoubleT-Secret',
  authSecret: '',
  triggerOnLeadCreate: true,
  triggerOnLeadUpdate: false,
  warmThreshold: 40,
  hotThreshold: 70,
  warmSlaHours: 24,
  hotSlaHours: 4,
  enableAiCopilot: true,
  enableTelegramAlert: false,
})
let savedSnapshot = ''

function formSnapshot() {
  return JSON.stringify({ ...form, authSecret: '' })
}

const isDirty = () => Boolean(form.authSecret) || formSnapshot() !== savedSnapshot

const busy = computed(
  () => saving.value || testing.value || loadingLogs.value || Boolean(retrying.value)
)

const normalizedWorkflowUrl = computed(() => (form.workflowUrl || '').trim())
const isValidWorkflowUrl = computed(() => {
  if (!normalizedWorkflowUrl.value) return false
  try {
    const parsed = new URL(normalizedWorkflowUrl.value)
    return (parsed.protocol === 'http:' || parsed.protocol === 'https:') && Boolean(parsed.hostname)
  } catch {
    return false
  }
})

const scoreBands = computed(() => {
  const warmRaw = Number(form.warmThreshold)
  const hotRaw = Number(form.hotThreshold)
  const warm = Number.isFinite(warmRaw) ? Math.min(Math.max(Math.round(warmRaw), 0), 99) : 40
  const hot = Number.isFinite(hotRaw) ? Math.min(Math.max(Math.round(hotRaw), warm + 1), 100) : 70
  const coldPct = warm
  const warmPct = Math.max(0, hot - warm)
  const hotPct = Math.max(0, 100 - hot)
  return {
    warm,
    hot,
    coldEnd: Math.max(0, warm - 1),
    warmEnd: Math.max(warm, hot - 1),
    coldPct,
    warmPct,
    hotPct,
  }
})

const pipelineSteps = computed(() => {
  const webhookOn = Boolean(form.enabled)
  return [
    {
      key: 'event',
      title: __('Lead Event (HMAC)'),
      detail: webhookOn ? (form.authMode === 'HMAC-SHA256' ? 'HMAC-SHA256' : __('Header auth')) : __('Disabled'),
      active: webhookOn,
    },
    {
      key: 'scoring',
      title: __('Scoring (Warm/Hot)'),
      detail: __('{0} / {1} pts', [scoreBands.value.warm, scoreBands.value.hot]),
      active: webhookOn,
    },
    {
      key: 'ai',
      title: 'AI Copilot',
      detail: form.enableAiCopilot ? __('Draft reply & action') : __('Skipped'),
      active: webhookOn && Boolean(form.enableAiCopilot),
    },
    {
      key: 'action',
      title: __('Draft Task / Alert'),
      detail: form.enableTelegramAlert ? __('CRM Task + Telegram') : __('CRM Task only'),
      active: webhookOn,
    },
  ]
})

function toggleExpandLog(name) {
  expandedLogName.value = expandedLogName.value === name ? '' : name
}

function formatRelativeTime(value) {
  if (!value) return '—'
  const iso = String(value).includes('T') ? String(value) : String(value).replace(' ', 'T')
  const timestamp = Date.parse(iso)
  if (!Number.isFinite(timestamp)) return value
  const diffSec = Math.round((Date.now() - timestamp) / 1000)
  if (diffSec < 60) return __('Just now')
  const diffMin = Math.round(diffSec / 60)
  if (diffMin < 60) return `${diffMin}m ago`
  const diffHr = Math.round(diffMin / 60)
  if (diffHr < 24) return `${diffHr}h ago`
  const diffDay = Math.round(diffHr / 24)
  return `${diffDay}d ago`
}

function applySettings(data) {
  settings.value = data || null
  form.enabled = Boolean(data?.enabled)
  form.webhookUrl = data?.webhook_url || ''
  form.workflowUrl = data?.workflow_url || ''
  form.authMode = data?.auth_secret_configured ? data.auth_mode || 'Header' : 'HMAC-SHA256'
  form.authHeaderName = data?.auth_header_name || 'X-DoubleT-Secret'
  form.authSecret = ''
  form.triggerOnLeadCreate = data?.trigger_on_lead_create ?? true
  form.triggerOnLeadUpdate = Boolean(data?.trigger_on_lead_update)
  form.warmThreshold = data?.warm_threshold ?? 40
  form.hotThreshold = data?.hot_threshold ?? 70
  form.warmSlaHours = data?.warm_sla_hours ?? 24
  form.hotSlaHours = data?.hot_sla_hours ?? 4
  form.enableAiCopilot = data?.enable_ai_copilot ?? true
  form.enableTelegramAlert = Boolean(data?.enable_telegram_alert)
  savedSnapshot = formSnapshot()
}

const leadLabels = ref({})
const authModeOptions = computed(() => [
  { value: 'Header', label: __('Shared secret header') },
  { value: 'HMAC-SHA256', label: __('Signed request (HMAC-SHA256)') },
])
const authModeOption = computed(() =>
  authModeOptions.value.find((o) => o.value === form.authMode) || authModeOptions.value[1],
)

async function loadLeadLabels(rows) {
  const ids = [...new Set((rows || []).map((r) => r.lead_name).filter(Boolean))]
  const missing = ids.filter((id) => !leadLabels.value[id])
  if (!missing.length) return
  try {
    const res = await call('frappe.client.get_list', {
      doctype: 'DoubleT Lead',
      fields: ['name', 'first_name', 'last_name', 'company_name'],
      filters: { name: ['in', missing] },
      limit_page_length: missing.length,
    })
    for (const row of res || []) {
      const display = [row.first_name, row.last_name].filter(Boolean).join(' ') || row.company_name || row.name
      leadLabels.value[row.name] = display
    }
  } catch { /* fallback to ID silently */ }
}

function openInN8n() {
  if (isValidWorkflowUrl.value) {
    window.open(normalizedWorkflowUrl.value, '_blank', 'noopener,noreferrer')
    return
  }
  activeTab.value = 'config'
  formError.value = __('Chưa có đường dẫn n8n Workflow hợp lệ (http:// hoặc https://). Vui lòng nhập bên dưới rồi bấm Lưu trước khi mở.')
}

async function loadLogs({ silent = false } = {}) {
  if (!silent) loadingLogs.value = true
  logsError.value = ''
  try {
    logs.value = (await call('doublet_crm.api.n8n.get_logs', { limit: 20 })) || []
    void loadLeadLabels(logs.value)
  } catch (error) {
    logsError.value = error?.message || 'Unable to load n8n logs.'
  } finally {
    loadingLogs.value = false
  }
}

async function loadPage() {
  loading.value = true
  loadError.value = null
  try {
    const [config, recentLogs] = await Promise.all([
      call('doublet_crm.api.n8n.get_settings'),
      call('doublet_crm.api.n8n.get_logs', { limit: 20 }),
    ])
    applySettings(config)
    logs.value = recentLogs || []
    void loadLeadLabels(logs.value)
  } catch (error) {
    loadError.value = error
  } finally {
    loading.value = false
  }
}

async function save() {
  return persistSettings()
}

async function persistSettings() {
  saving.value = true
  formError.value = ''
  saveMessage.value = ''
  try {
    const updated = await call('doublet_crm.api.n8n.save_settings', {
      enabled: form.enabled ? 1 : 0,
      webhook_url: form.webhookUrl,
      workflow_url: form.workflowUrl,
      auth_mode: form.authMode,
      auth_header_name: form.authHeaderName,
      auth_secret: form.authSecret,
      trigger_on_lead_create: form.triggerOnLeadCreate ? 1 : 0,
      trigger_on_lead_update: form.triggerOnLeadUpdate ? 1 : 0,
      warm_threshold: form.warmThreshold,
      hot_threshold: form.hotThreshold,
      warm_sla_hours: form.warmSlaHours,
      hot_sla_hours: form.hotSlaHours,
      enable_ai_copilot: form.enableAiCopilot ? 1 : 0,
      enable_telegram_alert: form.enableTelegramAlert ? 1 : 0,
    })
    applySettings(updated)
    saveMessage.value = __('n8n settings saved.')
    return true
  } catch (error) {
    formError.value = error?.message || 'Unable to save n8n settings.'
    return false
  } finally {
    form.authSecret = ''
    saving.value = false
  }
}

async function runTestConnection() {
  formError.value = ''
  testResult.value = null
  if (isDirty() && !(await persistSettings())) return
  testing.value = true
  try {
    testResult.value = await call('doublet_crm.api.n8n.test_connection')
  } catch (error) {
    formError.value = error?.message || 'Test connection failed.'
  } finally {
    testing.value = false
  }
}

async function retry(logName) {
  retrying.value = logName
  logsError.value = ''
  try {
    const updated = await call('doublet_crm.api.n8n.retry_log', { log_name: logName })
    const idx = logs.value.findIndex((row) => row.name === logName)
    if (idx !== -1 && updated) {
      logs.value[idx] = updated
    } else {
      await loadLogs()
    }
    pollDelivery(logName)
  } catch (error) {
    logsError.value = error?.message || 'Retry failed.'
  } finally {
    retrying.value = ''
  }
}

let refreshTimer
let pollTimer
let disposed = false
const DELIVERY_EVENT = 'doublet_n8n_delivery_updated'
const POLL_MS = 9000
const { $socket } = globalStore()

function onDeliveryUpdated() {
  if (!disposed) loadLogs({ silent: true })
}

function pollDelivery(logName, remaining = 12) {
  window.clearTimeout(refreshTimer)
  const status = logs.value.find((row) => row.name === logName)?.status
  if (disposed || !remaining || !['Queued', 'Sending'].includes(status)) return
  refreshTimer = window.setTimeout(async () => {
    await loadLogs()
    pollDelivery(logName, remaining - 1)
  }, 1000)
}

onMounted(() => {
  loadPage()
  $socket?.on(DELIVERY_EVENT, onDeliveryUpdated)
  pollTimer = window.setInterval(() => {
    if (!document.hidden && !busy.value) loadLogs({ silent: true })
  }, POLL_MS)
})
onBeforeUnmount(() => {
  disposed = true
  window.clearTimeout(refreshTimer)
  window.clearInterval(pollTimer)
  $socket?.off(DELIVERY_EVENT, onDeliveryUpdated)
})
</script>
