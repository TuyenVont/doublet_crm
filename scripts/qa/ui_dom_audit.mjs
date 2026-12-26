#!/usr/bin/env node
/**
 * DoubleT CRM — Real DOM UI Audit (Chrome Headless CDP, Read-Only)
 *
 * Uses local Google Chrome (`--headless=new`) + native Node.js 24 WebSocket/fetch.
 * NEVER clicks Save / Delete / Submit — strictly read-only inspection.
 *
 * Usage:
 *   DOUBLET_AUDIT_SID=<sid> node scripts/qa/ui_dom_audit.mjs [--base=http://doublet.localhost:8000] [--out=report.json]
 *   DOUBLET_AUDIT_USER=Administrator DOUBLET_AUDIT_PASS=<pw> node scripts/qa/ui_dom_audit.mjs
 */

import { spawn } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

const args = Object.fromEntries(
  process.argv.slice(2).map((a) => {
    const m = a.match(/^--([^=]+)(?:=(.*))?$/)
    return m ? [m[1], m[2] ?? true] : [a, true]
  })
)

const BASE_URL = String(args.base || process.env.DOUBLET_AUDIT_BASE || 'http://doublet.localhost:8000').replace(/\/$/, '')
const APP_PREFIX = '/doublet-crm'
const OUT_FILE = args.out ? path.resolve(String(args.out)) : null
const CHROME_CANDIDATES = [
  process.env.CHROME_PATH,
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
  '/usr/bin/chromium-browser',
].filter(Boolean)

const CHROME_BIN = CHROME_CANDIDATES.find((p) => fs.existsSync(p))
if (!CHROME_BIN) {
  console.error('Chrome binary not found. Set CHROME_PATH env var.')
  process.exit(2)
}

const ROUTES_DESKTOP = [
  { path: '/dashboard', kind: 'dashboard', name: 'Dashboard' },
  { path: '/sales-targets', kind: 'table', name: 'Sales Targets' },
  { path: '/reports', kind: 'reports', name: 'Reports' },
  { path: '/reports/smart-insights', kind: 'reports', name: 'Smart Insights' },
  { path: '/leads', kind: 'list', name: 'Leads', entity: 'lead', modalBtn: 'Tạo' },
  { path: '/deals', kind: 'list', name: 'Deals', entity: 'deal' },
  { path: '/deals/new', kind: 'form', name: 'Deal Create' },
  { path: '/contacts', kind: 'list', name: 'Contacts', entity: 'contact', modalBtn: 'Tạo' },
  { path: '/companies', kind: 'list', name: 'Companies', entity: 'company', modalBtn: 'Tạo' },
  { path: '/campaigns', kind: 'table', name: 'Campaigns', modalBtn: 'Tạo' },
  { path: '/tasks', kind: 'page', name: 'Tasks', modalBtn: 'Tạo' },
  { path: '/appointments', kind: 'page', name: 'Appointments', modalBtn: 'Tạo' },
  { path: '/notes', kind: 'page', name: 'Notes' },
  { path: '/products', kind: 'table', name: 'Products', modalBtn: 'Tạo' },
  { path: '/products/categories', kind: 'table', name: 'Product Categories', modalBtn: 'Tạo' },
  { path: '/price-lists', kind: 'table', name: 'Price Lists', modalBtn: 'Tạo' },
  { path: '/quotations', kind: 'table', name: 'Quotations' },
  { path: '/quotations/new', kind: 'form', name: 'Quotation Create' },
  { path: '/quotation-templates', kind: 'table', name: 'Quotation Templates', modalBtn: 'Tạo' },
  { path: '/orders', kind: 'table', name: 'Orders' },
  { path: '/orders/new', kind: 'form', name: 'Order Create' },
  { path: '/contact-center/inbox', kind: 'page', name: 'Inbox' },
  { path: '/contact-center/templates', kind: 'table', name: 'Message Templates' },
  { path: '/contact-center/calls', kind: 'page', name: 'Calls' },
  { path: '/call-logs', kind: 'table', name: 'Call Logs' },
  { path: '/data-hygiene', kind: 'page', name: 'Data Hygiene' },
  { path: '/settings/integrations', kind: 'page', name: 'Integrations Hub' },
  { path: '/settings/integrations/woocommerce', kind: 'settings', name: 'WooCommerce Settings' },
  { path: '/settings/integrations/n8n', kind: 'settings', name: 'n8n Settings' },
  { path: '/settings/integrations/webhooks', kind: 'settings', name: 'Webhooks Settings' },
  { path: '/settings/custom-fields', kind: 'page', name: 'Custom Fields' },
  { path: '/settings/teams', kind: 'page', name: 'Teams Settings' },
  { path: '/settings/stage-playbooks', kind: 'page', name: 'Stage Playbooks' },
  { path: '/settings/lead-assignment-rules', kind: 'page', name: 'Lead Assignment Rules', modalBtn: 'Tạo' },
]

