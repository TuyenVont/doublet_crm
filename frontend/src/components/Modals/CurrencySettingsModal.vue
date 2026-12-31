<template>
  <div
    v-if="open"
    class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-3 sm:p-4"
    role="dialog"
    aria-modal="true"
    aria-labelledby="currency-settings-modal-title"
    @click.self="!saving && (open = false)"
  >
    <div
      class="flex max-h-[90dvh] w-full max-w-5xl flex-col overflow-hidden rounded-xl border border-outline-gray-2 bg-surface-white shadow-2xl"
    >
      <div class="flex shrink-0 items-center justify-between gap-3 border-b border-outline-gray-2 bg-surface-white px-4 py-3.5 sm:px-5">
        <h3 id="currency-settings-modal-title" class="min-w-0 truncate text-base font-semibold text-ink-gray-9">
          {{ __('Currency & Exchange Rates') }}
        </h3>
        <button
          type="button"
          class="shrink-0 rounded-md p-1 text-ink-gray-5 hover:bg-surface-gray-2 hover:text-ink-gray-9 disabled:opacity-50"
          :disabled="saving"
          :aria-label="__('Close')"
          @click="open = false"
        >
          ✕
        </button>
      </div>

      <form class="flex min-h-0 flex-1 flex-col" @submit.prevent="save">
        <div class="min-h-0 flex-1 space-y-4 overflow-y-auto p-4 sm:p-5">
          <ErrorMessage v-if="error" :message="error" />
          <p class="text-xs text-ink-gray-6">
            {{ __('Configure the base reporting currency and two-way exchange rates. Existing Sent/Accepted Quotations and Confirmed/Completed Orders keep their historical rate snapshot.') }}
          </p>

          <div class="grid gap-4 sm:grid-cols-2">
            <label class="flex flex-col gap-1 text-sm">
              <span class="font-medium text-ink-gray-8">{{ __('Base Currency') }}</span>
              <select
                v-model="baseCurrency"
                class="dt-filter-select w-full"
                :disabled="saving || loading || !canManageBase"
              >
                <option v-for="code in supportedCurrencies" :key="code" :value="code">{{ code }}</option>
              </select>
              <span v-if="!canManageBase" class="text-xs text-ink-gray-5">
                {{ __('Only System Manager can change Base Currency.') }}
              </span>
            </label>
          </div>

          <div class="space-y-2.5">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <span class="text-sm font-medium text-ink-gray-8">{{ __('Exchange Rates') }}</span>
              <Button
                v-if="canManageRates"
                type="button"
                variant="subtle"
                size="sm"
                iconLeft="plus"
                :label="__('Add Rate')"
                :disabled="saving || loading"
                @click="addRow"
              />
            </div>

            <!-- Mobile stacked cards (< 640px) to avoid horizontal overflow at 360x844 -->
            <div class="space-y-3 sm:hidden">
              <p v-if="!rates.length" class="rounded-lg border border-dashed border-outline-gray-2 px-3 py-4 text-center text-xs text-ink-gray-5">
                {{ __('No exchange rates configured yet.') }}
              </p>
              <div
                v-for="(row, idx) in rates"
                :key="`mobile-${idx}`"
                class="space-y-2.5 rounded-lg border border-outline-gray-2 bg-surface-white p-3"
              >
                <div class="grid grid-cols-2 gap-2">
                  <label class="flex flex-col gap-1 text-xs">
                    <span class="font-medium text-ink-gray-6">{{ __('From') }}</span>
                    <select
                      v-model="row.from_currency"
                      class="dt-filter-select !h-8 w-full text-sm"
                      :disabled="saving || loading || !canManageRates"
                    >
                      <option v-for="code in supportedCurrencies" :key="code" :value="code">{{ code }}</option>
                    </select>
                  </label>
                  <label class="flex flex-col gap-1 text-xs">
                    <span class="font-medium text-ink-gray-6">{{ __('To') }}</span>
                    <select
                      v-model="row.to_currency"
                      class="dt-filter-select !h-8 w-full text-sm"
                      :disabled="saving || loading || !canManageRates"
                    >
                      <option v-for="code in supportedCurrencies" :key="code" :value="code">{{ code }}</option>
                    </select>
                  </label>
                </div>
                <div class="grid grid-cols-2 gap-2">
                  <label class="flex flex-col gap-1 text-xs">
                    <span class="font-medium text-ink-gray-6">{{ __('Rate') }}</span>
                    <TextInput
                      v-model="row.exchange_rate"
                      type="number"
                      min="0.000001"
                      step="any"
                      :disabled="saving || loading || !canManageRates"
                    />
                  </label>
                  <label class="flex flex-col gap-1 text-xs">
                    <span class="font-medium text-ink-gray-6">{{ __('Effective Date') }}</span>
                    <DoubleTDatePicker
                      v-model="row.effective_date"
                      :disabled="saving || loading || !canManageRates"
                    />
                  </label>
                </div>
                <div class="flex items-end gap-2">
                  <label class="min-w-0 flex-1 flex-col gap-1 text-xs flex">
                    <span class="font-medium text-ink-gray-6">{{ __('Notes') }}</span>
                    <TextInput
                      v-model="row.notes"
                      type="text"
                      :placeholder="__('Optional note')"
                      :disabled="saving || loading || !canManageRates"
                    />
                  </label>
                  <Button
                    v-if="canManageRates"
                    type="button"
                    variant="ghost"
                    icon="trash-2"
                    :aria-label="__('Remove')"
                    :disabled="saving || loading"
                    @click="removeRow(idx)"
                  />
                </div>
              </div>
            </div>

            <!-- Desktop / tablet table (sm+) -->
            <div class="hidden overflow-x-auto rounded-lg border border-outline-gray-2 sm:block">
              <table class="w-full min-w-[820px] text-left text-sm">
                <thead class="bg-surface-gray-1 text-xs font-semibold text-ink-gray-7">
                  <tr>
                    <th class="w-24 px-3 py-2.5 whitespace-nowrap">{{ __('From') }}</th>
                    <th class="w-24 px-3 py-2.5 whitespace-nowrap">{{ __('To') }}</th>
                    <th class="w-44 px-3 py-2.5 text-right whitespace-nowrap">{{ __('Rate') }}</th>
                    <th class="w-44 px-3 py-2.5 whitespace-nowrap">{{ __('Effective Date') }}</th>
                    <th class="min-w-[260px] px-3 py-2.5 whitespace-nowrap">{{ __('Notes') }}</th>
                    <th v-if="canManageRates" class="w-12 px-2 py-2.5"></th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-if="!rates.length" class="border-t border-outline-gray-1">
                    <td :colspan="canManageRates ? 6 : 5" class="px-3 py-4 text-center text-xs text-ink-gray-5">
                      {{ __('No exchange rates configured yet.') }}
                    </td>
                  </tr>
                  <tr v-for="(row, idx) in rates" :key="idx" class="border-t border-outline-gray-1 align-middle">
                    <td class="px-2.5 py-2.5">
                      <select
                        v-model="row.from_currency"
                        class="dt-filter-select h-9 w-full text-sm"
                        :disabled="saving || loading || !canManageRates"
                      >
                        <option v-for="code in supportedCurrencies" :key="code" :value="code">{{ code }}</option>
                      </select>
                    </td>
                    <td class="px-2.5 py-2.5">
                      <select
                        v-model="row.to_currency"
                        class="dt-filter-select h-9 w-full text-sm"
                        :disabled="saving || loading || !canManageRates"
                      >
                        <option v-for="code in supportedCurrencies" :key="code" :value="code">{{ code }}</option>
                      </select>
                    </td>
                    <td class="px-2.5 py-2.5">
                      <input
                        v-model="row.exchange_rate"
                        type="number"
                        min="0.000001"
                        step="any"
                        :disabled="saving || loading || !canManageRates"
                        class="form-input dt-currency-input h-9 w-full rounded-lg border border-outline-gray-2 bg-surface-white px-3 text-right text-sm tabular-nums text-ink-gray-9 focus:border-[var(--dt-royal)] focus:outline-none focus:ring-1 focus:ring-[var(--dt-royal)] disabled:opacity-60"
                      />
                    </td>
                    <td class="px-2.5 py-2.5">
                      <DoubleTDatePicker
                        v-model="row.effective_date"
                        :disabled="saving || loading || !canManageRates"
                      />
                    </td>
                    <td class="px-2.5 py-2.5">
                      <input
                        v-model="row.notes"
                        type="text"
                        :placeholder="__('Optional note')"
                        :disabled="saving || loading || !canManageRates"
                        class="form-input h-9 w-full rounded-lg border border-outline-gray-2 bg-surface-white px-3 text-sm text-ink-gray-9 focus:border-[var(--dt-royal)] focus:outline-none focus:ring-1 focus:ring-[var(--dt-royal)] disabled:opacity-60"
                      />
                    </td>
                    <td v-if="canManageRates" class="px-2 py-2.5 text-center">
                      <Button
                        type="button"
                        variant="ghost"
                        icon="trash-2"
                        :aria-label="__('Remove')"
                        :disabled="saving || loading"
                        @click="removeRow(idx)"
                      />
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>

        <div class="flex shrink-0 flex-wrap justify-end gap-2 border-t border-outline-gray-2 bg-surface-white px-4 py-3 sm:px-5">
          <button
            type="button"
            class="inline-flex h-9 items-center rounded-lg border border-outline-gray-2 bg-surface-white px-4 text-sm font-medium text-ink-gray-8 hover:bg-surface-gray-2 disabled:opacity-50"
            :disabled="saving"
            @click="open = false"
          >
            {{ __('Close') }}
          </button>
          <button
            v-if="canManageRates"
            type="submit"
            class="inline-flex h-9 items-center gap-1.5 rounded-lg border border-[var(--dt-royal)] bg-[var(--dt-royal)] px-4 text-sm font-medium text-white hover:bg-[var(--dt-royal-hover)] disabled:cursor-not-allowed disabled:opacity-50"
            :disabled="saving || loading"
          >
            {{ saving ? __('Saving...') : __('Save') }}
          </button>
        </div>
      </form>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { Button, ErrorMessage, TextInput, call } from 'frappe-ui'
