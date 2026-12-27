<template>
  <Dialog v-model:open="show" :title="name ? __('Edit Appointment') : __('New Appointment')" size="xl">
    <template #default>
      <div class="flex flex-col gap-4">
        <FormControl v-model="form.title" :label="__('Title')" required />
        <FormControl v-model="form.description" type="textarea" :label="__('Description')" />
        <div class="grid gap-4 md:grid-cols-2">
          <div class="space-y-1 text-sm">{{ __('Starts On') }} *<DoubleTDatePicker v-model="form.starts_on" mode="datetime" /></div>
          <div class="space-y-1 text-sm">{{ __('Ends On') }} *<DoubleTDatePicker v-model="form.ends_on" mode="datetime" /></div>
          <label class="space-y-1 text-sm">{{ __('Assigned To') }} *<Link paged size="control" v-model="form.assigned_to" doctype="User" :placeholder="__('Select a user')" /></label>
          <FormControl v-model="form.status" type="select" :label="__('Status')" :options="statusOptions" />
          <FormControl v-model="form.meeting_type" type="select" :label="__('Meeting Type')" :options="meetingOptions" />
          <FormControl v-model="form.location" :label="__('Location or Meeting Link')" />
          <FormControl v-model="form.reference_doctype" type="select" :label="__('Related Type')" :options="referenceTypeOptions" @update:model-value="referenceTypeChanged" />
          <label v-if="form.reference_doctype" class="space-y-1 text-sm">{{ __('Related Record') }} *<Link paged size="control" v-model="form.reference_docname" :doctype="form.reference_doctype" :placeholder="__('Select related record')" /></label>
          <FormControl v-model="form.reminder_type" type="select" :label="__('Reminder')" :options="reminderOptions" />
          <div v-if="form.reminder_type === 'Custom'" class="space-y-1 text-sm">{{ __('Custom reminder date and time') }} *<DoubleTDatePicker v-model="form.reminder_at" mode="datetime" /></div>
          <div v-else-if="form.reminder_at" class="rounded bg-surface-gray-1 px-3 py-2 text-sm text-ink-gray-6">{{ __('Reminder at {0}', [displayDate(form.reminder_at)]) }}</div>
        </div>
        <ErrorMessage v-if="error" :message="error" />
      </div>
    </template>
    <template #actions>
      <div class="flex w-full items-center gap-2">
        <Button v-if="name && canDelete" variant="subtle" :label="__('Delete')" :disabled="saving" @click="remove" />
        <div class="ml-auto flex gap-2">
          <Button :label="__('Cancel')" :disabled="saving" @click="show = false" />
          <Button variant="solid" :label="name ? __('Save Changes') : __('Create Appointment')" :loading="saving" @click="save" />
        </div>
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { call } from 'frappe-ui'
import { computed, ref, watch } from 'vue'
import { sessionStore } from '@/stores/session'
import { message } from '@/utils/quotation'
import Link from '@/components/Controls/Link.vue'
import { appConfirm } from '@/composables/useAppDialog'

