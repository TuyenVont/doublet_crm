import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'

import {
  BLINK_ACTIVE_CLASS,
  BLINK_DURATION_MS,
  BLINK_TOGGLE_CLASS,
  initTechBlink,
  resolveBlinkTarget,
  triggerTechBlink,
} from '../src/utils/techBlink.js'

const themeCss = readFileSync(
  new URL('../src/styles/doublet-theme.css', import.meta.url),
  'utf8',
)
const mainJs = readFileSync(
  new URL('../src/main.js', import.meta.url),
  'utf8',
)

function createMockClassList(initial = []) {
  const set = new Set(initial)
  return {
    add(...tokens) {
      for (const t of tokens) set.add(t)
    },
    remove(...tokens) {
      for (const t of tokens) set.delete(t)
    },
    contains(token) {
      return set.has(token)
    },
    toArray() {
      return [...set]
    },
  }
}

function createMockElement({
  attrs = {},
  classes = [],
  disabled = false,
  matchesMap = {},
  queryMap = {},
} = {}) {
  const classList = createMockClassList(classes)
  let offsetReads = 0
  const el = {
    disabled,
    classList,
    get offsetWidth() {
      offsetReads += 1
      return 120
    },
    getOffsetReads() {
      return offsetReads
    },
    getAttribute(name) {
      return Object.prototype.hasOwnProperty.call(attrs, name) ? attrs[name] : null
    },
    hasAttribute(name) {
      return Object.prototype.hasOwnProperty.call(attrs, name)
    },
    querySelector(selector) {
      for (const [key, val] of Object.entries(queryMap)) {
        if (selector.includes(key)) return val
      }
      return null
    },
    closest(selector) {
      for (const [key, target] of Object.entries(matchesMap)) {
        if (selector.includes(key)) return target === 'self' ? el : target
      }
      return null
    },
  }
  return el
}

test('main.js imports doublet-theme.css after index.css and initializes techBlink', () => {
  const indexCssPos = mainJs.indexOf("import './index.css'")
  const themeCssPos = mainJs.indexOf("import './styles/doublet-theme.css'")
  assert.ok(indexCssPos !== -1, 'main.js must import ./index.css')
  assert.ok(themeCssPos > indexCssPos, 'doublet-theme.css must load after index.css')
  assert.match(mainJs, /initTechBlink\(\)/)
})

