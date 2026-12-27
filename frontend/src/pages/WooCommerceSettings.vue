<template>
  <RecordLoadError v-if="loadError" :error="loadError" entity="WooCommerce integration" list-route="Integrations" @retry="loadPage" />
  <div v-else class="mx-auto flex w-full min-w-0 max-w-6xl flex-col gap-5 p-4 sm:p-6">
    <header class="flex flex-col gap-3">
      <RouterLink
        :to="{ name: 'Integrations' }"
        class="inline-flex h-8 w-fit items-center gap-1.5 rounded-lg border border-outline-gray-2 bg-surface-white px-2.5 text-sm font-medium text-[#1D4ED8] shadow-sm transition hover:border-[var(--dt-royal)] hover:bg-blue-50/50"
      >
        <FeatherIcon name="arrow-left" class="size-4" aria-hidden="true" />
        <span>{{ __('Back to Integrations') }}</span>
      </RouterLink>
      <div class="flex items-start gap-3">
        <div class="flex size-10 shrink-0 items-center justify-center rounded-lg border border-purple-200 bg-purple-50 text-purple-600" aria-hidden="true">
          <FeatherIcon name="shopping-bag" class="size-5" />
        </div>
        <div class="min-w-0">
          <h1 class="text-xl font-semibold text-ink-gray-9">{{ __('WooCommerce Integration') }}</h1>
          <p class="mt-1 text-sm text-ink-gray-6">{{ __('Optional store connections. CRM remains available when connections are disabled.') }}</p>
        </div>
      </div>
    </header>
    <p v-if="loading" role="status" class="rounded-xl border border-outline-gray-2 bg-surface-white p-6 text-sm text-ink-gray-6">{{ __('Loading connections…') }}</p>
    <template v-else>
      <ErrorMessage v-if="formError && !wizardOpen && activeTab !== 'settings'" :message="formError" />
      <Button v-if="!selectedName && !wizardOpen" class="w-fit h-9 touch-manipulation" :label="__('Resume setup')" @click="wizardOpen = true" />
      <section v-if="connections.length" class="min-w-0 rounded-xl border border-outline-gray-2 bg-surface-white p-4 shadow-sm">
        <div class="flex flex-wrap items-end justify-between gap-3">
          <label class="flex min-w-[180px] flex-1 flex-col gap-1.5 text-sm">
            <span class="font-medium text-ink-gray-8">{{ __('Connection') }}</span>
            <select :value="selectedName" :disabled="busy || wizardOpen" class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-surface-gray-2 py-1.5 text-sm leading-normal text-ink-gray-9" @change="selectConnection(connections.find(item => item.name === $event.target.value))">
              <option value="" disabled>{{ __('Select connection') }}</option>
              <option v-for="connection in connections" :key="connection.name" :value="connection.name">{{ connection.connection_name }} · {{ connection.store_url }}</option>
            </select>
          </label>
          <Button class="h-9 shrink-0 touch-manipulation" :label="__('New connection')" icon-left="plus" :disabled="busy" @click="startNew" />
        </div>
        <div v-if="selected" class="mt-3 flex flex-wrap items-center gap-3">
          <h2 class="font-medium text-ink-gray-9">{{ selected.connection_name }}</h2>
          <Badge :label="__(wooCommerceConnectionStatus(selected).label)" :theme="wooCommerceConnectionStatus(selected).theme" />
          <span class="break-all text-sm text-ink-gray-6">{{ selected.store_url }}</span>
        </div>
      </section>
      <nav
        v-if="selectedName && !wizardOpen"
        role="tablist"
        :aria-label="__('Integration sections')"
        class="flex flex-wrap gap-1 border-b border-outline-gray-2"
      >
        <button
          v-for="tab in tabs"
          :key="tab.key"
          type="button"
          role="tab"
          :aria-selected="activeTab === tab.key"
          :aria-current="activeTab === tab.key ? 'page' : undefined"
          :disabled="busy"
          class="inline-flex min-h-[40px] touch-manipulation select-none items-center gap-2 border-b-2 px-3 py-2 text-sm font-medium transition-colors duration-150 disabled:opacity-50"
          :class="
            activeTab === tab.key
              ? 'border-ink-gray-9 text-ink-gray-9'
              : 'border-transparent text-ink-gray-6 hover:text-ink-gray-9'
          "
          @click="setTab(tab.key)"
        >
          <span>{{ __(tab.label) }}</span>
        </button>
      </nav>
      <section v-if="selected && activeTab === 'overview' && !wizardOpen" class="space-y-4 rounded-lg border border-outline-gray-2 bg-surface-white p-4">
        <h2 class="font-medium">{{ __('Overview') }}</h2>
        <div class="grid gap-4 sm:grid-cols-2">
          <div class="rounded border border-outline-gray-2 p-3">
            <h3 class="font-medium">{{ __('REST catalog') }}</h3>
            <p class="mt-2 text-sm">{{ __(selected.rest_probe_status) }}</p>
            <p v-if="selected.rest_probe_at" class="text-xs text-ink-gray-6">{{ formatDisplayDateTime(selected.rest_probe_at) }}</p>
            <ErrorMessage v-if="selected.rest_probe_error" :message="selected.rest_probe_error" />
            <Button class="mt-3" :label="__('Check REST connection')" :loading="probing" :disabled="busy || !selected.rest_credentials_configured" @click="probeRest" />
          </div>
          <div class="rounded border border-outline-gray-2 p-3">
            <h3 class="font-medium">{{ __('Webhook delivery') }}</h3>
            <p class="mt-2 text-sm">{{ __(wooCommerceConnectionStatus(selected).label) }}</p>
            <p v-if="selected.webhook_verified_at" class="text-xs text-ink-gray-6">{{ __('Verified business delivery') }}: {{ formatDisplayDateTime(selected.webhook_verified_at) }}</p>
            <p v-if="selected.last_delivery_at" class="mt-2 text-xs">{{ __('Last delivery') }}: {{ formatDisplayDateTime(selected.last_delivery_at) }} · {{ __(selected.last_delivery_status || '') }}</p>
            <p v-if="selected.last_delivery_error" class="mt-2 text-sm text-ink-gray-7">{{ selected.last_delivery_error }}</p>
            <p class="mt-2 text-xs text-ink-gray-6">{{ __('REST checks, activation pings and Retry do not verify webhook delivery. Business review errors are shown separately.') }}</p>
          </div>
        </div>
        <div class="flex flex-wrap gap-2"><Button :label="__('Open catalog')" @click="setTab('catalog')" /><Button :label="__('Open delivery logs')" @click="setTab('logs')" /><Button :label="__('Edit settings')" @click="setTab('settings')" /></div>
      </section>

      <section v-if="wizardOpen || (selectedName && activeTab === 'settings')" class="rounded-xl border border-outline-gray-2 bg-surface-white p-4 shadow-sm sm:p-5">
        <div class="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 class="text-base font-medium text-ink-gray-9">{{ wizardOpen ? __('Set up WooCommerce') : __('Connection settings') }}</h2>
          <Button v-if="wizardOpen && connections.length" class="h-9 touch-manipulation" :label="__('Close setup')" :disabled="busy" @click="wizardOpen = false" />
        </div>
        <ol v-if="wizardOpen" class="mb-5 grid grid-cols-1 gap-2 sm:grid-cols-3 sm:gap-3" :aria-label="__('Setup progress')">
          <li
            v-for="(label, index) in wizardLabels"
            :key="label"
            class="flex items-center gap-2.5 rounded-lg border px-3 py-2 text-sm transition-colors duration-150"
            :class="
              wizardStep > index + 1
                ? 'border-emerald-200 bg-emerald-50/60 text-emerald-900'
                : wizardStep === index + 1
                  ? 'border-ink-gray-9 bg-surface-gray-1 font-medium text-ink-gray-9'
                  : 'border-outline-gray-2 bg-surface-white text-ink-gray-5'
            "
          >
            <span
              class="flex size-6 shrink-0 items-center justify-center rounded-full text-xs font-semibold tabular-nums"
              :class="
                wizardStep > index + 1
                  ? 'bg-emerald-600 text-white'
                  : wizardStep === index + 1
                    ? 'bg-ink-gray-9 text-white'
                    : 'bg-surface-gray-2 text-ink-gray-6'
              "
            >
              <FeatherIcon v-if="wizardStep > index + 1" name="check" class="size-3.5" aria-hidden="true" />
              <span v-else>{{ index + 1 }}</span>
            </span>
            <span class="min-w-0 truncate">{{ __(label) }}</span>
          </li>
        </ol>
        <form class="space-y-4" @submit.prevent="wizardOpen ? continueWizard() : save()">
          <ErrorMessage v-if="formError" :message="formError" />
          <div v-show="!wizardOpen || wizardStep === 1" class="space-y-4">
            <h3 class="font-medium text-ink-gray-9">{{ __('Store and REST access') }}</h3>
            <div class="grid gap-4 sm:grid-cols-2">
              <label class="flex flex-col gap-1.5 text-sm">
                <span class="font-medium text-ink-gray-8">{{ __('Store URL') }} *</span>
                <TextInput v-model="form.storeUrl" type="url" class="h-9" placeholder="https://shop.example.com" :disabled="busy || Boolean(selectedName)" @change="suggestName" />
              </label>
              <label class="flex flex-col gap-1.5 text-sm">
                <span class="font-medium text-ink-gray-8">{{ __('Connection name') }} *</span>
                <TextInput v-model="form.connectionName" class="h-9" placeholder="shop.example.com" :disabled="busy" />
              </label>
              <div class="flex min-w-0 flex-col gap-1.5 text-sm">
                <label for="woo-rest-consumer-key" class="font-medium text-ink-gray-8">{{ selected?.rest_credentials_configured ? __('Replace REST consumer key (optional)') : __('REST consumer key (optional)') }}</label>
                <div class="relative flex items-center">
                  <TextInput id="woo-rest-consumer-key" v-model="form.restConsumerKey" :type="showRestKey ? 'text' : 'password'" class="h-9 w-full pr-10" autocomplete="new-password" :disabled="busy" />
                  <button
                    type="button"
                    class="absolute right-1.5 flex size-7 touch-manipulation items-center justify-center rounded text-ink-gray-6 hover:bg-surface-gray-2 hover:text-ink-gray-9 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ink-gray-9 disabled:pointer-events-none disabled:opacity-50"
                    :aria-label="showRestKey ? __('Hide REST consumer key') : __('Show REST consumer key')"
                    :title="showRestKey ? __('Hide REST consumer key') : __('Show REST consumer key')"
                    :aria-pressed="showRestKey"
                    :disabled="busy"
                    @click="showRestKey = !showRestKey"
                  >
                    <FeatherIcon :name="showRestKey ? 'eye-off' : 'eye'" class="size-4" aria-hidden="true" />
                  </button>
                </div>
              </div>
              <div class="flex min-w-0 flex-col gap-1.5 text-sm">
                <label for="woo-rest-consumer-secret" class="font-medium text-ink-gray-8">{{ selected?.rest_credentials_configured ? __('Replace REST consumer secret (optional)') : __('REST consumer secret (optional)') }}</label>
                <div class="relative flex items-center">
                  <TextInput id="woo-rest-consumer-secret" v-model="form.restConsumerSecret" :type="showRestSecret ? 'text' : 'password'" class="h-9 w-full pr-10" autocomplete="new-password" :disabled="busy" />
                  <button
                    type="button"
                    class="absolute right-1.5 flex size-7 touch-manipulation items-center justify-center rounded text-ink-gray-6 hover:bg-surface-gray-2 hover:text-ink-gray-9 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ink-gray-9 disabled:pointer-events-none disabled:opacity-50"
                    :aria-label="showRestSecret ? __('Hide REST consumer secret') : __('Show REST consumer secret')"
                    :title="showRestSecret ? __('Hide REST consumer secret') : __('Show REST consumer secret')"
                    :aria-pressed="showRestSecret"
                    :disabled="busy"
                    @click="showRestSecret = !showRestSecret"
                  >
                    <FeatherIcon :name="showRestSecret ? 'eye-off' : 'eye'" class="size-4" aria-hidden="true" />
                  </button>
                </div>
              </div>
            </div>
            <p class="text-xs text-ink-gray-6">{{ __('WooCommerce → Settings → Advanced → REST API → Add key: use Read for catalog import, or Read/Write to also push CRM prices back to WooCommerce. Leave both blank for webhook-only orders. Saved credentials are never returned.') }}</p>
            <Button v-if="selectedName" type="button" class="h-9 touch-manipulation" :label="__('Check REST connection')" :loading="probing" :disabled="busy || !selected?.rest_credentials_configured" @click="probeRest" />
            <p v-if="selected" class="text-sm">{{ __('REST') }}: {{ __(selected.rest_probe_status) }} <span v-if="selected.rest_probe_at">· {{ formatDisplayDateTime(selected.rest_probe_at) }}</span></p>
          </div>
          <div v-show="!wizardOpen || wizardStep === 2" class="space-y-3">
            <h3 class="font-medium">{{ __('Set up two webhooks') }}</h3>
            <p class="text-sm text-ink-gray-7">{{ __('In WooCommerce → Settings → Advanced → Webhooks, create two Active webhooks: Order created and Order updated. Use API version 3, the same Delivery URL and secret for both. A Read key cannot create webhooks; complete this step manually.') }}</p>
            <div v-if="selected?.webhook_url" class="rounded bg-surface-gray-1 p-3 text-sm"><strong>{{ __('Webhook URL') }}</strong><code class="my-2 block break-all text-xs">{{ selected.webhook_url }}</code><Button type="button" :label="__('Copy URL')" @click="copyText(selected.webhook_url)" /></div>
            <p v-else class="text-sm text-ink-gray-7">{{ __('Configure a public CRM Delivery Base URL in Advanced. Container hostnames and request Host headers are not used as defaults.') }}</p>
            <div v-if="oneTimeSecret" class="rounded border border-outline-gray-3 p-3"><strong class="text-sm">{{ __('Copy this new secret now. It is shown only in this setup session.') }}</strong><code class="my-2 block break-all text-xs">{{ oneTimeSecret }}</code><Button type="button" :label="__('Copy secret')" @click="copyText(oneTimeSecret)" /></div>
            <p v-else class="text-xs text-ink-gray-6">{{ __('Saved secrets stay masked. Reopening setup does not generate or reset a secret.') }}</p>
          </div>
          <div v-show="!wizardOpen || wizardStep === 3" class="space-y-3">
            <h3 class="font-medium">{{ __('Ownership and activation') }}</h3>
            <p class="text-sm text-ink-gray-7">{{ __('Confirm an active execution account with WooCommerce Integration plus Sales User or Sales Manager. Contact ownership or sharing must grant that account access. No roles or record permissions are granted automatically.') }}</p>
            <p class="text-sm text-ink-gray-8">
              <span class="font-medium">{{ __('Execution user') }}:</span> {{ resolveUserLabel(form.executionUser, defaults.execution_users) || __('Choose in Advanced') }}<br />
              <span class="font-medium">{{ __('Default CRM owner') }}:</span> {{ resolveUserLabel(form.defaultOwner, defaults.owners) || __('Choose in Advanced') }}
            </p>
            <label class="flex items-center gap-2 text-sm"><input v-model="form.enabled" type="checkbox" :disabled="busy" />{{ __('Enable this connection') }}</label>
            <p class="text-xs text-ink-gray-6">{{ __('Enabling is optional. Webhook verification awaits a fresh signed successful business delivery. A category is required only when creating catalog Products.') }}</p>
          </div>
          <div class="rounded-lg border border-outline-gray-2 bg-surface-gray-1/40">
            <button
              type="button"
              :aria-expanded="advancedOpen"
              class="flex w-full touch-manipulation select-none items-center justify-between gap-2 px-3.5 py-2.5 text-left text-sm font-medium text-ink-gray-9 hover:bg-surface-gray-1/70"
              @click="advancedOpen = !advancedOpen"
            >
              <span>{{ __('Advanced settings') }}</span>
              <FeatherIcon
                name="chevron-down"
                class="size-4 text-ink-gray-6 transition-transform duration-200 ease-[cubic-bezier(0.23,1,0.32,1)]"
                :class="advancedOpen ? 'rotate-180' : ''"
                aria-hidden="true"
              />
            </button>
            <div
              class="grid transition-[grid-template-rows] duration-200 ease-[cubic-bezier(0.23,1,0.32,1)]"
              :class="advancedOpen ? 'grid-rows-[1fr]' : 'grid-rows-[0fr]'"
            >
              <div class="overflow-visible">
                <div class="grid items-start gap-4 border-t border-outline-gray-2 p-3.5 sm:grid-cols-2">
                  <label class="flex min-w-0 flex-col gap-1.5 text-sm">
                    <span class="font-medium text-ink-gray-8">{{ __('Webhook delivery base URL') }}</span>
                    <TextInput v-model="form.deliveryBaseUrl" type="url" class="h-9" placeholder="https://crm.example.com" :disabled="busy" />
                  </label>
                  <label class="flex min-w-0 flex-col gap-1.5 text-sm">
                    <span class="font-medium text-ink-gray-8">{{ __('REST transport base URL') }}</span>
                    <TextInput v-model="form.restBaseUrl" type="url" class="h-9" :disabled="busy" />
                    <span class="text-xs text-ink-gray-6">{{ __('Optional approved origin for QA networking. Leave blank to use Store URL. Media uses only the store upload path on this origin.') }}</span>
                  </label>
                  <div class="flex min-w-0 flex-col gap-1.5 text-sm">
                    <span class="font-medium text-ink-gray-8">{{ __('Integration execution user') }}</span>
                    <UserPicker
                      v-model="form.executionUser"
                      :options="(defaults.execution_users || []).map(row => ({ value: row.name, label: row.label }))"
                      :placeholder="__('Select eligible account')"
                      :disabled="busy"
                    />
                  </div>
                  <div class="flex min-w-0 flex-col gap-1.5 text-sm">
                    <span class="font-medium text-ink-gray-8">{{ __('Default CRM owner') }}</span>
                    <UserPicker
                      v-model="form.defaultOwner"
                      :options="(defaults.owners || []).map(row => ({ value: row.name, label: row.label }))"
                      :placeholder="__('Select owner')"
                      :disabled="busy"
                    />
                  </div>
                  <div class="flex min-w-0 flex-col gap-1.5 text-sm">
                    <span class="font-medium text-ink-gray-8">{{ __('Catalog default category') }}</span>
                    <Autocomplete
                      :model-value="selectedCategoryOption"
                      :options="categoryOptions"
                      size="sm"
                      :placeholder="__('Select category when creating Products')"
                      :disabled="busy"
                      :max-options="100"
                      @update:model-value="val => { form.catalogDefaultCategory = val?.value || '' }"
                    />
                  </div>
                  <label v-if="!wizardOpen" class="flex min-w-0 flex-col gap-1.5 text-sm">
                    <span class="font-medium text-ink-gray-8">{{ __('Replace webhook secret (optional)') }}</span>
                    <div class="relative">
                      <TextInput
                        v-model="form.webhookSecret"
                        :type="showWebhookSecret ? 'text' : 'password'"
                        class="h-9 pr-10"
                        autocomplete="new-password"
                        :disabled="busy"
                      />
                      <button
                        type="button"
                        class="absolute inset-y-0 right-0 flex w-9 items-center justify-center rounded-r-md text-ink-gray-6 hover:text-[var(--dt-royal)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--dt-royal)] disabled:opacity-50"
                        :aria-label="showWebhookSecret ? __('Hide secret') : __('Show secret')"
                        :title="showWebhookSecret ? __('Hide secret') : __('Show secret')"
                        :aria-pressed="showWebhookSecret"
                        :disabled="busy"
                        @click="showWebhookSecret = !showWebhookSecret"
                      >
                        <FeatherIcon :name="showWebhookSecret ? 'eye-off' : 'eye'" class="size-4" />
                      </button>
                    </div>
                    <span class="text-xs text-ink-gray-6">{{ __('Blank preserves the secret. Replacement resets verification and requires updating both Woo webhooks.') }}</span>
                  </label>
                </div>
              </div>
            </div>
          </div>
          <div class="flex flex-wrap justify-end gap-2 border-t border-outline-gray-2 pt-3">
            <Button v-if="wizardOpen && wizardStep > 1" type="button" :label="__('Back')" :disabled="busy" @click="wizardStep--" />
            <Button v-if="!wizardOpen" type="button" :label="__('Resume setup')" :disabled="busy" @click="wizardOpen = true; wizardStep = 1" />
            <Button v-if="!wizardOpen && selectedName" type="button" :label="__('Rotate secret')" :disabled="busy" @click="rotateConfirm = true" />
            <Button type="submit" variant="solid" :label="wizardOpen ? (wizardStep === 3 ? __('Finish setup') : __('Save and continue')) : __('Save settings')" :loading="saving" :disabled="busy" />
          </div>
        </form>
      </section>

      <section v-if="selectedName && activeTab === 'catalog' && !wizardOpen" class="min-w-0 space-y-3 rounded-lg border border-outline-gray-2 bg-surface-white p-4">
        <div class="flex flex-wrap items-center justify-between gap-3"><h2 class="font-medium">{{ __('Catalog') }}</h2><Button :label="__('Refresh preview')" :loading="catalogLoading" :disabled="busy || !selected?.rest_credentials_configured" @click="previewCatalog" /></div>
        <p class="text-sm text-ink-gray-6">{{ __('Preview does not sync. Existing CRM prices are preserved by default; when CRM and WooCommerce prices differ, choose per row whether to keep CRM price, pull from WooCommerce, or push CRM price to WooCommerce (requires Read/Write key). Missing SKU: edit Woo Product data and every variation, save, then refresh.') }}</p>
        <p v-if="!selected?.rest_credentials_configured" class="text-sm">{{ __('Catalog REST is not configured. Add a Read or Read/Write key in Settings; webhook orders remain available.') }}</p>
        <ErrorMessage v-if="catalogError" :message="catalogError" />
        <p v-if="catalogLoading" role="status">{{ __('Loading catalog preview…') }}</p>
        <p v-else-if="!catalogRows.length" class="text-sm text-ink-gray-6">{{ __('No preview rows. Use Refresh preview to read the store catalog.') }}</p>
        <div v-if="syncSummary" role="status" class="rounded bg-surface-gray-1 p-3 text-sm">{{ __('Created') }}: {{ syncSummary.create }} · {{ __('Linked') }}: {{ syncSummary.match }} · {{ __('Updated') }}: {{ syncSummary.update }} · {{ __('Prices pulled') }}: {{ syncPriceSummary.pricesPulled }} · {{ __('Prices pushed') }}: {{ syncPriceSummary.pricesPushed }}<span v-if="syncPriceSummary.pushFailed"> · {{ __('Push failed') }}: {{ syncPriceSummary.pushFailed }}</span> · {{ __('Image warnings') }}: {{ syncSummary.warnings }}<p v-for="item in syncWarnings" :key="item.product" class="mt-1">{{ item.product }}: {{ item.warning }}</p></div>
        <div v-if="catalogRows.length" class="overflow-x-auto"><table class="w-full min-w-[960px] text-left text-sm"><thead class="border-b border-outline-gray-2"><tr><th class="p-2">{{ __('Sync') }}</th><th class="p-2">{{ __('Product / SKU') }}</th><th class="p-2">{{ __('Type') }}</th><th class="p-2">{{ __('Action') }}</th><th class="p-2 text-right">{{ __('CRM / Woo price') }}</th><th class="p-2">{{ __('Price sync') }}</th><th class="p-2">{{ __('Image') }}</th></tr></thead><tbody><tr v-for="row in catalogRows" :key="`${row.external_product_id}:${row.external_variation_id}`" class="border-b border-outline-gray-1"><td class="p-2"><input v-model="row.selected" type="checkbox" :aria-label="__('Sync') + ' ' + row.source_name" :disabled="busy || row.action === 'review'" /></td><td class="p-2">{{ row.source_name }}<span class="block text-xs text-ink-gray-6">{{ row.source_sku || __('Missing SKU') }}</span></td><td class="p-2">{{ __(row.expected_kind) }}</td><td class="p-2">{{ __(actionLabels[row.action]) }}<p v-if="row.reason" class="max-w-xs text-xs text-ink-gray-7">{{ row.reason }}</p></td><td class="p-2 text-right tabular-nums"><label v-if="row.action === 'create' && row.source_type !== 'variable'" class="flex flex-col gap-1"><span class="text-xs">{{ __('Initial price') }} *</span><TextInput v-model="row.initial_price" type="number" min="0" step="any" :disabled="busy" :aria-invalid="Boolean(row.priceError)" /><span v-if="row.woo_price != null" class="text-xs text-ink-gray-6">Woo: {{ formatMoney(row.woo_price, row.woo_currency || 'USD') }}</span><span v-if="row.priceError" role="alert" class="max-w-xs text-xs text-ink-red-3">{{ __(row.priceError) }}</span></label><span v-else-if="row.source_type === 'variable'">—</span><div v-else class="space-y-1"><div>CRM: {{ row.crm_price == null ? '—' : formatMoney(row.crm_price, row.crm_currency) }} · Woo: {{ row.woo_price == null ? '—' : formatMoney(row.woo_price, row.woo_currency || 'USD') }}</div><Badge v-if="row.price_status" :label="__(priceStatusMeta(row.price_status).label)" :theme="priceStatusMeta(row.price_status).theme" /></div></td><td class="p-2"><div v-if="row.crm_product && row.source_type !== 'variable'" class="space-y-1"><select v-model="row.priceAction" :aria-label="__('Price action for') + ' ' + row.source_name" :disabled="busy || !row.selected" class="dt-filter-select h-9 rounded-md border border-outline-gray-2 bg-surface-gray-2 py-1 text-xs text-ink-gray-9"><option value="keep">{{ __('Keep CRM price') }}</option><option value="pull" :disabled="row.price_status !== 'crm_differs' || row.woo_price == null">{{ __('Update price from Woo') }}</option><option value="push" :disabled="row.price_status !== 'crm_differs' && row.price_status !== 'woo_missing'">{{ __('Push CRM price to Woo') }}</option></select><p v-if="row.pushStatus === 'ok'" class="text-xs text-green-700">{{ __('Pushed to Woo') }}</p><p v-else-if="row.pushError" class="max-w-xs text-xs text-ink-red-3">{{ row.pushError }}</p></div><span v-else class="text-xs text-ink-gray-6">—</span></td><td class="p-2"><img v-if="row.crm_image" :src="row.crm_image" :alt="row.source_name" class="h-10 w-10 rounded object-cover" /><span v-else class="text-xs text-ink-gray-6">{{ row.image_available ? __('Add if safe') : __('No source image') }}</span></td></tr></tbody></table></div>
        <div class="flex justify-end"><Button variant="solid" :label="__('Sync selected')" :loading="catalogApplying" :disabled="busy || !catalogRows.some(row => row.selected)" @click="applyCatalog" /></div>
      </section>

      <section v-if="selectedName && activeTab === 'logs' && !wizardOpen" class="min-w-0 space-y-3 rounded-lg border border-outline-gray-2 bg-surface-white p-4">
        <div class="flex flex-wrap items-center justify-between gap-3"><h2 class="font-medium">{{ __('Delivery Logs') }}</h2><Button :label="__('Refresh')" :loading="logsLoading" :disabled="busy" @click="loadLogs" /></div>
        <p class="text-xs text-ink-gray-6">{{ __('Protected payloads and secrets are never displayed. Filters apply on the server; pages contain up to 20 deliveries.') }}</p>
        <form class="flex flex-wrap items-end gap-3" @submit.prevent="logsStart = 0; loadLogs()">
          <label class="flex flex-col gap-1 text-sm">{{ __('Status') }}<select v-model="logFilters.status" class="dt-filter-select rounded border p-2"><option value="">{{ __('All') }}</option><option value="Success">{{ __('Success') }}</option><option value="Failed">{{ __('Failed') }}</option><option value="Needs Review">{{ __('Needs Review') }}</option></select></label>
          <label class="flex flex-col gap-1 text-sm">{{ __('Event') }}<select v-model="logFilters.topic" class="dt-filter-select rounded border p-2"><option value="">{{ __('All') }}</option><option>order.created</option><option>order.updated</option></select></label>
          <label class="flex flex-col gap-1 text-sm">{{ __('Woo order ID') }}<TextInput v-model="logFilters.external_order_id" /></label><Button type="submit" :label="__('Filter logs')" :disabled="logsLoading || busy" />
        </form>
        <ErrorMessage v-if="logsError" :message="logsError" /><p v-else-if="logsLoading" role="status">{{ __('Loading delivery logs…') }}</p><p v-else-if="!logs.length" class="text-sm">{{ __('No deliveries match these filters.') }}</p>
        <div v-else class="relative overflow-x-auto"><table class="w-full min-w-[760px] text-left text-sm"><thead class="border-b border-outline-gray-2 text-xs text-ink-gray-6"><tr><th class="p-2">{{ __('Time / Event') }}</th><th class="p-2">{{ __('Order') }}</th><th class="p-2">{{ __('Status / Result') }}</th><th class="sticky right-0 bg-surface-white p-2 text-right">{{ __('Action') }}</th></tr></thead><tbody><tr v-for="entry in logs" :key="entry.name" class="border-b border-outline-gray-1"><td class="p-2 text-xs tabular-nums whitespace-nowrap">{{ formatDisplayDateTime(entry.last_attempt_at) }}<span class="block text-ink-gray-5">{{ entry.topic }}</span></td><td class="p-2">{{ entry.external_order_id || '—' }}<RouterLink v-if="entry.order" :to="{ name: 'OrderDetail', params: { orderId: entry.order } }" class="block text-[#1D4ED8] underline">{{ entry.order }}</RouterLink></td><td class="max-w-xs break-words p-2"><Badge :label="__(entry.status)" :theme="entry.status === 'Success' ? 'green' : 'orange'" /><p class="mt-1 text-xs text-ink-gray-7">{{ entry.error_message || __('Processed') }}</p></td><td class="sticky right-0 bg-surface-white p-2 text-right"><div class="flex flex-wrap justify-end gap-2"><Button v-if="entry.can_resolve" :label="__('Resolve customer')" :disabled="busy" @click="openIdentityReview(entry.name)" /><Button v-if="entry.can_retry" :label="__('Retry')" :loading="retrying === entry.name" :disabled="busy || Boolean(retrying)" @click="retry(entry.name)" /></div></td></tr></tbody></table></div>
        <div class="flex flex-wrap justify-end gap-2"><Button :label="__('Previous page')" :disabled="logsLoading || logsStart === 0" @click="logsStart = Math.max(0, logsStart - 20); loadLogs()" /><Button :label="__('Next page')" :disabled="logsLoading || logs.length < 20" @click="logsStart += 20; loadLogs()" /></div>
        <div v-if="identityReview" class="space-y-3 rounded border border-outline-gray-2 p-4">
          <h3 class="font-medium">{{ __('Resolve customer identity') }}</h3>
          <p v-if="!identityReview.candidates.length" class="text-sm text-ink-gray-7">{{ __('No candidate is readable by both you and the execution user. A CRM manager can assign a valid Primary Owner or share the Contact, then reopen this review. Keep Separate creates a new Contact; it does not merge records.') }}</p>
          <label class="flex flex-col gap-1 text-sm">{{ __('Candidate Contact') }}<select v-model="resolutionContact" :disabled="resolving" class="dt-filter-select rounded border p-2"><option value="">{{ __('Select Contact') }}</option><option v-for="candidate in identityReview.candidates" :key="candidate.name" :value="candidate.name">{{ [candidate.first_name, candidate.last_name].filter(Boolean).join(' ') }} · {{ candidate.email }}</option></select></label>
          <label class="flex flex-col gap-1 text-sm">{{ __('Decision reason') }}<TextInput v-model="resolutionReason" :disabled="resolving" /></label><ErrorMessage v-if="resolutionError" :message="resolutionError" />
          <p class="text-xs text-ink-gray-6">{{ __('A saved decision is immutable. If Retry is denied, ask a CRM manager to repair access, then Retry before the original deadline. Changing the decision requires a separately approved audited workflow.') }}</p>
          <div class="flex flex-wrap justify-end gap-2"><Button :label="__('Cancel')" :disabled="resolving" @click="identityReview = null" /><Button :label="__('Keep separate and create Contact')" :loading="resolving" :disabled="resolving || !identityReview.can_keep_separate || !resolutionReason.trim()" @click="saveResolution('Keep Separate')" /><Button variant="solid" :label="__('Link selected Contact')" :loading="resolving" :disabled="resolving || !resolutionContact || !resolutionReason.trim()" @click="saveResolution('Link Contact')" /></div>
        </div>
      </section>
    </template>
    <Dialog v-model:open="rotateConfirm" :options="{ title: __('Rotate webhook secret?'), message: __('Verification will reset. Update both WooCommerce webhooks with the new secret before sending orders.'), actions: [{ label: __('Rotate secret'), variant: 'solid', onClick: () => { rotateConfirm = false; rotateSecret() } }] }" />
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { Badge, Button, Dialog, ErrorMessage, FeatherIcon, TextInput, call } from 'frappe-ui'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import RecordLoadError from '@/components/RecordLoadError.vue'
import Autocomplete from '@/components/frappe-ui/Autocomplete.vue'
import { message } from '@/utils/quotation'
import { formatDisplayDateTime } from '@/utils'
import { formatMoney } from '@/utils/currency'
import { wooCommerceConnectionStatus } from '@/utils/integrations'
import { usersStore } from '@/stores/users'