const MOBILE_CHECK_PATHS = [
  '/dashboard',
  '/leads',
  '/deals',
  '/contacts',
  '/companies',
  '/campaigns',
  '/quotations',
  '/orders',
  '/price-lists',
]

const ENGLISH_LEAK_TOKENS = [
  'All Statuses',
  'All Sources',
  'All Categories',
  'All statuses',
  'Qualification',
  'Demo/Making',
  'Proposal/Quotation',
  'Negotiation',
  'Ready to Close',
  'Backlog',
  'In Progress',
  'QUALIFIED',
  'UNQUALIFIED',
  'NURTURE',
  'CONTACTED',
]

class CDPClient {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl)
    this.seq = 1
    this.pending = new Map()
    this.eventHandlers = new Map()
  }

  async connect() {
    await new Promise((resolve, reject) => {
      this.ws.addEventListener('open', resolve, { once: true })
      this.ws.addEventListener('error', reject, { once: true })
    })
    this.ws.addEventListener('message', (evt) => {
      const msg = JSON.parse(String(evt.data))
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id)
        this.pending.delete(msg.id)
        if (msg.error) reject(new Error(msg.error.message || JSON.stringify(msg.error)))
        else resolve(msg.result)
      } else if (msg.method && this.eventHandlers.has(msg.method)) {
        for (const fn of this.eventHandlers.get(msg.method)) fn(msg.params)
      }
    })
  }

  on(method, fn) {
    if (!this.eventHandlers.has(method)) this.eventHandlers.set(method, [])
    this.eventHandlers.get(method).push(fn)
  }

  send(method, params = {}) {
    const id = this.seq++
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject })
      this.ws.send(JSON.stringify({ id, method, params }))
    })
  }

  async eval(expression) {
    const res = await this.send('Runtime.evaluate', {
      expression,
      returnByValue: true,
      awaitPromise: true,
    })
    if (res.exceptionDetails) {
      throw new Error(res.exceptionDetails.text || 'Eval exception')
    }
    return res.result?.value
  }

  close() {
    try {
      this.ws.close()
    } catch {}
  }
}

