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
      class="flex max-h-[90dvh] w-full max-w-2xl flex-col overflow-hidden rounded-xl border border-gray-200 bg-white shadow-2xl"
      style="background-color: #ffffff;"
    >
      <div class="flex shrink-0 items-center justify-between gap-3 border-b border-gray-200 bg-white px-4 py-3.5 sm:px-5" style="background-color: #ffffff;">
        <h3 id="currency-settings-modal-title" class="min-w-0 truncate text-base font-semibold text-gray-900">
          {{ __('Currency & Exchange Rates') }}
        </h3>
        <button
          type="button"
          class="shrink-0 rounded-md p-1 text-gray-500 hover:bg-gray-100 hover:text-gray-900 disabled:opacity-50"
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
          <p class="text-xs text-gray-600">
            {{ __('Configure the base reporting currency and two-way exchange rates. Existing Sent/Accepted Quotations and Confirmed/Completed Orders keep their historical rate snapshot.') }}
          </p>

          <div class="grid gap-4 sm:grid-cols-2">
            <label class="flex flex-col gap-1 text-sm">
              <span class="font-medium text-gray-800">{{ __('Base Currency') }}</span>
              <select
                v-model="baseCurrency"
                class="h-9 w-full rounded-md border border-gray-300 bg-white px-3 text-sm text-gray-900"
                style="background-color: #ffffff; color: #111827;"
                :disabled="saving || loading || !canManageBase"
              >
                <option v-for="code in supportedCurrencies" :key="code" :value="code">{{ code }}</option>
              </select>
              <span v-if="!canManageBase" class="text-xs text-gray-500">
                {{ __('Only System Manager can change Base Currency.') }}
              </span>
            </label>
          </div>

          <div class="space-y-2.5">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <span class="text-sm font-medium text-gray-800">{{ __('Exchange Rates') }}</span>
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

            <!-- Mobile stacked cards (< 640px) to avoid horizontal overflow at 360x800 -->
            <div class="space-y-3 sm:hidden">
              <p v-if="!rates.length" class="rounded-lg border border-dashed border-gray-200 px-3 py-4 text-center text-xs text-gray-500">
                {{ __('No exchange rates configured yet.') }}
              </p>
              <div
                v-for="(row, idx) in rates"
                :key="`mobile-${idx}`"
                class="space-y-2.5 rounded-lg border border-gray-200 bg-white p-3"
                style="background-color: #ffffff;"
              >
                <div class="grid grid-cols-2 gap-2">
                  <label class="flex flex-col gap-1 text-xs">
                    <span class="font-medium text-gray-600">{{ __('From') }}</span>
                    <select
                      v-model="row.from_currency"
                      class="h-8 w-full rounded border border-gray-300 bg-white px-2 text-sm text-gray-900"
                      style="background-color: #ffffff; color: #111827;"
                      :disabled="saving || loading || !canManageRates"
                    >
                      <option v-for="code in supportedCurrencies" :key="code" :value="code">{{ code }}</option>
                    </select>
                  </label>
                  <label class="flex flex-col gap-1 text-xs">
                    <span class="font-medium text-gray-600">{{ __('To') }}</span>
                    <select
                      v-model="row.to_currency"
                      class="h-8 w-full rounded border border-gray-300 bg-white px-2 text-sm text-gray-900"
                      style="background-color: #ffffff; color: #111827;"
                      :disabled="saving || loading || !canManageRates"
                    >
                      <option v-for="code in supportedCurrencies" :key="code" :value="code">{{ code }}</option>
                    </select>
                  </label>
                </div>
                <div class="grid grid-cols-2 gap-2">
                  <label class="flex flex-col gap-1 text-xs">
                    <span class="font-medium text-gray-600">{{ __('Rate') }}</span>
                    <TextInput
                      v-model="row.exchange_rate"
                      type="number"
                      min="0.000001"
                      step="any"
                      :disabled="saving || loading || !canManageRates"
                    />
                  </label>
                  <label class="flex flex-col gap-1 text-xs">
                    <span class="font-medium text-gray-600">{{ __('Effective Date') }}</span>
                    <TextInput
                      v-model="row.effective_date"
                      type="date"
                      :disabled="saving || loading || !canManageRates"
                    />
                  </label>
                </div>
                <div class="flex items-end gap-2">
                  <label class="min-w-0 flex-1 flex-col gap-1 text-xs flex">
                    <span class="font-medium text-gray-600">{{ __('Notes') }}</span>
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
            <div class="hidden overflow-x-auto rounded-lg border border-gray-200 sm:block">
              <table class="w-full min-w-[600px] text-left text-sm">
                <thead class="bg-gray-50 text-xs text-gray-600">
                  <tr>
                    <th class="px-3 py-2">{{ __('From') }}</th>
                    <th class="px-3 py-2">{{ __('To') }}</th>
                    <th class="px-3 py-2 text-right">{{ __('Rate') }}</th>
                    <th class="px-3 py-2">{{ __('Effective Date') }}</th>
                    <th class="px-3 py-2">{{ __('Notes') }}</th>
                    <th v-if="canManageRates" class="w-16 px-3 py-2"></th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-if="!rates.length" class="border-t border-gray-100">
                    <td :colspan="canManageRates ? 6 : 5" class="px-3 py-4 text-center text-xs text-gray-500">
                      {{ __('No exchange rates configured yet.') }}
                    </td>
                  </tr>
                  <tr v-for="(row, idx) in rates" :key="idx" class="border-t border-gray-100">
                    <td class="px-2 py-2">
                      <select
                        v-model="row.from_currency"
                        class="h-8 w-full rounded border border-gray-300 bg-white px-2 text-sm text-gray-900"
                        style="background-color: #ffffff; color: #111827;"
                        :disabled="saving || loading || !canManageRates"
                      >
                        <option v-for="code in supportedCurrencies" :key="code" :value="code">{{ code }}</option>
                      </select>
                    </td>
                    <td class="px-2 py-2">
                      <select
                        v-model="row.to_currency"
                        class="h-8 w-full rounded border border-gray-300 bg-white px-2 text-sm text-gray-900"
                        style="background-color: #ffffff; color: #111827;"
                        :disabled="saving || loading || !canManageRates"
                      >
                        <option v-for="code in supportedCurrencies" :key="code" :value="code">{{ code }}</option>
                      </select>
                    </td>
                    <td class="px-2 py-2">
                      <TextInput
                        v-model="row.exchange_rate"
                        type="number"
                        min="0.000001"
                        step="any"
                        :disabled="saving || loading || !canManageRates"
                      />
                    </td>
                    <td class="px-2 py-2">
                      <TextInput
                        v-model="row.effective_date"
                        type="date"
                        :disabled="saving || loading || !canManageRates"
                      />
                    </td>
                    <td class="px-2 py-2">
                      <TextInput
                        v-model="row.notes"
                        type="text"
                        :placeholder="__('Optional note')"
                        :disabled="saving || loading || !canManageRates"
                      />
                    </td>
                    <td v-if="canManageRates" class="px-2 py-2 text-right">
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

        <div class="flex shrink-0 flex-wrap justify-end gap-2 border-t border-gray-200 bg-white px-4 py-3 sm:px-5" style="background-color: #ffffff;">
          <button
            type="button"
            class="inline-flex h-9 items-center rounded-lg border border-gray-300 bg-white px-4 text-sm font-medium text-gray-800 hover:bg-gray-50 disabled:opacity-50"
            style="background-color: #ffffff; color: #1f2937;"
            :disabled="saving"
            @click="open = false"
          >
            {{ __('Close') }}
          </button>
          <button
            v-if="canManageRates"
            type="submit"
            class="inline-flex h-9 items-center gap-1.5 rounded-lg border border-gray-900 bg-gray-900 px-4 text-sm font-medium text-white hover:bg-gray-800 disabled:cursor-not-allowed disabled:opacity-50"
            style="background-color: #111827; color: #ffffff;"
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