const { getUser } = usersStore()
function resolveUserLabel(userId, list = []) {
  if (!userId) return ''
  const u = getUser(userId)
  if (u?.full_name && u.full_name !== userId) return u.full_name
  const match = (list || []).find((row) => row.name === userId)
  if (match?.label) {
    return String(match.label).includes('(') ? String(match.label).split('(')[0].trim() : match.label
  }
  return u?.full_name || userId
}

import { WOO_TABS, wooTab, catalogPriceError, catalogSummary, catalogPriceSummary, priceStatusMeta, wizardCanContinue } from '@/utils/wooSettings'
const route = useRoute(), router = useRouter()
const tabs = WOO_TABS.map((key, i) => ({ key, label: ['Overview', 'Catalog', 'Delivery Logs', 'Settings'][i] }))
const activeTab = computed(() => wooTab(route.query.tab))
function setTab(tab) { router.replace({ query: { ...route.query, tab } }) }
const wizardLabels = ['Connect store', 'Set up webhooks', 'Finish']
const wizardOpen = ref(false), wizardStep = ref(1), advancedOpen = ref(false), rotateConfirm = ref(false), probing = ref(false)
const defaults = reactive({ delivery_base_url: '', owners: [], execution_users: [] })
const logFilters = reactive({ status: '', topic: '', external_order_id: '' }), logsStart = ref(0)
const syncSummary = ref(null), syncWarnings = ref([])
const actionLabels = { create: 'Create', match: 'Match', update: 'Update', review: 'Needs review' }
const connections = ref([])
const loading = ref(true)
const saving = ref(false)
const rotating = ref(false)
const loadError = ref('')
const formError = ref('')
const selectedName = ref('')
const oneTimeSecret = ref('')
const logs = ref([])
const logsLoading = ref(false)
const logsError = ref('')
let logsRequest = 0
const retrying = ref('')
const categories = ref([])
const categoryOptions = computed(() =>
  (categories.value || []).map((c) => ({
    value: c.name,
    label: c.category_name || c.name,
  })),
)
const selectedCategoryOption = computed(() => {
  if (!form.catalogDefaultCategory) return null
  return categoryOptions.value.find((o) => o.value === form.catalogDefaultCategory) || {
    value: form.catalogDefaultCategory,
    label: form.catalogDefaultCategory,
  }
})
const identityReview = ref(null), resolutionContact = ref(''), resolutionReason = ref(''), resolutionError = ref(''), resolving = ref(false)
const catalogRows = ref([]), catalogLoading = ref(false), catalogApplying = ref(false), catalogError = ref('')
const syncPriceSummary = ref({ pricesPulled: 0, pricesPushed: 0, pushFailed: 0 })
const form = reactive({ connectionName: '', storeUrl: '', deliveryBaseUrl: '', restBaseUrl: '', restConsumerKey: '', restConsumerSecret: '', catalogDefaultCategory: '', webhookSecret: '', defaultOwner: '', executionUser: '', enabled: false })
const showRestKey = ref(false)
const showWebhookSecret = ref(false)
const showRestSecret = ref(false)
const busy = computed(() => saving.value || rotating.value || resolving.value || catalogLoading.value || catalogApplying.value || Boolean(retrying.value) || probing.value)

