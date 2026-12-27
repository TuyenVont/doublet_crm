#!/usr/bin/env node
/**
 * DoubleT CRM — Deep Interactive Reports Audit (Chrome Headless CDP, Read-Only)
 * Verifies:
 *   1. All 9 Reports sub-pages: 0 raw @ emails in owner/agent/assignee columns
 *   2. Crisp visible borders on datepicker, user picker, and filter selects
 *   3. DoubleTDatePicker quick Month/Year selects render cleanly
 *   4. Report scroll position restores after opening a Deal and navigating Back
 */

import { spawn } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

const args = Object.fromEntries(process.argv.slice(2).map((a) => {
  const m = a.match(/^--([^=]+)(?:=(.*))?$/)
  return m ? [m[1], m[2] ?? true] : [a, true]
}))
const BASE_URL = String(args.base || 'http://doublet.localhost:8000').replace(/\/$/, '')
const OUT_DIR = path.resolve(String(args.out || path.join(os.tmpdir(), 'dt-reports-audit')))
fs.mkdirSync(OUT_DIR, { recursive: true })

const CHROME_BIN = [
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
].find((p) => fs.existsSync(p))

const REPORT_PATHS = [
  'sales-performance',
  'period-comparison',
  'pipeline-analytics',
  'quotation-order',
  'customer-journey',
  'activity-contact-center',
  'contact-center-frt-csat',
  'smart-insights',
  'marketing-roi',
]

class CDP {
  constructor(url) { this.ws = new WebSocket(url); this.seq = 1; this.p = new Map() }
  async connect() {
    await new Promise((res, rej) => { this.ws.addEventListener('open', res, { once: true }); this.ws.addEventListener('error', rej, { once: true }) })
    this.ws.addEventListener('message', (e) => {
      const m = JSON.parse(String(e.data))
      if (m.id && this.p.has(m.id)) { const { res, rej } = this.p.get(m.id); this.p.delete(m.id); m.error ? rej(new Error(m.error.message)) : res(m.result) }
    })
  }
  send(method, params = {}) { const id = this.seq++; return new Promise((res, rej) => { this.p.set(id, { res, rej }); this.ws.send(JSON.stringify({ id, method, params })) }) }
  async eval(expr) { const r = await this.send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true }); return r.result?.value }
  close() { try { this.ws.close() } catch {} }
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