test('doublet-theme.css defines all 5 brand colors, Periwinkle canvas, gradient bar, solid overlays, and blink keyframes', () => {
  for (const hex of ['#0B0F14', '#0B1A5C', '#2F5BFF', '#D4F53C', '#FFFFFF']) {
    assert.ok(
      themeCss.includes(hex),
      `Expected doublet-theme.css to include brand color ${hex}`,
    )
  }

  assert.match(themeCss, /--dt-ink:\s*#0B0F14/i)
  assert.match(themeCss, /--dt-navy:\s*#0B1A5C/i)
  assert.match(themeCss, /--dt-royal:\s*#2F5BFF/i)
  assert.match(themeCss, /--dt-lime:\s*#D4F53C/i)
  assert.match(themeCss, /--dt-white:\s*#FFFFFF/i)
  assert.match(themeCss, /--dt-periwinkle:\s*#EEF2FF/i)
  assert.match(
    themeCss,
    /--dt-gradient-bar:\s*linear-gradient\(90deg,\s*#0B1A5C\s+0%,\s*#2F5BFF\s+62%,\s*#D4F53C\s+100%\)/i,
  )

  // Solid white guarantee for modals, popovers, menus, and autocompletes
  assert.match(themeCss, /background-color:\s*#FFFFFF\s*!important/i)

  // Hard contrast rule: Ink Black text on Signal Lime badges
  assert.match(
    themeCss,
    /\.dt-badge-lime\s*\{[^}]*background-color:\s*var\(--dt-lime\)\s*!important;[^}]*color:\s*var\(--dt-ink\)\s*!important;/s,
  )

  // Keyframes & reduced motion support
  assert.match(themeCss, /@keyframes\s+dt-tech-blink-select\b/)
  assert.match(themeCss, /@keyframes\s+dt-tech-blink-toggle\b/)
  assert.match(themeCss, /@keyframes\s+dt-live-dot-pulse\b/)
  assert.match(themeCss, /@media\s*\(\s*prefers-reduced-motion:\s*reduce\s*\)/)

  // Keyframes must never animate layout-shifting geometry properties
  const keyframeBlocks = themeCss.slice(themeCss.indexOf('@keyframes dt-tech-blink-select'))
  assert.doesNotMatch(
    keyframeBlocks,
    /\b(?:width|height|margin|padding|border-width)\s*:/,
  )
})

test('resolveBlinkTarget classifies switches, checkboxes, tabs, pills, and ignores disabled elements', () => {
  const checkbox = createMockElement({
    matchesMap: { 'input[type="checkbox"]': 'self' },
  })
  // Native checkbox skips click (to avoid double firing) and triggers once on change
  assert.equal(resolveBlinkTarget(checkbox, 'click'), null)
  assert.deepEqual(resolveBlinkTarget(checkbox, 'change'), {
    element: checkbox,
    className: BLINK_TOGGLE_CLASS,
  })

  const switchBtn = createMockElement({
    matchesMap: { '[role="switch"]': 'self' },
  })
  assert.deepEqual(resolveBlinkTarget(switchBtn, 'click'), {
    element: switchBtn,
    className: BLINK_TOGGLE_CLASS,
  })

  const filterPill = createMockElement({
    attrs: { 'aria-pressed': 'true' },
    matchesMap: { '[aria-pressed]': 'self' },
  })
  assert.deepEqual(resolveBlinkTarget(filterPill, 'click'), {
    element: filterPill,
    className: BLINK_ACTIVE_CLASS,
  })

  const disabledTab = createMockElement({
    disabled: true,
    matchesMap: { '[role="tab"]': 'self' },
  })
  assert.equal(resolveBlinkTarget(disabledTab, 'click'), null)
})

test('triggerTechBlink and initTechBlink attach/remove classes cleanly, reset reflow, and never block events', async () => {
  const pill = createMockElement({
    attrs: { 'aria-pressed': 'false' },
    matchesMap: { '[aria-pressed]': 'self' },
  })

  assert.equal(BLINK_DURATION_MS, 420)
  triggerTechBlink(pill, BLINK_ACTIVE_CLASS, 25)
  assert.equal(pill.classList.contains(BLINK_ACTIVE_CLASS), true)
  const firstReflows = pill.getOffsetReads()
  assert.ok(firstReflows >= 1)

  // Consecutive rapid tap resets reflow and keeps class active
  triggerTechBlink(pill, BLINK_ACTIVE_CLASS, 25)
  assert.ok(pill.getOffsetReads() > firstReflows)
  assert.equal(pill.classList.contains(BLINK_ACTIVE_CLASS), true)

  await new Promise((resolve) => setTimeout(resolve, 40))
  assert.equal(pill.classList.contains(BLINK_ACTIVE_CLASS), false)

  // Verify passive document event delegation never calls preventDefault or stopPropagation
  const listeners = new Map()
  const listenerOptions = new Map()
  const mockDoc = {
    defaultView: {
      matchMedia: () => ({ matches: false }),
    },
    addEventListener(type, fn, opts) {
      listeners.set(type, fn)
      listenerOptions.set(type, opts)
    },
    removeEventListener(type, fn) {
      if (listeners.get(type) === fn) listeners.delete(type)
    },
  }

  const dispose = initTechBlink(mockDoc)
  assert.deepEqual(listenerOptions.get('click'), { passive: true })
  assert.deepEqual(listenerOptions.get('change'), { passive: true })

  let prevented = false
  let stopped = false
  const clickEvent = {
    target: pill,
    preventDefault() {
      prevented = true
    },
    stopPropagation() {
      stopped = true
    },
  }

  listeners.get('click')(clickEvent)
  assert.equal(prevented, false)
  assert.equal(stopped, false)
  assert.equal(pill.classList.contains(BLINK_ACTIVE_CLASS), true)

  dispose()
  assert.equal(listeners.size, 0)
})