const selected = computed(() => connections.value.find((item) => item.name === selectedName.value))

function resetForm() {
  form.connectionName = ''
  form.storeUrl = ''
  form.deliveryBaseUrl = defaults.delivery_base_url || ''
  form.restBaseUrl = ''
  form.restConsumerKey = ''
  form.restConsumerSecret = ''
  showRestKey.value = false
  showRestSecret.value = false
  form.catalogDefaultCategory = ''
  form.webhookSecret = ''
  form.defaultOwner = defaults.owners.length === 1 ? defaults.owners[0].name : ''
  form.executionUser = defaults.execution_users.length === 1 ? defaults.execution_users[0].name : ''
  form.enabled = false
  formError.value = ''
  oneTimeSecret.value = ''
}

function startNew() {
  selectedName.value = ''
  resetForm()
  wizardOpen.value = true; wizardStep.value = 1
  advancedOpen.value = false
}

function selectConnection(connection) {
  if (!connection) return
  selectedName.value = connection.name
  form.connectionName = connection.connection_name
  form.storeUrl = connection.store_url
  form.deliveryBaseUrl = connection.delivery_base_url || ''
  form.restBaseUrl = connection.rest_base_url || ''
  form.restConsumerKey = ''
  form.restConsumerSecret = ''
  showRestKey.value = false
  showRestSecret.value = false
  form.catalogDefaultCategory = connection.catalog_default_category || ''
  form.webhookSecret = ''
  form.defaultOwner = connection.default_owner || ''
  form.executionUser = connection.execution_user || ''
  form.enabled = Boolean(connection.enabled)
  formError.value = ''
  oneTimeSecret.value = ''
  identityReview.value = null
  catalogRows.value = []; syncSummary.value = null; syncPriceSummary.value = { pricesPulled: 0, pricesPushed: 0, pushFailed: 0 }; syncWarnings.value = []
  logs.value = []; logsStart.value = 0
  loadLogs()
}

