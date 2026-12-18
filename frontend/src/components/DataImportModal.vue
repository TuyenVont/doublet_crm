<template>
  <Dialog v-model="open" :options="{ title: __('Import') + ' ' + __(doctype), size: 'lg' }">
    <template #body-content>
      <div
        class="space-y-4 rounded-lg bg-white p-1"
        style="background-color: #ffffff;"
      >
        <!-- Step 1: File selection & Template -->
        <div class="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-outline-gray-2 bg-surface-gray-1/50 p-3">
          <div class="text-xs text-ink-gray-7">
            {{ __('Upload .csv or .xlsx (max 5MB, 500 rows). Duplicates are skipped by default.') }}
          </div>
          <div class="flex items-center gap-2">
            <a
              :href="buildImportTemplateUrl(doctype, 'xlsx')"
              target="_blank"
              class="text-xs font-medium text-blue-600 hover:underline"
            >
              {{ __('Download .xlsx template') }}
            </a>
            <span class="text-ink-gray-4">·</span>
            <a
              :href="buildImportTemplateUrl(doctype, 'csv')"
              target="_blank"
              class="text-xs font-medium text-blue-600 hover:underline"
            >
              {{ __('Download .csv template') }}
            </a>
          </div>
        </div>

        <div>
          <input
            ref="fileInputRef"
            type="file"
            accept=".csv,.xlsx"
            class="block w-full text-sm text-ink-gray-7 file:mr-3 file:rounded-md file:border file:border-outline-gray-2 file:bg-white file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-ink-gray-9 hover:file:bg-surface-gray-1"
            @change="onFileChange"
          />
        </div>

        <ErrorMessage v-if="errorMessage" :message="errorMessage" />

        <!-- Step 2: Validation Preview -->
        <div v-if="validationResult" class="space-y-3">
          <div class="grid grid-cols-2 gap-2 sm:grid-cols-4">
            <div class="rounded border border-outline-gray-2 p-2.5 text-center">
              <div class="text-xs text-ink-gray-5">{{ __('Total') }}</div>
              <div class="text-base font-semibold text-ink-gray-9 tabular-nums">{{ validationResult.total_rows }}</div>
            </div>
            <div class="rounded border border-green-200 bg-green-50 p-2.5 text-center">
              <div class="text-xs text-green-700">{{ __('Valid') }}</div>
              <div class="text-base font-semibold text-green-800 tabular-nums">{{ validationResult.valid_rows }}</div>
            </div>
            <div class="rounded border border-amber-200 bg-amber-50 p-2.5 text-center">
              <div class="text-xs text-amber-700">{{ __('Duplicates (Skip)') }}</div>
              <div class="text-base font-semibold text-amber-800 tabular-nums">{{ validationResult.duplicate_rows }}</div>
            </div>
            <div class="rounded border border-red-200 bg-red-50 p-2.5 text-center">
              <div class="text-xs text-red-700">{{ __('Errors') }}</div>
              <div class="text-base font-semibold text-red-800 tabular-nums">{{ validationResult.error_rows }}</div>
            </div>
          </div>

          <div
            v-if="validationResult.preview_rows?.length"
            class="max-h-60 overflow-auto rounded-lg border border-outline-gray-2"
          >
            <table class="min-w-full divide-y divide-outline-gray-2 text-xs">
              <thead class="bg-surface-gray-1 text-left text-ink-gray-6">
                <tr>
                  <th class="px-3 py-2">{{ __('Row') }}</th>
                  <th class="px-3 py-2">{{ __('Name') }}</th>
                  <th class="px-3 py-2">{{ __('Email') }}</th>
                  <th class="px-3 py-2">{{ __('Phone') }}</th>
                  <th class="px-3 py-2">{{ __('Status') }}</th>
                  <th class="px-3 py-2">{{ __('Reason') }}</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-outline-gray-2 bg-white">
                <tr v-for="row in validationResult.preview_rows" :key="row.row">
                  <td class="px-3 py-1.5 tabular-nums">{{ row.row }}</td>
                  <td class="px-3 py-1.5">{{ row.first_name || '—' }}</td>
                  <td class="px-3 py-1.5">{{ row.email || '—' }}</td>
                  <td class="px-3 py-1.5">{{ row.phone || '—' }}</td>
                  <td class="px-3 py-1.5">
                    <span
                      class="rounded px-1.5 py-0.5 font-medium"
                      :class="
                        row.status === 'valid'
                          ? 'bg-green-50 text-green-700'
                          : row.status === 'duplicate'
                            ? 'bg-amber-50 text-amber-700'
                            : 'bg-red-50 text-red-700'
                      "
                    >
                      {{ __(row.status) }}
                    </span>
                  </td>
                  <td class="px-3 py-1.5 text-ink-gray-6">{{ row.reason || '—' }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- Step 3: Import Summary -->
        <div
          v-if="importResult"
          class="rounded-lg border border-green-200 bg-green-50 p-3 text-sm text-green-800"
        >
          <div class="font-medium">
            {{ __('Import completed') }}: {{ importResult.imported }} {{ __('imported') }},
            {{ importResult.skipped_duplicates }} {{ __('duplicates skipped') }},
            {{ importResult.failed }} {{ __('failed') }}.
          </div>
        </div>
      </div>
    </template>

    <template #actions>
      <div class="flex w-full justify-end gap-2">
        <Button variant="subtle" :label="__('Close')" @click="open = false" />
        <Button
          v-if="!importResult"
          variant="subtle"
          :loading="validating"
          :disabled="!selectedFile || executing"
          :label="__('Validate')"
          @click="runValidate"
        />
        <Button
          v-if="validationResult && validationResult.valid_rows > 0 && !importResult"
          variant="solid"
          :loading="executing"
          :disabled="validating"
          :label="__('Confirm Import')"
          @click="runExecute"
        />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { Button, Dialog, ErrorMessage, call } from 'frappe-ui'
import { computed, ref, watch } from 'vue'
import {
  buildImportTemplateUrl,
  executeImportFile,
  readFileAsBase64,
  validateImportFile,
  validateImportFileMeta,
} from '@/utils/dataTransfer'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  doctype: { type: String, required: true },
})