async function launchChrome() {
  const userDataDir = fs.mkdtempSync(path.join(os.tmpdir(), 'doublet-ui-audit-'))
  const proc = spawn(
    CHROME_BIN,
    [
      '--headless=new',
      '--disable-gpu',
      '--no-first-run',
      '--no-default-browser-check',
      '--disable-dev-shm-usage',
      '--window-size=1440,900',
      '--remote-debugging-port=0',
      `--user-data-dir=${userDataDir}`,
      'about:blank',
    ],
    { stdio: ['ignore', 'ignore', 'pipe'] }
  )

  const wsEndpoint = await new Promise((resolve, reject) => {
    const timeout = setTimeout(() => reject(new Error('Chrome DevTools startup timeout')), 15000)
    let buf = ''
    proc.stderr.on('data', (chunk) => {
      buf += chunk.toString()
      const m = buf.match(/DevTools listening on (ws:\/\/[^\s]+)/)
      if (m) {
        clearTimeout(timeout)
        resolve(m[1])
      }
    })
    proc.on('exit', (code) => {
      clearTimeout(timeout)
      reject(new Error(`Chrome exited early (${code}): ${buf}`))
    })
  })

  const port = new URL(wsEndpoint).port
  const targets = await fetch(`http://127.0.0.1:${port}/json/list`).then((r) => r.json())
  const pageTarget = targets.find((t) => t.type === 'page') || targets[0]
  const cdp = new CDPClient(pageTarget.webSocketDebuggerUrl)
  await cdp.connect()

  const cleanup = () => {
    cdp.close()
    try {
      proc.kill()
    } catch {}
    try {
      fs.rmSync(userDataDir, { recursive: true, force: true })
    } catch {}
  }

  return { cdp, cleanup }
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

async function waitForAppReady(cdp, timeoutMs = 12000) {
  const start = Date.now()
  while (Date.now() - start < timeoutMs) {
    const state = await cdp
      .eval(`({
        ready: document.readyState,
        textLen: (document.body?.innerText || '').trim().length,
        spinners: document.querySelectorAll('.animate-spin').length
      })`)
      .catch(() => null)
    if (state && state.ready === 'complete' && state.textLen > 20 && state.spinners === 0) {
      await sleep(450)
      return
    }
    await sleep(300)
  }
  await sleep(600)
}

async function auditCurrentPage(cdp, route, viewport) {
  const findings = []
  const add = (rule, message, detail = '') => {
    findings.push({ route: route.path, name: route.name, viewport, rule, message, detail })
  }

  const probe = await cdp.eval(`(() => {
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const isVisible = (el) => {
      if (!el) return false;
      const st = getComputedStyle(el);
      if (st.display === 'none' || st.visibility === 'hidden' || Number(st.opacity) === 0) return false;
      const r = el.getBoundingClientRect();
      return r.width > 0 && r.height > 0;
    };

    // 1. Horizontal overflow
    const docOverflow = document.documentElement.scrollWidth > vw + 2;
    const docScrollWidth = document.documentElement.scrollWidth;

    // 2. Native date/datetime-local inputs
    const nativeDateInputs = [...document.querySelectorAll('input[type="date"], input[type="datetime-local"]')]
      .filter(isVisible)
      .map((el) => ({ name: el.name || el.getAttribute('aria-label') || el.placeholder || el.type, type: el.type }));

    // 3. Currency / numeric inputs with visible spinner
    const spinnerCurrencyInputs = [...document.querySelectorAll('input[type="number"]')]
      .filter(isVisible)
      .filter((el) => {
        const ctx = (el.className + ' ' + (el.name || '') + ' ' + (el.placeholder || '') + ' ' + (el.getAttribute('aria-label') || '') + ' ' + (el.step || '')).toLowerCase();
        const isMoney = /(price|amount|budget|cost|rate|value|target|revenue|currency|discount|total|subtotal|tax|0\.01|any)/.test(ctx);
        if (!isMoney) return false;
        const st = getComputedStyle(el);
        const mozHidden = st.MozAppearance === 'textfield' || st.appearance === 'textfield';
        const hasClass = el.classList.contains('dt-currency-input') || !!el.closest('.dt-currency-input');
        return !hasClass && !mozHidden;
      })
      .map((el) => el.name || el.placeholder || el.className.slice(0, 40));

    // 4. Footer "Đã hiển thị" visibility & uniqueness (UI-29)
    const allEls = [...document.querySelectorAll('div, span, p, footer')];
    const footerEls = allEls.filter((el) => {
      const t = (el.textContent || '').trim();
      return el.children.length === 0 && /^Đã hiển thị\\s+\\d+/i.test(t) && isVisible(el);
    });
    const footerEl = footerEls[0] || null;
    const footerCount = footerEls.length;
    let footer = null;
    if (footerEl) {
      const r = footerEl.getBoundingClientRect();
      footer = {
        text: footerEl.textContent.trim().slice(0, 60),
        top: Math.round(r.top),
        bottom: Math.round(r.bottom),
        height: Math.round(r.height),
        clippedByViewport: r.bottom > vh + 2,
      };
    }
    const rowCount = document.querySelectorAll('tbody tr, .list-row-container, [data-list-row]').length;

    // 4b. Raw micro-seconds (.xxxxxx) or leaked <p> HTML tag in visible body text (UI-28, UI-34)
    const rawMicrosec = /\\.\\d{6}/.test(document.body?.innerText || '');
    const rawHtmlTag = /<p[\\s>][\\s\\S]{0,120}<\\/p>/i.test(document.body?.innerText || '');

    // 5. Table headers wrapping vertically
    const wrappedHeaders = [...document.querySelectorAll('thead th')]
      .filter(isVisible)
      .map((el) => ({ text: el.innerText.trim().slice(0, 40), h: Math.round(el.getBoundingClientRect().height), ws: getComputedStyle(el).whiteSpace }))
      .filter((x) => x.text && x.h > 44);

    // 6. 00:00:00 leaked in table cells
    const zeroTimeCells = [...document.querySelectorAll('tbody td')]
      .filter(isVisible)
      .map((el) => el.innerText.trim())
      .filter((t) => /\\b00:00:00\\b/.test(t))
      .slice(0, 5);

    // 7. Resize handles present
    const resizeHandles = [...document.querySelectorAll('.dt-col-resizer, [class*="cursor-col-resize"], [data-resize-handle]')].filter(isVisible);
    const firstHandleRect = resizeHandles[0] ? (() => {
      const r = resizeHandles[0].getBoundingClientRect();
      return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
    })() : null;
    const firstHeaderWidth = (() => {
      const h = document.querySelector('thead th, [data-list-header] > div');
      return h ? Math.round(h.getBoundingClientRect().width) : 0;
    })();

    // 8. Wrapped badges/pills
    const wrappedBadges = [...document.querySelectorAll('.rounded-full, [data-badge]')]
      .filter(isVisible)
      .filter((el) => {
        const t = el.innerText.trim();
        if (!t || t.length > 40 || t.includes('\\n')) return false;
        const r = el.getBoundingClientRect();
        if (t.length <= 2 && Math.abs(r.width - r.height) <= 6) return false; // skip square avatars
        return r.height > 32 && r.width < 260 && el.querySelectorAll('svg, img, button, input').length === 0;
      })
      .map((el) => ({ text: el.innerText.trim().slice(0, 35), h: Math.round(el.getBoundingClientRect().height) }))
      .slice(0, 6);

    // 9. Breadcrumb duplicate check
    const headerText = (document.querySelector('header')?.innerText || '').trim();
    const dupBreadcrumb = /([^/\\n]+)\\s*\\/\\s*Tất cả\\s+\\1/i.test(headerText);

    // 10. Detail page back link + default tab
    const activeTab = document.querySelector('[role="tab"][aria-selected="true"]')?.innerText?.trim() || '';
    const hiddenTabScroll = [...document.querySelectorAll('[role="tablist"]')].some((el) => {
      return el.className && /scrollbar.*h-0|scrollbar-none/.test(String(el.className));
    });
    const backLinkExists = !!document.querySelector('header a[href*="/doublet-crm/"], header button[aria-label*="Back"], header button[title*="Quay lại"]');

    // 11. Leaked chevron-right accordions
    const badChevrons = [...document.querySelectorAll('button .lucide-chevron-right, [data-accordion] .lucide-chevron-right')]
      .filter(isVisible).length;

    // 12. Invisible text buttons (color === bg)
    const invisibleButtons = [...document.querySelectorAll('button')]
      .filter(isVisible)
      .filter((btn) => {
        const t = (btn.innerText || '').trim();
        if (!t) return false;
        const st = getComputedStyle(btn);
        if (st.color === st.backgroundColor && !st.backgroundColor.endsWith(', 0)') && st.backgroundColor !== 'transparent') {
          return true;
        }
        return false;
      })
      .map((b) => b.innerText.trim().slice(0, 30));

    // 13. English leak scan (exact visible token check)
    const bodyText = document.body?.innerText || '';
    const optionTexts = [...document.querySelectorAll('option')].map((o) => o.textContent.trim());
    const combinedText = bodyText + '\\n' + optionTexts.join('\\n');

    // 14. Clear button label inside bulk / assign
    const badClearButtons = [...document.querySelectorAll('button')]
      .filter(isVisible)
      .filter((b) => b.innerText.trim() === 'Clear')
      .map((b) => b.innerText.trim());

    // 15. Native <select> check
    const rawSelects = [...document.querySelectorAll('select')]
      .filter(isVisible)
      .filter((s) => !s.classList.contains('dt-filter-select'))
      .map((s) => s.name || s.id || s.className.slice(0, 30));

    return {
      vw,
      vh,
      docOverflow,
      docScrollWidth,
      nativeDateInputs,
      spinnerCurrencyInputs,
      footer,
      footerCount,
      rawMicrosec,
      rawHtmlTag,
      rowCount,
      wrappedHeaders,
      zeroTimeCells,
      resizeHandleCount: resizeHandles.length,
      firstHandleRect,
      firstHeaderWidth,
      wrappedBadges,
      dupBreadcrumb,
      headerText: headerText.slice(0, 80),
      activeTab,
      hiddenTabScroll,
      backLinkExists,
      badChevrons,
      invisibleButtons,
      combinedText,
      badClearButtons,
      rawSelects,
    };
  })()`)

  if (!probe) {
    add('SYSTEM', 'Failed to evaluate DOM probe')
    return findings
  }

  if (probe.docOverflow) {
    add('G7-OVERFLOW', `Horizontal overflow: scrollWidth=${probe.docScrollWidth} > viewport=${probe.vw}`)
  }
  if (probe.nativeDateInputs.length > 0) {
    add('G5-DATEPICKER', `Found ${probe.nativeDateInputs.length} native date/datetime input(s)`, JSON.stringify(probe.nativeDateInputs.slice(0, 4)))
  }
  if (probe.spinnerCurrencyInputs.length > 0) {
    add('G5-CURRENCY', `Found ${probe.spinnerCurrencyInputs.length} currency number input(s) with native spinner`, probe.spinnerCurrencyInputs.join(', '))
  }
  if ((route.kind === 'list' || route.kind === 'table') && viewport === '1440x900' && probe.rowCount > 0) {
    if (!probe.footer) {
      add('G3-FOOTER', `Missing visible footer "Đã hiển thị X/Y..." (rows=${probe.rowCount})`)
    } else if (probe.footer.clippedByViewport) {
      add('G3-FOOTER', `Footer clipped outside viewport: bottom=${probe.footer.bottom} > vh=${probe.vh}`, probe.footer.text)
    } else if (probe.footerCount > 1) {
      add('G3-FOOTER-DUP', `Duplicate footer count: found ${probe.footerCount} visible "Đã hiển thị" footers`)
    }
  }
  if (probe.rawMicrosec) {
    add('G3-MICROSEC', `Visible text leaks raw micro-seconds (.xxxxxx)`)
  }
  if (probe.rawHtmlTag) {
    add('G7-RAW-HTML', `Visible text leaks raw <p>...</p> HTML tag`)
  }
  if (viewport === '1440x900' && probe.wrappedHeaders.length > 0) {
    add('G3-TH-WRAP', `Table header wraps vertically (>44px)`, JSON.stringify(probe.wrappedHeaders))
  }
  if (probe.zeroTimeCells.length > 0) {
    add('G3-ZERO-TIME', `Table cell leaks "00:00:00"`, probe.zeroTimeCells.join(' | '))
  }
  if (route.kind === 'list' && viewport === '1440x900' && probe.rowCount > 0 && probe.resizeHandleCount === 0) {
    add('G3-RESIZE', `No visible column resize handles on list view`)
  }
  if (probe.wrappedBadges.length > 0) {
    add('G4-BADGE-WRAP', `Badge wraps onto 2+ lines`, JSON.stringify(probe.wrappedBadges))
  }
  if (probe.dupBreadcrumb) {
    add('G6-BREADCRUMB', `Duplicate breadcrumb wording`, probe.headerText)
  }
  if (route.kind === 'detail' && !probe.backLinkExists) {
    add('G6-BACK', `Detail page missing back/breadcrumb link in header`)
  }
  if (route.kind === 'detail' && route.entity === 'lead' && /zalo\s*oa/i.test(probe.activeTab)) {
    add('G6-DEFAULT-TAB', `Lead detail defaulted to Zalo OA tab without #hash`)
  }
  if (probe.hiddenTabScroll) {
    add('G6-TAB-SCROLL', `Tablist hides horizontal scrollbar`)
  }
  if (probe.badChevrons > 0) {
    add('G6-CHEVRON', `Found ${probe.badChevrons} accordion button(s) using chevron-right`)
  }
  if (probe.invisibleButtons.length > 0) {
    add('G2-BTN-CONTRAST', `Buttons with invisible text (color===bg)`, probe.invisibleButtons.join(', '))
  }
  if (probe.badClearButtons.length > 0) {
    add('G2-CLEAR-LABEL', `Button labeled "Clear" instead of "Bỏ chọn"`)
  }
  if (probe.rawSelects.length > 0) {
    add('G1-SELECT', `Native <select> missing dt-filter-select`, probe.rawSelects.join(', '))
  }

  for (const tok of ENGLISH_LEAK_TOKENS) {
    const escaped = tok.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
    if (new RegExp(`(^|[\\s|,:/()])${escaped}($|[\\s|,:/()])`).test(probe.combinedText)) {
      add('G7-I18N', `Leaked English token "${tok}" in VI UI`)
    }
  }

  // Test interactive modal on desktop (read-only: open -> inspect -> Escape)
  if (route.modalBtn && viewport === '1440x900') {
    const opened = await cdp.eval(`(() => {
      const btn = [...document.querySelectorAll('header button')].find(b => b.innerText.trim().startsWith(${JSON.stringify(route.modalBtn)}));
      if (!btn) return false;
      btn.click();
      return true;
    })()`)
    if (opened) {
      await sleep(500)
      const modalProbe = await cdp.eval(`(() => {
        const isVisible = (el) => {
          const st = getComputedStyle(el);
          if (st.display === 'none' || st.visibility === 'hidden') return false;
          const r = el.getBoundingClientRect();
          return r.width > 0 && r.height > 0;
        };
        const dlg = document.querySelector('[role="dialog"], .fixed.inset-0');
        if (!dlg) return null;
        const nativeDates = [...dlg.querySelectorAll('input[type="date"], input[type="datetime-local"]')].filter(isVisible).length;
        const rawSelects = [...dlg.querySelectorAll('select')].filter(isVisible).filter(s => !s.classList.contains('dt-filter-select')).length;
        const currencySpinners = [...dlg.querySelectorAll('input[type="number"]')].filter(isVisible).filter(el => {
          const ctx = (el.className + ' ' + (el.name || '') + ' ' + (el.placeholder || '')).toLowerCase();
          return /(price|amount|budget|cost|rate|value|target|revenue|currency|discount|total)/.test(ctx) && !el.classList.contains('dt-currency-input');
        }).length;
        return { nativeDates, rawSelects, currencySpinners };
      })()`)
      if (modalProbe) {
        if (modalProbe.nativeDates > 0) add('G5-DATEPICKER-MODAL', `Modal has ${modalProbe.nativeDates} native date input(s)`)
        if (modalProbe.rawSelects > 0) add('G1-SELECT-MODAL', `Modal has ${modalProbe.rawSelects} native <select> missing dt-filter-select`)
        if (modalProbe.currencySpinners > 0) add('G5-CURRENCY-MODAL', `Modal has ${modalProbe.currencySpinners} currency input(s) with native spinner`)
      }
      await cdp.send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Escape', code: 'Escape' })
      await cdp.send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'Escape', code: 'Escape' })
      await sleep(250)
    }
  }

  return findings
}

