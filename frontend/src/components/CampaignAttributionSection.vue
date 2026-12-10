<template>
  <details open class="border-b">
    <summary
      class="flex cursor-pointer items-center justify-between px-5 py-4 text-sm font-semibold text-ink-gray-9"
    >
      <span>{{ __('Campaign & UTM') }}</span>

      <button
        type="button"
        class="rounded-md px-2 py-1 text-xs font-normal text-ink-gray-6 hover:bg-surface-gray-2 hover:text-ink-gray-9"
        @click.prevent.stop="startEdit"
      >
        {{ editing ? __('Editing') : __('Edit') }}
      </button>
    </summary>

    <!-- VIEW -->
    <div v-if="!editing" class="space-y-3 px-5 pb-5">
      <div>
        <button
          v-if="record.campaign"
          type="button"
          class="inline-flex max-w-full items-center gap-1.5 rounded-full border border-blue-200/80 bg-blue-50 px-3 py-1 text-xs font-medium text-blue-700 hover:bg-blue-100/80 transition-colors active:scale-[0.98]"
          :title="campaignCode ? `${campaignLabel} (${campaignCode})` : campaignLabel"
          @click="openCampaignView"
        >
          <FeatherIcon name="target" class="size-3.5 shrink-0" />
          <span class="truncate">{{ campaignLabel || __('Loading...') }}</span>
          <span v-if="campaignCode" class="shrink-0 font-mono text-[11px] text-blue-600/80">
            · {{ campaignCode }}
          </span>
        </button>
        <div v-else class="text-xs text-ink-gray-5">
          {{ __('No campaign linked') }}
        </div>
      </div>

      <div v-if="populatedUtmTags.length" class="flex flex-wrap gap-1.5">
        <span
          v-for="tag in populatedUtmTags"
          :key="tag.key"
          class="inline-flex max-w-full items-center gap-1 rounded-md border border-outline-gray-2 bg-gray-50 px-2 py-1 text-xs text-ink-gray-8"
          :title="`${tag.label}: ${tag.value}`"
        >
          <span class="shrink-0 font-medium text-ink-gray-5">{{ tag.shortLabel }}:</span>
          <span class="truncate font-mono text-[11px] text-ink-gray-9">{{ tag.value }}</span>
        </span>
      </div>
      <div v-else class="text-xs text-ink-gray-4">
        {{ __('No UTM parameters recorded') }}
      </div>
    </div>

    <!-- EDIT -->
    <div v-else class="space-y-3 px-5 pb-5">
      <div class="space-y-1">
        <span class="block text-xs font-medium text-ink-gray-6">{{ __('Campaign') }}</span>
        <Link
          paged
          size="control"
          :value="form.campaign"
          doctype="DoubleT Campaign"
          :selected-label="form.campaign === record.campaign ? campaignLabel : ''"
          :placeholder="__('Select Campaign')"
          @change="(value) => (form.campaign = value || '')"
        />
      </div>

      <div class="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
        <label class="block space-y-1">
          <span class="text-xs text-ink-gray-5">{{ __('UTM Source') }}</span>
          <input
            v-model="form.utm_source"
            type="text"
            maxlength="140"
            :placeholder="__('facebook')"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <label class="block space-y-1">
          <span class="text-xs text-ink-gray-5">{{ __('UTM Medium') }}</span>
          <input
            v-model="form.utm_medium"
            type="text"
            maxlength="140"
            :placeholder="__('cpc')"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <label class="block space-y-1">
          <span class="text-xs text-ink-gray-5">{{ __('UTM Campaign') }}</span>
          <input
            v-model="form.utm_campaign"
            type="text"
            maxlength="140"
            :placeholder="__('summer-2026')"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <label class="block space-y-1">
          <span class="text-xs text-ink-gray-5">{{ __('UTM Content') }}</span>
          <input
            v-model="form.utm_content"
            type="text"
            maxlength="140"
            :placeholder="__('banner-a')"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm focus:border-outline-gray-4 focus:outline-none"
          />
        </label>

        <label class="block space-y-1 sm:col-span-2">
          <span class="text-xs text-ink-gray-5">{{ __('UTM Term') }}</span>
          <input
            v-model="form.utm_term"
            type="text"
            maxlength="140"
            :placeholder="__('crm software')"
            class="h-9 w-full rounded-md border border-outline-gray-2 bg-surface-white px-3 text-sm focus:border-outline-gray-4 focus:outline-none"
          />
        </label>
      </div>

      <p
        v-if="error"
        role="alert"
        class="rounded-md bg-red-50 px-3 py-2 text-xs text-red-600"
      >
        {{ error }}
      </p>

      <div class="flex justify-end gap-2">
        <button
          type="button"
          class="rounded-lg border px-3 py-1.5 text-sm active:scale-[0.98] transition-transform"
          :disabled="saving"
          @click="cancelEdit"
        >
          {{ __('Cancel') }}
        </button>

        <button
          type="button"
          class="rounded-lg bg-gray-900 px-3 py-1.5 text-sm text-white disabled:opacity-50 active:scale-[0.98] transition-transform"
          :disabled="saving"
          @click="save"
        >
          {{ saving ? __('Saving...') : __('Save') }}
        </button>
      </div>
    </div>
  </details>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { FeatherIcon, call, toast } from 'frappe-ui'
