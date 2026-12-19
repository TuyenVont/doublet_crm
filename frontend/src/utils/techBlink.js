/**
 * Lightweight passive event-delegation helper for Tech Signal Blink-Blink micro-interactions.
 * Only attaches/removes transient CSS animation classes (.dt-blink-active / .dt-blink-toggle)
 * without calling preventDefault(), stopPropagation(), or touching Vue component state.
 */

export const BLINK_ACTIVE_CLASS = 'dt-blink-active'
export const BLINK_TOGGLE_CLASS = 'dt-blink-toggle'
export const BLINK_DURATION_MS = 420

const TOGGLE_SELECTOR = [
  'input[type="checkbox"]',
  'input[type="radio"]',
  '[role="switch"]',
  '[role="checkbox"]',
  '[role="menuitemcheckbox"]',
  '[role="menuitemradio"]',
].join(', ')

const SELECT_SELECTOR = [
  '[role="tab"]',
  '[data-slot="tab-button"]',
  '[aria-pressed]',
  '[aria-selected]',
  '[aria-current="page"]',
  '[role="option"]',
  '[role="group"] button',
  '#app > div.flex.h-screen > div.shrink-0:first-child nav > button',
  '#app > div.flex.h-screen > div.shrink-0:first-child #notifications-btn',
].join(', ')

const activeTimers = new WeakMap()
const boundDocuments = new WeakMap()

function isDisabledElement(el) {
  if (!el) return true
  if (el.disabled === true) return true
  if (typeof el.getAttribute === 'function') {
    if (el.getAttribute('aria-disabled') === 'true') return true
    if (el.getAttribute('data-disabled') !== null) return true
  }
  return false
}

function prefersReducedMotion(doc) {
  const win = doc?.defaultView || (typeof window !== 'undefined' ? window : null)
  return Boolean(win?.matchMedia?.('(prefers-reduced-motion: reduce)')?.matches)
}

/**
 * Resolves the interactive control to receive the blink pulse from an event target.
 * Returns `{ element, className }` or `null`.
 */
export function resolveBlinkTarget(rawTarget, eventType = 'click') {
  if (!rawTarget || typeof rawTarget.closest !== 'function') return null
  if (
    rawTarget.closest(
      '[data-no-blink="true"], .dt-no-blink, .brand-logo, [data-brand-logo]',
    )
  ) {
    return null
  }

  if (eventType === 'change') {
    const input = rawTarget.closest('input[type="checkbox"], input[type="radio"]')
    if (!input || isDisabledElement(input)) return null
    const classList = input.classList
    const isVisuallyHidden =
      classList?.contains?.('sr-only') || classList?.contains?.('opacity-0')
    const visualTarget = isVisuallyHidden
      ? input.closest('label, [role="switch"], [role="checkbox"]') || input
      : input
    return { element: visualTarget, className: BLINK_TOGGLE_CLASS }
  }

  // Let native checkbox/radio pulses fire once on `change` (including label clicks).
  const nativeToggle = rawTarget.closest('input[type="checkbox"], input[type="radio"]')
  if (nativeToggle) return null
  const wrappingLabel = rawTarget.closest('label')
  if (
    wrappingLabel &&
    typeof wrappingLabel.querySelector === 'function' &&
    wrappingLabel.querySelector('input[type="checkbox"], input[type="radio"]')
  ) {
    return null
  }

  const toggleEl = rawTarget.closest(TOGGLE_SELECTOR)
  if (toggleEl) {
    if (isDisabledElement(toggleEl)) return null
    return { element: toggleEl, className: BLINK_TOGGLE_CLASS }
  }

  const selectEl = rawTarget.closest(SELECT_SELECTOR)
  if (selectEl) {
    if (isDisabledElement(selectEl)) return null
    // Compact square icon-only step checkboxes use toggle pulse
    const isStepCheck =
      selectEl.hasAttribute?.('aria-pressed') &&
      selectEl.classList?.contains?.('size-4')
    return {
      element: selectEl,
      className: isStepCheck ? BLINK_TOGGLE_CLASS : BLINK_ACTIVE_CLASS,
    }
  }

  return null
}

/**
 * Applies the blink class with reflow reset on rapid consecutive taps and auto-cleans after 420ms.
 */
export function triggerTechBlink(
  element,
  className = BLINK_ACTIVE_CLASS,
  durationMs = BLINK_DURATION_MS,
) {
  if (!element || !element.classList) return null

  const existingTimer = activeTimers.get(element)
  if (existingTimer) {
    clearTimeout(existingTimer)
    activeTimers.delete(element)
  }

  element.classList.remove(BLINK_ACTIVE_CLASS, BLINK_TOGGLE_CLASS)
  // Force synchronous reflow so rapid consecutive clicks replay the 2-beat pulse cleanly
  void element.offsetWidth
  element.classList.add(className)

  const timer = setTimeout(() => {
    element.classList.remove(BLINK_ACTIVE_CLASS, BLINK_TOGGLE_CLASS)
    activeTimers.delete(element)
  }, durationMs)

  activeTimers.set(element, timer)
  return timer
}

/**
 * Registers passive document-level listeners once per document.
 */
export function initTechBlink(doc = typeof document !== 'undefined' ? document : null) {
  if (!doc || typeof doc.addEventListener !== 'function') {
    return () => {}
  }

  const existingCleanup = boundDocuments.get(doc)
  if (existingCleanup) return existingCleanup

  const onClick = (event) => {
    if (prefersReducedMotion(doc)) return
    const resolved = resolveBlinkTarget(event?.target, 'click')
    if (resolved) {
      triggerTechBlink(resolved.element, resolved.className)
    }
  }

  const onChange = (event) => {
    if (prefersReducedMotion(doc)) return
    const resolved = resolveBlinkTarget(event?.target, 'change')
    if (resolved) {
      triggerTechBlink(resolved.element, resolved.className)
    }
  }

  doc.addEventListener('click', onClick, { passive: true })
  doc.addEventListener('change', onChange, { passive: true })

  const cleanup = () => {
    doc.removeEventListener('click', onClick)
    doc.removeEventListener('change', onChange)
    boundDocuments.delete(doc)
  }

  boundDocuments.set(doc, cleanup)
  return cleanup
}