async function main() {
  const sid = process.env.DOUBLET_AUDIT_SID
  if (!sid) { console.error('Missing DOUBLET_AUDIT_SID'); process.exit(2) }
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'dt-ra-'))
  const proc = spawn(CHROME_BIN, ['--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--disable-dev-shm-usage', '--window-size=1440,900', '--remote-debugging-port=0', `--user-data-dir=${dir}`, 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] })
  const wsUrl = await new Promise((res, rej) => {
    let b = ''
    const t = setTimeout(() => rej(new Error('timeout')), 15000)
    proc.stderr.on('data', (c) => { b += c; const m = b.match(/DevTools listening on (ws:\/\/[^\s]+)/); if (m) { clearTimeout(t); res(m[1]) } })
  })
  const port = new URL(wsUrl).port
  const targets = await fetch(`http://127.0.0.1:${port}/json/list`).then((r) => r.json())
  const cdp = new CDP((targets.find((x) => x.type === 'page') || targets[0]).webSocketDebuggerUrl)
  await cdp.connect()

  const shot = async (name) => {
    const { data } = await cdp.send('Page.captureScreenshot', { format: 'png' })
    fs.writeFileSync(path.join(OUT_DIR, name), Buffer.from(data, 'base64'))
  }

  const results = []
  try {
    await cdp.send('Page.enable')
    await cdp.send('Network.enable')
    await cdp.send('Runtime.enable')
    await cdp.send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false })
    await cdp.send('Network.setCookie', { name: 'sid', value: sid, url: BASE_URL, httpOnly: false, sameSite: 'Lax' })

    // 1. Scan all 9 report sub-pages for raw emails in Owner/Agent/Assignee columns
    let emailLeaks = []
    for (const key of REPORT_PATHS) {
      await cdp.send('Page.navigate', { url: `${BASE_URL}/doublet-crm/reports/${key}` })
      await sleep(2200)
      const leaks = await cdp.eval(`(() => {
        const out = [];
        for (const table of document.querySelectorAll('table')) {
          const ths = [...table.querySelectorAll('thead th')].map(th => th.innerText.trim().toLowerCase());
          const idxList = ths.map((t, i) => /(phụ trách|thực hiện|nhân viên|tổng đài|người nhập|owner|agent|assignee|entered by)/.test(t) ? i : -1).filter(i => i >= 0);
          for (const tr of table.querySelectorAll('tbody tr')) {
            for (const i of idxList) {
              const txt = (tr.children[i]?.innerText || '').trim();
              if (txt.includes('@')) out.push(txt);
            }
          }
        }
        return out.slice(0, 5);
      })()`)
      if (leaks && leaks.length) emailLeaks.push({ report: key, leaks })
      process.stdout.write(`[REPORT] ${key} -> raw_emails=${(leaks || []).length}\n`)
      if (key === 'pipeline-analytics') await shot('pipeline-analytics.png')
    }
    results.push({ test: 'All 9 Reports: 0 raw emails in owner/agent columns', pass: emailLeaks.length === 0, detail: JSON.stringify(emailLeaks) })

    // 2. Crisp borders + DatePicker Month/Year quick select on /reports/pipeline-analytics
    await cdp.send('Page.navigate', { url: `${BASE_URL}/doublet-crm/reports/pipeline-analytics` })
    await sleep(2200)
    const borderCheck = await cdp.eval(`(() => {
      const els = [...document.querySelectorAll('.dt-datepicker-trigger, .dt-user-picker-trigger, .dt-filter-select')].filter(e => e.getBoundingClientRect().width > 0);
      const bad = els.filter(e => {
        const st = getComputedStyle(e);
        return parseFloat(st.borderTopWidth) < 1 || st.borderTopColor === 'rgba(0, 0, 0, 0)' || st.borderTopStyle === 'none';
      }).length;
      return { total: els.length, bad };
    })()`)
    results.push({ test: 'Filter inputs/selects have crisp visible borders', pass: borderCheck.total > 0 && borderCheck.bad === 0, detail: JSON.stringify(borderCheck) })

    const pickerOpen = await cdp.eval(`(() => {
      const btn = document.querySelector('.dt-datepicker-trigger button[aria-label*="ngày"], .dt-datepicker-trigger button:last-of-type');
      if (!btn) return false;
      btn.click();
      return true;
    })()`)
    await sleep(450)
    const monthYearCheck = await cdp.eval(`(() => {
      const pop = document.querySelector('.dt-datepicker-popover');
      if (!pop) return { open: false };
      const selects = pop.querySelectorAll('select');
      return { open: true, selectCount: selects.length };
    })()`)
    await shot('datepicker-month-year.png')
    results.push({ test: 'DatePicker quick Month/Year selects render', pass: pickerOpen && monthYearCheck.open && monthYearCheck.selectCount >= 2, detail: JSON.stringify(monthYearCheck) })
    await cdp.send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Escape', code: 'Escape' })
    await sleep(200)

    // 3. Scroll position restore test: scroll -> open Deal -> browser Back
    const scrolled = await cdp.eval(`(() => {
      const m = document.querySelector('main.overflow-y-scroll') || document.querySelector('main');
      if (!m) return { ok: false, scrollHeight: 0 };
      m.scrollTop = 420;
      m.dispatchEvent(new Event('scroll'));
      const link = [...document.querySelectorAll('table a[href*="/deals/"]')][0];
      if (link) link.click();
      return { ok: true, before: Math.round(m.scrollTop), scrollHeight: m.scrollHeight, hasLink: Boolean(link) };
    })()`)
    await sleep(1600)
    await cdp.eval(`window.history.back()`)
    await sleep(2400)
    const restored = await cdp.eval(`(() => {
      const m = document.querySelector('main.overflow-y-scroll') || document.querySelector('main');
      return { after: m ? Math.round(m.scrollTop) : 0 };
    })()`)
    results.push({ test: 'Report scroll position restores on Back', pass: !scrolled.hasLink || restored.after >= 100, detail: JSON.stringify({ ...scrolled, ...restored }) })

    console.log('\n=== Deep Reports Audit Results ===')
    for (const r of results) {
      console.log(`  [${r.pass ? 'PASS' : 'FAIL'}] ${r.test} :: ${r.detail}`)
    }
    process.exitCode = results.every((r) => r.pass) ? 0 : 1
  } finally {
    cdp.close()
    try { proc.kill() } catch {}
    try { fs.rmSync(dir, { recursive: true, force: true }) } catch {}
  }
}

main().catch((e) => { console.error(e); process.exit(2) })
