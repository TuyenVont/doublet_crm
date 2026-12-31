import { reactive } from 'vue'

export const dialogState = reactive({
  open: false,
  mode: 'confirm', // 'confirm' | 'prompt'
  title: '',
  message: '',
  placeholder: '',
  inputValue: '',
  confirmLabel: '',
  cancelLabel: '',
  theme: 'gray', // 'gray' | 'red'
  resolve: null,
})

function closeWith(value) {
  const resolver = dialogState.resolve
  dialogState.resolve = null
  dialogState.open = false
  if (typeof resolver === 'function') resolver(value)
}

export function resolveAppDialog(confirmed) {
  if (dialogState.mode === 'prompt') {
    closeWith(confirmed ? dialogState.inputValue.trim() : null)
    return
  }
  closeWith(Boolean(confirmed))
}

export function appConfirm(messageOrOptions, opts = {}) {
  const options = typeof messageOrOptions === 'string'
    ? { message: messageOrOptions, ...opts }
    : (messageOrOptions || {})
  return new Promise((resolve) => {
    dialogState.mode = 'confirm'
    dialogState.title = options.title || __('Confirm')
    dialogState.message = options.message || ''
    dialogState.placeholder = ''
    dialogState.inputValue = ''
    dialogState.confirmLabel = options.confirmLabel || __('Confirm')
    dialogState.cancelLabel = options.cancelLabel || __('Cancel')
    dialogState.theme = options.theme || 'red'
    dialogState.resolve = resolve
    dialogState.open = true
  })
}

export function appPrompt(titleOrOptions, opts = {}) {
  const options = typeof titleOrOptions === 'string'
    ? { title: titleOrOptions, ...opts }
    : (titleOrOptions || {})
  return new Promise((resolve) => {
    dialogState.mode = 'prompt'
    dialogState.title = options.title || __('Enter value')
    dialogState.message = options.message || ''
    dialogState.placeholder = options.placeholder || ''
    dialogState.inputValue = options.defaultValue || ''
    dialogState.confirmLabel = options.confirmLabel || __('Save')
    dialogState.cancelLabel = options.cancelLabel || __('Cancel')
    dialogState.theme = options.theme || 'gray'
    dialogState.resolve = resolve
    dialogState.open = true
  })
}
