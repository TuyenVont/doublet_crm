<template>
  <div class="mt-1.5 space-y-1.5">
    <div
      v-if="suggestion"
      class="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-blue-200 bg-blue-50/70 px-3 py-1.5 text-xs text-blue-900 dark:border-blue-800/70 dark:bg-blue-950/50 dark:text-blue-100"
    >
      <span class="min-w-0 flex-1">
        <strong class="font-semibold">{{ __('Gợi ý câu hoàn chỉnh:') }}</strong>
        {{ suggestion.text }}
      </span>
      <button
        type="button"
        class="shrink-0 rounded-md bg-[var(--dt-royal)] px-2.5 py-1 text-xs font-medium text-white transition hover:bg-[var(--dt-royal-hover)]"
        @click="applySuggestion"
      >
        {{ __('Áp dụng') }}
      </button>
    </div>

    <div class="flex flex-wrap items-center gap-1.5">
      <span class="text-[11px] font-medium text-ink-gray-5">{{ __('Chèn nhanh:') }}</span>
      <button
        v-for="preset in presets"
        :key="preset.label"
        type="button"
        class="rounded-full border border-outline-gray-2 bg-surface-white px-2.5 py-0.5 text-[11px] font-medium text-ink-gray-7 transition hover:border-[var(--dt-royal)] hover:text-[var(--dt-royal)] dark:bg-surface-gray-1"
        @click="appendClause(preset.text)"
      >
        + {{ preset.label }}
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  modelValue: { type: String, default: '' },
})
const emit = defineEmits(['update:modelValue'])

const presets = [
  {
    label: 'Hiệu lực 14 ngày',
    text: 'Báo giá có hiệu lực trong vòng 14 ngày kể từ ngày phát hành.',
  },
  {
    label: 'Hiệu lực 30 ngày',
    text: 'Báo giá có hiệu lực trong vòng 30 ngày kể từ ngày phát hành.',
  },
  {
    label: 'Thanh toán 50/50',
    text: 'Thanh toán 50% khi xác nhận đơn hàng, 50% còn lại khi bàn giao nghiệm thu.',
  },
  {
    label: 'Thanh toán 100%',
    text: 'Thanh toán 100% giá trị đơn hàng trong vòng 7 ngày kể từ ngày xuất hóa đơn.',
  },
  {
    label: 'Giao hàng 3–5 ngày',
    text: 'Thời gian giao hàng dự kiến từ 3–5 ngày làm việc sau khi xác nhận đơn hàng.',
  },
  {
    label: 'Bảo hành 12 tháng',
    text: 'Sản phẩm được bảo hành chính hãng 12 tháng theo tiêu chuẩn nhà sản xuất.',
  },
]

const suggestion = computed(() => {
  const raw = String(props.modelValue || '').trim()
  if (!raw || raw.length > 48) return null
  const lower = raw.toLowerCase()

  const dayMatch = lower.match(/^(\d{1,3})\s*(?:ngày|ngay)$/)
  if (dayMatch) {
    const days = dayMatch[1]
    return { text: `Báo giá có hiệu lực trong vòng ${days} ngày kể từ ngày phát hành.` }
  }
  if (/^50\s*\/\s*50$/.test(lower) || lower === 'đặt cọc' || lower === 'cọc 50%') {
    return { text: 'Thanh toán 50% khi xác nhận đơn hàng, 50% còn lại khi bàn giao nghiệm thu.' }
  }
  if (/^100\s*%$/.test(lower) || lower === 'thanh toán') {
    return { text: 'Thanh toán 100% giá trị đơn hàng trong vòng 7 ngày kể từ ngày xuất hóa đơn.' }
  }
  if (lower === 'giao hàng' || lower === 'giao hang' || lower === '3-5 ngày') {
    return { text: 'Thời gian giao hàng dự kiến từ 3–5 ngày làm việc sau khi xác nhận đơn hàng.' }
  }
  const warMatch = lower.match(/^(?:bảo hành|bh)\s*(\d{1,2})?\s*(?:tháng|thang)?$/)
  if (warMatch) {
    const months = warMatch[1] || '12'
    return { text: `Sản phẩm được bảo hành chính hãng ${months} tháng theo tiêu chuẩn nhà sản xuất.` }
  }
  return null
})

function applySuggestion() {
  if (!suggestion.value) return
  emit('update:modelValue', suggestion.value.text)
}

function appendClause(clause) {
  const current = String(props.modelValue || '').trim()
  if (current.includes(clause)) return
  const next = current ? `${current}\n${clause}` : clause
  emit('update:modelValue', next)
}
</script>