async function loadConnections(preferredName = '') {
  connections.value = (await call('doublet_crm.woocommerce.list_connections')) || []
  const next = connections.value.find((item) => item.name === preferredName) || connections.value[0]
  if (next) {
    selectConnection(next)
  }
  else startNew()
}

async function save(forceDisabled = false) {
  if (busy.value) return
  saving.value = true
  formError.value = ''
  suggestName()
  try {
    const result = await call('doublet_crm.woocommerce.save_connection', {
      name: selectedName.value || null,
      connection_name: form.connectionName,
      store_url: form.storeUrl,
      delivery_base_url: form.deliveryBaseUrl || null,
      rest_base_url: form.restBaseUrl || null,
      rest_consumer_key: form.restConsumerKey || null,
      rest_consumer_secret: form.restConsumerSecret || null,
      catalog_default_category: form.catalogDefaultCategory || null,
      enabled: !forceDisabled && form.enabled ? 1 : 0,
      webhook_secret: form.webhookSecret || null,
      default_owner: form.defaultOwner || null,
      execution_user: form.executionUser || null,
    })
    const secret = result.one_time_secret || oneTimeSecret.value
    await loadConnections(result.name)
    oneTimeSecret.value = secret
    return true
  } catch (error) {
    formError.value = message(error)
    return false
  } finally {
    saving.value = false
  }
}

