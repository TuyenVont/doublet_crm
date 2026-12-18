<template>
  <div v-if="conversation.csat || conversation.can_record_csat" class="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-outline-gray-2 bg-surface-gray-1 px-3 py-2 text-xs">
    <div v-if="conversation.csat" class="min-w-0 flex-1 space-y-0.5">
      <div class="flex flex-wrap items-center gap-2">
        <span class="font-semibold text-amber-700 tabular-nums" :aria-label="__('CSAT {0} out of 5', [conversation.csat.rating])">
          {{ formatCsatStars(conversation.csat.rating) }} ({{ conversation.csat.rating }}/5)
        </span>
        <span class="text-ink-gray-6">
          {{ conversation.csat_current_session || conversation.handling_status === 'Resolved' ? __('CSAT') : __('Previous session CSAT') }}
        </span>
        <span v-if="conversation.csat.assigned_agent" class="truncate text-ink-gray-5">
          · {{ conversation.csat.assigned_agent }}
        </span>
        <span v-if="conversation.csat.rated_at" class="text-ink-gray-5 tabular-nums">
          · {{ formatTime(conversation.csat.rated_at) }}
        </span>
      </div>
      <p v-if="conversation.csat.comment" class="break-words text-ink-gray-7">
        “{{ conversation.csat.comment }}”
      </p>
    </div>
    <span v-else class="text-ink-gray-7">
      {{ __('Conversation resolved — customer satisfaction rating can now be recorded.') }}
    </span>

    <Button
      v-if="conversation.can_record_csat"
      size="sm"
      variant="subtle"
      :label="__('Record CSAT')"
      @click="openDialog"
    />

    <Dialog v-model="dialogOpen" :options="{ title: __('Record Customer Satisfaction (CSAT)') }">
      <template #body-content>
        <form class="space-y-4 text-sm" @submit.prevent="submitCsat">
          <div class="space-y-1.5">
            <span class="block text-xs font-medium text-ink-gray-7">{{ __('Rating (1–5 stars)') }} *</span>
            <div class="flex flex-wrap gap-1.5" role="group" :aria-label="__('Rating (1–5 stars)')">
              <button
                v-for="star in [1, 2, 3, 4, 5]"
                :key="star"
                type="button"
                class="min-h-[38px] min-w-[44px] rounded-md border px-3 py-1.5 text-sm font-semibold tabular-nums transition-colors"
                :class="rating >= star
                  ? 'border-amber-400 bg-amber-50 text-amber-700'
                  : 'border-outline-gray-3 bg-surface-white text-ink-gray-5 hover:bg-surface-gray-1'"
                :aria-pressed="rating === star"
                :aria-label="__('{0} stars', [star])"
                @click="rating = star"
              >
                {{ star }} ★
              </button>
            </div>
          </div>

          <label class="block space-y-1">
            <span class="text-xs font-medium text-ink-gray-7">{{ __('Customer feedback (optional)') }}</span>
            <textarea
              v-model="comment"
              rows="3"
              maxlength="500"
              :placeholder="__('Short note from the customer…')"
              class="block w-full rounded-md border border-outline-gray-3 bg-surface-white px-3 py-2 text-sm"
            />
          </label>

          <p v-if="error" class="text-sm text-red-700" role="alert">{{ error }}</p>

          <div class="flex flex-wrap justify-end gap-2 border-t border-outline-gray-2 pt-3">
            <Button :label="__('Cancel')" :disabled="saving" @click="dialogOpen = false" />
            <Button
              type="submit"
              variant="solid"
              :loading="saving"
              :disabled="!isValidCsatRating(rating)"
              :label="__('Save CSAT')"
            />
          </div>
        </form>
      </template>
    </Dialog>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { Button, Dialog, call, toast } from 'frappe-ui'
import { formatCsatStars, isValidCsatRating } from '@/utils/contactCenterQueueSla'

const props = defineProps({
  conversation: { type: Object, required: true },
})
const emit = defineEmits(['saved'])

const dialogOpen = ref(false)
const rating = ref(5)
const comment = ref('')
const saving = ref(false)
const error = ref('')

function openDialog() {
  rating.value = 5
  comment.value = ''
  error.value = ''
  dialogOpen.value = true
}

function formatTime(value) {
  if (!value) return ''
  const raw = String(value).trim()
  const match = /^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2}))?/.exec(raw)
  if (match) {
    const datePart = `${match[3]}/${match[2]}/${match[1]}`
    return match[4] && match[5] ? `${datePart} ${match[4]}:${match[5]}` : datePart
  }
  const date = new Date(raw.replace(' ', 'T'))
  if (Number.isNaN(date.getTime())) return value
  const dd = String(date.getDate()).padStart(2, '0')
  const mm = String(date.getMonth() + 1).padStart(2, '0')
  const yyyy = date.getFullYear()
  const hh = String(date.getHours()).padStart(2, '0')
  const min = String(date.getMinutes()).padStart(2, '0')
  return `${dd}/${mm}/${yyyy} ${hh}:${min}`
}

async function submitCsat() {
  if (!isValidCsatRating(rating.value) || saving.value) return
  saving.value = true
  error.value = ''
  try {
    await call('doublet_crm.api.contact_center.record_csat', {
      conversation: props.conversation.name,
      rating: rating.value,
      comment: comment.value.trim() || undefined,
    })
    toast.success(__('CSAT rating saved.'))
    dialogOpen.value = false
    emit('saved')
  } catch (err) {
    error.value = err?.messages?.[0] || __('Could not save CSAT rating.')
  } finally {
    saving.value = false
  }
}
</script>
