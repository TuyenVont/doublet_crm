<template>
  <Dialog
    v-model:open="open"
    :title="__('Currency & Exchange Rates')"
    size="2xl"
    :dismissible="!saving"
    :showCloseButton="!saving"
  >
    <form class="space-y-4" @submit.prevent="save">
      <ErrorMessage v-if="error" :message="error" />
      <p class="text-xs text-ink-gray-6">
        {{ __('Configure the base reporting currency and two-way exchange rates. Existing Sent/Accepted Quotations and Confirmed/Completed Orders keep their historical rate snapshot.') }}
      </p>

      <div class="grid gap-4 sm:grid-cols-2">
        <label class="flex flex-col gap-1 text-sm">
          <span class="font-medium text-ink-gray-8">{{ __('Base Currency') }}</span>
          <select
            v-model="baseCurrency"
            class="h-9 rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm"
            :disabled="saving || loading || !canManageBase"
          >
            <option v-for="code in supportedCurrencies" :key="code" :value="code">{{ code }}</option>
          </select>
          <span v-if="!canManageBase" class="text-xs text-ink-gray-5">
            {{ __('Only System Manager can change Base Currency.') }}
          </span>
        </label>
      </div>

      <div class="space-y-2">
        <div class="flex items-center justify-between">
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

        <div class="overflow-x-auto rounded-lg border border-outline-gray-2">
          <table class="w-full min-w-[600px] text-left text-sm">
            <thead class="bg-surface-gray-1 text-xs text-ink-gray-6">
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
              <tr v-if="!rates.length" class="border-t border-outline-gray-1">
                <td :colspan="canManageRates ? 6 : 5" class="px-3 py-4 text-center text-xs text-ink-gray-5">
                  {{ __('No exchange rates configured yet.') }}
                </td>
              </tr>
              <tr v-for="(row, idx) in rates" :key="idx" class="border-t border-outline-gray-1">
                <td class="px-2 py-2">
                  <select
                    v-model="row.from_currency"
                    class="h-8 w-full rounded border border-outline-gray-2 bg-surface-white px-2 text-sm"
                    :disabled="saving || loading || !canManageRates"
                  >
                    <option v-for="code in supportedCurrencies" :key="code" :value="code">{{ code }}</option>
                  </select>
                </td>
                <td class="px-2 py-2">
                  <select
                    v-model="row.to_currency"
                    class="h-8 w-full rounded border border-outline-gray-2 bg-surface-white px-2 text-sm"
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

      <div class="flex justify-end gap-2 border-t border-outline-gray-2 pt-3">
        <Button type="button" :label="__('Close')" :disabled="saving" @click="open = false" />
        <Button
          v-if="canManageRates"
          type="submit"
          variant="solid"
          :label="__('Save')"
          :loading="saving"
          :disabled="loading"
        />
      </div>
    </form>
  </Dialog>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { Button, Dialog, ErrorMessage, TextInput, call } from 'frappe-ui'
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