async function copyText(value) {
  try { await navigator.clipboard.writeText(value) }
  catch { formError.value = __('Could not copy the webhook URL. Select and copy it manually.') }
}

async function loadLogs() {
  if (!selectedName.value) return
  const request = ++logsRequest, connection = selectedName.value
  logsLoading.value = true
  logsError.value = ''
  try {
    const rows = await call('doublet_crm.woocommerce.list_logs', { connection, limit_start: logsStart.value, ...logFilters })
    if (request === logsRequest && connection === selectedName.value) logs.value = rows || []
  } catch (error) {
    if (request === logsRequest && connection === selectedName.value) logsError.value = message(error)
  } finally {
    if (request === logsRequest) logsLoading.value = false
  }
}

async function retry(name) {
  if (busy.value) return
  retrying.value = name
  logsError.value = ''
  try {
    await call('doublet_crm.woocommerce.retry_log', { name })
    await loadLogs()
    await loadConnections(selectedName.value)
  } catch (error) {
    logsError.value = message(error)
  } finally {
    retrying.value = ''
  }
}

async function openIdentityReview(name) {
  if (busy.value) return
  resolving.value = true
  resolutionError.value = ''; resolutionContact.value = ''; resolutionReason.value = ''
  try { identityReview.value = await call('doublet_crm.woocommerce.get_identity_review', { name }) }
  catch (error) { logsError.value = message(error) }
  finally { resolving.value = false }
}