const props = defineProps({ name: { type: String, default: '' }, defaults: { type: Object, default: () => ({}) } })
const emit = defineEmits(['saved', 'deleted'])
const show = defineModel({ type: Boolean, default: false })
const { user } = sessionStore()
const saving = ref(false), error = ref(''), canDelete = ref(false)
const form = ref({})
const referenceTitleField = { 'DoubleT Lead': 'first_name', 'DoubleT Deal': 'deal_title', 'DoubleT Contact': 'first_name', 'DoubleT Company': 'company_name' }
const optionize = values => values.map(value => ({ label: __(value), value }))
const statusOptions = optionize(['Scheduled', 'Completed', 'Cancelled'])
const meetingOptions = optionize(['In Person', 'Phone', 'Video', 'Other'])
const reminderOptions = optionize(['No Reminder', '15 Minutes Before', '30 Minutes Before', '1 Hour Before', '1 Day Before', 'Custom'])
const reminderOffsets = { '15 Minutes Before': 15, '30 Minutes Before': 30, '1 Hour Before': 60, '1 Day Before': 1440 }
const referenceTypeOptions = [{ label: __('None'), value: '' }, ...Object.keys(referenceTitleField).map(value => ({ label: __(value.replace('DoubleT ', '')), value }))]
const toInput = value => value ? String(value).replace(' ', 'T').slice(0, 16) : ''
const toServer = value => value ? `${String(value).replace('T', ' ').slice(0, 16)}:00` : null
const displayDate = value => value ? new Date(value).toLocaleString() : '—'
const toLocalInput = date => {
  const pad = value => String(value).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`
}

function blank() {
  return { title: '', description: '', starts_on: '', ends_on: '', assigned_to: user?.value || '', status: 'Scheduled', meeting_type: 'In Person', location: '', reference_doctype: '', reference_docname: '', reminder_type: 'No Reminder', reminder_at: '', ...props.defaults }
}
function referenceTypeChanged() { form.value.reference_docname = '' }
function updateRelativeReminder() {
  const offset = reminderOffsets[form.value.reminder_type]
  if (form.value.reminder_type === 'No Reminder') { form.value.reminder_at = ''; return }
  if (!offset || !form.value.starts_on) return
  const date = new Date(form.value.starts_on)
  date.setMinutes(date.getMinutes() - offset)
  form.value.reminder_at = toLocalInput(date)
}
async function open() {
  error.value = ''; canDelete.value = false; form.value = blank()
  if (props.name) {
    const [doc, access] = await Promise.all([
      call('frappe.client.get', { doctype: 'DoubleT Appointment', name: props.name }),
      call('frappe.client.get_doc_permissions', { doctype: 'DoubleT Appointment', docname: props.name }),
    ])
    form.value = { ...doc, starts_on: toInput(doc.starts_on), ends_on: toInput(doc.ends_on), reminder_at: toInput(doc.reminder_at) }
    canDelete.value = Boolean(access?.permissions?.delete)
  } else {
    const defaults = await call('doublet_crm.doublet_crm.doctype.doublet_appointment.doublet_appointment.get_appointment_defaults')
    if (!props.defaults.starts_on) form.value.starts_on = toInput(defaults.starts_on)
    if (!props.defaults.ends_on) form.value.ends_on = toInput(defaults.ends_on)
  }
}
async function save() {
  if (saving.value) return
  if (!form.value.title?.trim() || !form.value.starts_on || !form.value.ends_on || !form.value.assigned_to) { error.value = __('Complete the required appointment fields.'); return }
  if (new Date(form.value.ends_on) < new Date(form.value.starts_on)) { error.value = __('End time cannot be before start time.'); return }
  if (form.value.reminder_at && new Date(form.value.reminder_at) > new Date(form.value.starts_on)) { error.value = __('Reminder time cannot be after the appointment start time.'); return }
  saving.value = true; error.value = ''
  const data = { ...form.value, title: form.value.title.trim(), starts_on: toServer(form.value.starts_on), ends_on: toServer(form.value.ends_on), reminder_at: toServer(form.value.reminder_at), reference_docname: form.value.reference_doctype ? form.value.reference_docname : '' }
  try {
    const result = props.name
      ? await call('frappe.client.save', { doc: data })
      : await call('frappe.client.insert', { doc: { ...data, doctype: 'DoubleT Appointment' } })
    show.value = false; emit('saved', result)
  } catch (e) { error.value = message(e) } finally { saving.value = false }
}
async function remove() {
  if (!canDelete.value || saving.value || !(await appConfirm(__('Delete this appointment?')))) return
  saving.value = true
  try { await call('frappe.client.delete', { doctype: 'DoubleT Appointment', name: props.name }); show.value = false; emit('deleted', props.name) }
  catch (e) { error.value = message(e) } finally { saving.value = false }
}
watch(show, value => { if (value) open().catch(e => { error.value = message(e) }) })
watch(() => [form.value.starts_on, form.value.reminder_type], updateRelativeReminder)
</script>