import Link from '@/components/Controls/Link.vue'

const props = defineProps({
  doctype: {
    type: String,
    required: true,
  },
  record: {
    type: Object,
    required: true,
  },
})

const emit = defineEmits(['saved'])
const router = useRouter()

const editing = ref(false)
const saving = ref(false)
const error = ref('')
const campaignLabel = ref('')
const campaignCode = ref('')

const form = reactive({
  campaign: '',
  utm_source: '',
  utm_medium: '',
  utm_campaign: '',
  utm_content: '',
  utm_term: '',
})

const utmMeta = [
  { key: 'utm_source', label: 'UTM Source', shortLabel: 'source' },
  { key: 'utm_medium', label: 'UTM Medium', shortLabel: 'medium' },
  { key: 'utm_campaign', label: 'UTM Campaign', shortLabel: 'campaign' },
  { key: 'utm_content', label: 'UTM Content', shortLabel: 'content' },
  { key: 'utm_term', label: 'UTM Term', shortLabel: 'term' },
]

const populatedUtmTags = computed(() =>
  utmMeta
    .map((item) => ({
      ...item,
      value: String(props.record?.[item.key] || '').trim(),
    }))
    .filter((item) => item.value)
)

function syncForm() {
  form.campaign = props.record?.campaign || ''
  form.utm_source = props.record?.utm_source || ''
  form.utm_medium = props.record?.utm_medium || ''
  form.utm_campaign = props.record?.utm_campaign || ''
  form.utm_content = props.record?.utm_content || ''
  form.utm_term = props.record?.utm_term || ''
}

async function resolveCampaignLabel(campaignId) {
  if (!campaignId) {
    campaignLabel.value = ''
    campaignCode.value = ''
    return
  }
  try {
    const doc = await call('frappe.client.get', {
      doctype: 'DoubleT Campaign',
      name: campaignId,
    })
    campaignLabel.value = doc?.campaign_name || ''
    campaignCode.value = doc?.campaign_code || ''
  } catch {
    campaignLabel.value = ''
    campaignCode.value = ''
  }
}

watch(
  () => props.record?.campaign,
  (campaignId) => {
    resolveCampaignLabel(campaignId)
  },
  { immediate: true }
)

watch(
  () => props.record,
  () => {
    if (!editing.value) syncForm()
  },
  { deep: true, immediate: true }
)

function openCampaignView() {
  router.push({ name: 'Campaigns' })
}

function startEdit() {
  error.value = ''
  syncForm()
  editing.value = true
}

function cancelEdit() {
  error.value = ''
  syncForm()
  editing.value = false
}

async function save() {
  if (!props.record?.name || saving.value) return
  error.value = ''
  saving.value = true
  try {
    const values = {
      campaign: form.campaign || null,
      utm_source: form.utm_source?.trim() || null,
      utm_medium: form.utm_medium?.trim() || null,
      utm_campaign: form.utm_campaign?.trim() || null,
      utm_content: form.utm_content?.trim() || null,
      utm_term: form.utm_term?.trim() || null,
    }
    const result = await call('frappe.client.set_value', {
      doctype: props.doctype,
      name: props.record.name,
      fieldname: values,
    })
    emit('saved', result || values)
    editing.value = false
    toast.success(__('Campaign & UTM updated'))
  } catch (err) {
    error.value = err?.messages?.[0] || err?.message || __('Unable to save Campaign & UTM.')
  } finally {
    saving.value = false
  }
}
</script>