async function saveResolution(action) {
  if (!identityReview.value || resolving.value) return
  resolving.value = true; resolutionError.value = ''
  try {
    await call('doublet_crm.woocommerce.save_identity_resolution', { name: identityReview.value.log, action, reason: resolutionReason.value.trim(), selected_contact: resolutionContact.value || null })
    identityReview.value = null
    await loadLogs()
  } catch (error) { resolutionError.value = message(error) }
  finally { resolving.value = false }
}

async function previewCatalog() {
  if (busy.value) return
  catalogLoading.value = true; catalogError.value = ''
  try { catalogRows.value = ((await call('doublet_crm.woocommerce_catalog.preview_catalog', { connection: selectedName.value })) || []).map(row => ({ ...row, selected: row.action !== 'review', initial_price: '', priceAction: 'keep', pushStatus: '', pushError: '' })) }
  catch (error) { catalogError.value = message(error) }
  finally { catalogLoading.value = false }
}

async function applyCatalog() {
  if (busy.value) return
  const selected = catalogRows.value.filter(row => row.selected)
  for (const row of catalogRows.value) row.priceError = catalogPriceError(row)
  if (selected.some(row => row.priceError)) { catalogError.value = __('Check the price on each marked row. Selection and input are preserved.'); return }
  catalogApplying.value = true; catalogError.value = ''; syncSummary.value = null; syncPriceSummary.value = { pricesPulled: 0, pricesPushed: 0, pushFailed: 0 }; syncWarnings.value = []
  try {
    const results = await call('doublet_crm.woocommerce_catalog.apply_catalog', { connection: selectedName.value, decisions: selected.map(row => ({ external_product_id: row.external_product_id, external_variation_id: row.external_variation_id, initial_price: row.initial_price, update_price: row.priceAction === 'pull' })) })
    syncSummary.value = catalogSummary(results)
    syncWarnings.value = (results || []).filter(row => row.warning)
    const pushRows = selected.filter(row => row.priceAction === 'push')
    const pushResults = []
    for (const result of results || []) {
      const row = catalogRows.value.find(item => item.external_product_id === result.external_product_id && item.external_variation_id === result.external_variation_id)
      if (row) {
        row.action = 'update'; row.crm_product = result.product; row.crm_price = result.price
        if (result.price_status !== undefined) row.price_status = result.price_status
        if (result.price_updated) row.priceAction = 'keep'
        if (row.priceAction !== 'push') row.selected = false
      }
    }
    for (const row of pushRows) {
      row.pushStatus = ''; row.pushError = ''
      try {
        const pushed = await call('doublet_crm.woocommerce_catalog.push_price', { connection: selectedName.value, product: row.crm_product })
        row.woo_price = pushed.woo_price
        row.price_status = pushed.price_status
        row.priceAction = 'keep'
        row.pushStatus = 'ok'
        row.selected = false
        pushResults.push({ ok: true })
      } catch (pushErr) {
        row.pushStatus = 'error'
        row.pushError = message(pushErr)
        pushResults.push({ ok: false })
      }
    }
    syncPriceSummary.value = catalogPriceSummary(results, pushResults)
  } catch (error) { catalogError.value = message(error) }
  finally { catalogApplying.value = false }
}

