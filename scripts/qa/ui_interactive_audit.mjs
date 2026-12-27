#!/usr/bin/env node
/**
 * DoubleT CRM — Interactive Chrome Headless CDP Audit (Read-Only)
 * Actually CLICKS tabs, dropdowns, and dialog triggers to verify real runtime state.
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
const BASE_URL = String(args.base || 'http://doublet.localhost:8000').replace(/\/$/, '')
const OUT_DIR = path.resolve(String(args.out || path.join(os.tmpdir(), 'doublet-interactive-audit')))
fs.mkdirSync(OUT_DIR, { recursive: true })

const CHROME_BIN = [
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
].find((p) => fs.existsSync(p))

class CDP {
  constructor(url) { this.ws = new WebSocket(url); this.seq = 1; this.p = new Map(); this.handlers = new Map() }
  async connect() {
    await new Promise((res, rej) => { this.ws.addEventListener('open', res, { once: true }); this.ws.addEventListener('error', rej, { once: true }) })
    this.ws.addEventListener('message', (e) => {
      const m = JSON.parse(String(e.data))
      if (m.id && this.p.has(m.id)) { const { res, rej } = this.p.get(m.id); this.p.delete(m.id); m.error ? rej(new Error(m.error.message)) : res(m.result) }
      else if (m.method && this.handlers.has(m.method)) for (const fn of this.handlers.get(m.method)) fn(m.params)
    })
  }
  on(ev, fn) { if (!this.handlers.has(ev)) this.handlers.set(ev, []); this.handlers.get(ev).push(fn) }
  send(method, params = {}) { const id = this.seq++; return new Promise((res, rej) => { this.p.set(id, { res, rej }); this.ws.send(JSON.stringify({ id, method, params })) }) }
  async eval(expr) { const r = await this.send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true }); return r.result?.value }
  close() { try { this.ws.close() } catch {} }
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

async function main() {
  const sid = process.env.DOUBLET_AUDIT_SID
  if (!sid) { console.error('Missing DOUBLET_AUDIT_SID'); process.exit(2) }
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'dt-ia-'))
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

  let nativeDialogTriggered = false
  const results = []
  const shot = async (name) => {
    const { data } = await cdp.send('Page.captureScreenshot', { format: 'png' })
    fs.writeFileSync(path.join(OUT_DIR, name), Buffer.from(data, 'base64'))
  }
  const wait = async (ms = 1800) => {
    await sleep(ms)
  }

  try {
    await cdp.send('Page.enable')
    await cdp.send('Network.enable')
    await cdp.send('Runtime.enable')
    await cdp.send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false })
    await cdp.send('Network.setCookie', { name: 'sid', value: sid, url: BASE_URL, httpOnly: false, sameSite: 'Lax' })
    cdp.on('Page.javascriptDialogOpening', () => { nativeDialogTriggered = true; cdp.send('Page.handleJavaScriptDialog', { accept: false }).catch(() => {}) })

    // 1. Marketing & ROI Report
    await cdp.send('Page.navigate', { url: `${BASE_URL}/doublet-crm/reports/marketing-roi` })
    await wait(3000)
    const roi = await cdp.eval(`(() => {
      const txt = document.body.innerText || '';
      const hasErr = /not found|không tìm thấy|invalid report|báo cáo không hợp lệ|Internal Server Error/i.test(txt);
      return { hasErr, snippet: txt.slice(0, 300) };
    })()`)
    await shot('marketing-roi.png')
    results.push({ test: 'Marketing & ROI loads cleanly', pass: !roi.hasErr, detail: roi.hasErr ? roi.snippet : 'OK' })

    // 2. Reports tab auto-scroll (FRT & CSAT Contact Center)
    await cdp.send('Page.navigate', { url: `${BASE_URL}/doublet-crm/reports/contact-center-frt-csat` })
    await wait(2600)
    const tabCheck = await cdp.eval(`(() => {
      const nav = document.querySelector('nav[aria-label]');
      const active = nav?.querySelector('[aria-current="page"]');
      if (!nav || !active) return { found: false };
      const nr = nav.getBoundingClientRect();
      const ar = active.getBoundingClientRect();
      return { found: true, text: active.innerText.trim(), fullyVisible: ar.left >= nr.left - 2 && ar.right <= nr.right + 2 };
    })()`)
    await shot('reports-frt-tab.png')
    results.push({ test: 'FRT & CSAT tab auto-scrolled fully visible', pass: Boolean(tabCheck?.fullyVisible), detail: JSON.stringify(tabCheck) })

    // 3. Smart Insights: click "Lưu bộ lọc hiện tại" + check severity badges single-line + owner full name
    await cdp.send('Page.navigate', { url: `${BASE_URL}/doublet-crm/reports/smart-insights` })
    await wait(2800)
    const si = await cdp.eval(`(() => {
      const badges = [...document.querySelectorAll('tbody span')].filter(s => /^(Nghiêm trọng|Cảnh báo|Critical|Warning)$/.test(s.innerText.trim())).map(s => ({ t: s.innerText.trim(), h: Math.round(s.getBoundingClientRect().height) }));
      const wrappedBadges = badges.filter(b => b.h > 30);
      const ownerEmails = [...document.querySelectorAll('tbody tr')].map(r => r.children[4]?.innerText?.trim() || '').filter(t => t.includes('@'));
      const saveBtn = [...document.querySelectorAll('button')].find(b => /Lưu bộ lọc hiện tại|Save current/.test(b.innerText));
      if (saveBtn) saveBtn.click();
      return { wrappedBadges, ownerEmails: ownerEmails.slice(0, 4), clickedSave: Boolean(saveBtn) };
    })()`)
    await sleep(600)
    const dlgOpen = await cdp.eval(`Boolean(document.querySelector('[role="dialog"] input[type="text"]'))`)
    await shot('smart-insights-dialog.png')
    results.push({ test: 'Smart Insights: no native window.prompt (custom Dialog opens)', pass: si.clickedSave && dlgOpen && !nativeDialogTriggered, detail: `dlgOpen=${dlgOpen} native=${nativeDialogTriggered}` })
    results.push({ test: 'Smart Insights: severity badges single-line', pass: si.wrappedBadges.length === 0, detail: JSON.stringify(si.wrappedBadges) })
    results.push({ test: 'Smart Insights: Owner column shows full name (no @ email)', pass: si.ownerEmails.length === 0, detail: JSON.stringify(si.ownerEmails) })

    // 4. Activity & Contact Center: check Agent / Assignee no raw email
    await cdp.send('Page.navigate', { url: `${BASE_URL}/doublet-crm/reports/activity-contact-center` })
    await wait(2800)
    const act = await cdp.eval(`(() => {
      const emails = [...document.querySelectorAll('tbody tr td:nth-child(2)')].map(td => td.innerText.trim()).filter(t => t.includes('@'));
      return { emails: emails.slice(0, 5) };
    })()`)
    await shot('activity-report.png')
    results.push({ test: 'Activity report: Agent/Assignee no raw email', pass: act.emails.length === 0, detail: JSON.stringify(act.emails) })

    // 5. SavedViewSelector chevron rotation on click (/leads)
    await cdp.send('Page.navigate', { url: `${BASE_URL}/doublet-crm/leads` })
    await wait(2600)
    const chev = await cdp.eval(`(() => {
      const btn = [...document.querySelectorAll('button')].find(b => /Chế độ xem|Views/.test(b.innerText));
      if (!btn) return { found: false };
      btn.click();
      return { found: true };
    })()`)
    await sleep(400)
    const chevOpen = await cdp.eval(`(() => {
      const btn = [...document.querySelectorAll('button')].find(b => /Chế độ xem|Views/.test(b.innerText));
      const svg = btn?.querySelector('svg:last-of-type');
      return { hasRotate180: Boolean(svg?.getAttribute('class')?.includes('rotate-180')) };
    })()`)
    await shot('leads-saved-view-open.png')
    results.push({ test: 'SavedViewSelector chevron rotates up (^) when open', pass: chev.found && chevOpen.hasRotate180, detail: JSON.stringify(chevOpen) })

    console.log('\n=== DoubleT CRM Interactive Audit Results ===')
    for (const r of results) {
      console.log(`  [${r.pass ? 'PASS' : 'FAIL'}] ${r.test} :: ${r.detail}`)
    }
    const failed = results.filter((r) => !r.pass).length
    process.exitCode = failed === 0 ? 0 : 1
  } finally {
    cdp.close()
    try { proc.kill() } catch {}
    try { fs.rmSync(dir, { recursive: true, force: true }) } catch {}
  }
}

main().catch((e) => { console.error(e); process.exit(2) })