const emit = defineEmits(['update:modelValue', 'imported'])

const open = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

const fileInputRef = ref(null)
const selectedFile = ref(null)
const fileContentB64 = ref('')
const validating = ref(false)
const executing = ref(false)
const errorMessage = ref('')
const validationResult = ref(null)
const importResult = ref(null)

watch(
  () => props.modelValue,
  (isOpen) => {
    if (!isOpen) return
    selectedFile.value = null
    fileContentB64.value = ''
    errorMessage.value = ''
    validationResult.value = null
    importResult.value = null
    if (fileInputRef.value) {
      fileInputRef.value.value = ''
    }
  },
)

async function onFileChange(event) {
  const file = event?.target?.files?.[0] || null
  validationResult.value = null
  importResult.value = null
  errorMessage.value = ''
  selectedFile.value = null
  fileContentB64.value = ''

  if (!file) return
  const check = validateImportFileMeta(file)
  if (!check.valid) {
    errorMessage.value = __(check.error)
    return
  }
  selectedFile.value = file
  try {
    fileContentB64.value = await readFileAsBase64(file)
  } catch {
    errorMessage.value = __('Failed to read file.')
  }
}

async function runValidate() {
  if (!selectedFile.value || !fileContentB64.value) return
  validating.value = true
  errorMessage.value = ''
  try {
    validationResult.value = await validateImportFile(call, {
      doctype: props.doctype,
      fileContentB64: fileContentB64.value,
      filename: selectedFile.value.name,
    })
  } catch (err) {
    errorMessage.value = err?.messages?.[0] || err?.message || __('Validation failed.')
  } finally {
    validating.value = false
  }
}

async function runExecute() {
  if (!selectedFile.value || !fileContentB64.value) return
  executing.value = true
  errorMessage.value = ''
  try {
    importResult.value = await executeImportFile(call, {
      doctype: props.doctype,
      fileContentB64: fileContentB64.value,
      filename: selectedFile.value.name,
    })
    emit('imported', importResult.value)
  } catch (err) {
    errorMessage.value = err?.messages?.[0] || err?.message || __('Import failed.')
  } finally {
    executing.value = false
  }
}
</script>