import { message } from '@/utils/quotation'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
})
const emit = defineEmits(['update:modelValue', 'saved'])

const open = computed({
  get: () => props.modelValue,
  set: (value) => emit('update:modelValue', value),
})

const loading = ref(false)
const saving = ref(false)
const error = ref('')
const baseCurrency = ref('VND')
const supportedCurrencies = ref(['VND', 'USD'])
const rates = ref([])
const canManageRates = ref(false)
const canManageBase = ref(false)

function todayIso() {
  return new Date().toISOString().slice(0, 10)
}

function addRow() {
  const other = supportedCurrencies.value.find((c) => c !== baseCurrency.value) || 'USD'
  rates.value.push({
    from_currency: other,
    to_currency: baseCurrency.value,
    exchange_rate: 25000,
    effective_date: todayIso(),
    notes: '',
  })
}

function removeRow(index) {
  rates.value.splice(index, 1)
}

watch(open, async (visible) => {
  if (!visible) return
  loading.value = true
  error.value = ''
  try {
    const res = await call('doublet_crm.currency.get_currency_settings')
    baseCurrency.value = res?.base_currency || 'VND'
    supportedCurrencies.value = Array.isArray(res?.supported_currencies) && res.supported_currencies.length
      ? res.supported_currencies
      : ['VND', 'USD']
    rates.value = (res?.exchange_rates || []).map((r) => ({ ...r }))
    canManageRates.value = Boolean(res?.can_manage_rates)
    canManageBase.value = Boolean(res?.can_manage_base_currency)
  } catch (e) {
    error.value = message(e)
  } finally {
    loading.value = false
  }
})

async function save() {
  if (saving.value || !canManageRates.value) return
  saving.value = true
  error.value = ''
  try {
    const payload = {
      exchange_rates: rates.value.map((r) => ({
        from_currency: r.from_currency,
        to_currency: r.to_currency,
        exchange_rate: Number(r.exchange_rate || 0),
        effective_date: r.effective_date || todayIso(),
        notes: r.notes || '',
      })),
    }
    if (canManageBase.value) {
      payload.base_currency = baseCurrency.value
    }
    const res = await call('doublet_crm.currency.update_currency_settings', payload)
    if (typeof window !== 'undefined' && res) {
      window.currency = {
        base_currency: res.base_currency,
        supported_currencies: res.supported_currencies,
        precisions: res.precisions,
        symbols: res.symbols,
        exchange_rates: res.exchange_rates,
      }
      window.exchange_rates = res.exchange_rates
    }
    emit('saved', res)
    open.value = false
  } catch (e) {
    error.value = message(e)
  } finally {
    saving.value = false
  }
}
</script>