async function discoverDetailRoutes(cdp) {
  const details = []
  const targets = [
    { list: '/leads', pattern: /\/doublet-crm\/leads\/([^/?#]+)/, entity: 'lead', name: 'Lead Detail' },
    { list: '/deals', pattern: /\/doublet-crm\/deals\/([^/?#]+)/, entity: 'deal', name: 'Deal Detail' },
    { list: '/contacts', pattern: /\/doublet-crm\/contacts\/([^/?#]+)/, entity: 'contact', name: 'Contact Detail' },
    { list: '/companies', pattern: /\/doublet-crm\/companies\/([^/?#]+)/, entity: 'company', name: 'Company Detail' },
  ]
  for (const t of targets) {
    await cdp.send('Page.navigate', { url: `${BASE_URL}${APP_PREFIX}${t.list}` })
    await waitForAppReady(cdp, 9000)
    const href = await cdp.eval(`(() => {
      const links = [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href') || '');
      const hit = links.find(h => ${t.pattern}.test(h) && !/\\/new$/.test(h));
      return hit || null;
    })()`)
    if (href) {
      details.push({ path: href.replace(APP_PREFIX, ''), kind: 'detail', entity: t.entity, name: t.name })
    }
  }
  return details
}

async function main() {
  const { cdp, cleanup } = await launchChrome()
  const allFindings = []
  const consoleErrors = []

  try {
    await cdp.send('Page.enable')
    await cdp.send('Network.enable')
    await cdp.send('Runtime.enable')
    await cdp.send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false })

    cdp.on('Runtime.exceptionThrown', (p) => {
      consoleErrors.push(p.exceptionDetails?.text || 'Uncaught exception')
    })

    // Auth
    const sid = process.env.DOUBLET_AUDIT_SID
    if (sid) {
      await cdp.send('Network.setCookie', {
        name: 'sid',
        value: sid,
        url: BASE_URL,
        httpOnly: false,
        sameSite: 'Lax',
      })
    } else if (process.env.DOUBLET_AUDIT_USER && process.env.DOUBLET_AUDIT_PASS) {
      await cdp.send('Page.navigate', { url: `${BASE_URL}/login` })
      await sleep(1000)
      await cdp.eval(`(() => {
        fetch('/api/method/login', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            usr: ${JSON.stringify(process.env.DOUBLET_AUDIT_USER)},
            pwd: ${JSON.stringify(process.env.DOUBLET_AUDIT_PASS)}
          })
        });
      })()`)
      await sleep(1500)
    } else {
      console.error('Provide DOUBLET_AUDIT_SID or DOUBLET_AUDIT_USER + DOUBLET_AUDIT_PASS.')
      process.exit(2)
    }

    // Desktop pass across all routes
    for (const route of ROUTES_DESKTOP) {
      await cdp.send('Page.navigate', { url: `${BASE_URL}${APP_PREFIX}${route.path}` })
      await waitForAppReady(cdp)
      const f = await auditCurrentPage(cdp, route, '1440x900')
      allFindings.push(...f)
      process.stdout.write(`[1440x900] ${route.path} -> ${f.length} finding(s)\n`)
    }

    // Discover & audit detail pages
    const detailRoutes = await discoverDetailRoutes(cdp)
    for (const route of detailRoutes) {
      await cdp.send('Page.navigate', { url: `${BASE_URL}${APP_PREFIX}${route.path}` })
      await waitForAppReady(cdp)
      const f = await auditCurrentPage(cdp, route, '1440x900')
      allFindings.push(...f)
      process.stdout.write(`[1440x900] ${route.path} -> ${f.length} finding(s)\n`)
    }

    // Mobile 360x844 pass on core routes
    await cdp.send('Emulation.setDeviceMetricsOverride', { width: 360, height: 844, deviceScaleFactor: 2, mobile: true })
    for (const p of MOBILE_CHECK_PATHS) {
      const route = ROUTES_DESKTOP.find((r) => r.path === p) || { path: p, name: p, kind: 'page' }
      await cdp.send('Page.navigate', { url: `${BASE_URL}${APP_PREFIX}${p}` })
      await waitForAppReady(cdp)
      const f = await auditCurrentPage(cdp, route, '360x844')
      allFindings.push(...f)
      process.stdout.write(`[360x844] ${p} -> ${f.length} finding(s)\n`)
    }

    const byRule = {}
    for (const f of allFindings) byRule[f.rule] = (byRule[f.rule] || 0) + 1

    const report = {
      timestamp: new Date().toISOString(),
      baseUrl: BASE_URL,
      routesAudited: ROUTES_DESKTOP.length + detailRoutes.length + MOBILE_CHECK_PATHS.length,
      totalFindings: allFindings.length,
      consoleErrors: consoleErrors.length,
      byRule,
      findings: allFindings,
    }

    if (OUT_FILE) fs.writeFileSync(OUT_FILE, JSON.stringify(report, null, 2), 'utf8')

    console.log('\n=== DoubleT CRM Real DOM Audit Summary ===')
    console.log(`Total checks: ${report.routesAudited} | Findings: ${report.totalFindings} | Console errors: ${report.consoleErrors}`)
    for (const [k, v] of Object.entries(byRule).sort((a, b) => b[1] - a[1])) {
      console.log(`  ${k}: ${v}`)
    }
    if (allFindings.length > 0) {
      console.log('\nSample findings:')
      for (const f of allFindings.slice(0, 30)) {
        console.log(`  [${f.viewport}] ${f.route} | ${f.rule} | ${f.message}${f.detail ? ' :: ' + f.detail : ''}`)
      }
    }
    process.exitCode = allFindings.length === 0 ? 0 : 1
  } finally {
    cleanup()
  }
}

main().catch((err) => {
  console.error('DOM audit failed:', err.message)
  process.exit(2)
})