async function rotateSecret() {
  if (!selectedName.value || busy.value) return
  rotating.value = true
  formError.value = ''
  oneTimeSecret.value = ''
  try {
    const result = await call('doublet_crm.woocommerce.rotate_webhook_secret', { name: selectedName.value })
    oneTimeSecret.value = result.webhook_secret
    await loadConnections(selectedName.value)
    oneTimeSecret.value = result.webhook_secret
  } catch (error) {
    formError.value = message(error)
  } finally {
    rotating.value = false
  }
}

async function loadPage() {
  loading.value = true
  loadError.value = null
  try {
    const [loadedCategories, loadedDefaults] = await Promise.all([
      call('frappe.client.get_list', { doctype: 'DoubleT Product Category', fields: ['name', 'category_name'], limit_page_length: 500 }),
      call('doublet_crm.woocommerce.setup_defaults'),
    ])
    categories.value = loadedCategories || []
    Object.assign(defaults, loadedDefaults)
    await loadConnections()
  } catch (error) {
    loadError.value = error
  } finally {
    loading.value = false
  }
}

function suggestName() {
  if (form.connectionName) return
  try { form.connectionName = new URL(form.storeUrl).hostname } catch { /* inline save error */ }
}
async function continueWizard() {
  if (busy.value) return
  const context = { ...form, name: selectedName.value, credentialsConfigured: selected.value?.rest_credentials_configured }
  if (!wizardCanContinue(wizardStep.value, context)) {
    formError.value = __('Complete the store, paired REST credentials, delivery URL or ownership fields for this step. Use Advanced settings when needed.')
    advancedOpen.value = true; return
  }
  const step = wizardStep.value
  if (!(await save(step < 3 && !selectedName.value))) return
  if (step === 1 && selected.value?.rest_credentials_configured) { await probeRest(); if (selected.value.rest_probe_status === 'Failed') return }
  if (step < 3) wizardStep.value++
  else { wizardOpen.value = false; oneTimeSecret.value = ''; setTab('overview') }
}
async function probeRest() {
  if (!selectedName.value || busy.value) return
  probing.value = true; formError.value = ''
  try {
    const result = await call('doublet_crm.woocommerce_catalog.probe_rest', { connection: selectedName.value })
    Object.assign(selected.value, { rest_probe_status: result.status, rest_probe_at: result.checked_at, rest_probe_error: result.error })
    if (result.error) formError.value = result.error
    return result.status === 'Reachable'
  } catch (error) { formError.value = message(error); return false }
  finally { probing.value = false }
}
onMounted(loadPage)
</script>
