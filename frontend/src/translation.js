import { getConfig } from 'frappe-ui'

export default function translationPlugin(app) {
  app.config.globalProperties.__ = translate
  window.__ = translate
}

function format(message, replace) {
  if (!replace) return message
  return message.replace(/{(\d+)}/g, function (match, number) {
    return typeof replace[number] != 'undefined' ? replace[number] : match
  })
}

export function translateMessage(
  message,
  replace,
  context = null,
  translatedMessages = {},
) {
  if (message === null || message === undefined) return ''
  const keyText = String(message)
  const dict = translatedMessages || {}
  let translatedMessage = ''

  if (context) {
    const key = `${keyText}:${context}`
    if (dict[key]) {
      translatedMessage = dict[key]
    }
  }

  if (!translatedMessage) {
    translatedMessage = dict[keyText] || keyText
  }

  const hasPlaceholders = /{\d+}/.test(translatedMessage)
  if (!hasPlaceholders) {
    return translatedMessage
  }

  return format(translatedMessage, replace)
}

export function translate(message, replace, context = null) {
  const bootMessages =
    typeof window !== 'undefined' && window.translated_messages
      ? window.translated_messages
      : {}
  let translatedMessages = getConfig('translatedMessages')
  if (!translatedMessages || Object.keys(translatedMessages).length === 0) {
    translatedMessages = bootMessages
  }
  return translateMessage(message, replace, context, translatedMessages)
}
