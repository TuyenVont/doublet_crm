#!/usr/bin/env node
/**
 * DoubleT CRM — Wave B Visual + WCAG Contrast Audit (Chrome Headless CDP)
 *
 * Captures PNG screenshots (Light/Dark 1440x900 + Mobile 360x844) and measures
 * real WCAG AA contrast ratios on visible text/labels/badges.
 * Strictly read-only (never clicks Save / Delete / Submit).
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
const OUT_DIR = path.resolve(String(args.out || path.join(os.tmpdir(), 'doublet-visual-audit')))
fs.mkdirSync(OUT_DIR, { recursive: true })

const CHROME_BIN = [
  process.env.CHROME_PATH,
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
].find((p) => p && fs.existsSync(p))

if (!CHROME_BIN) {
  console.error('Chrome binary not found.')
  process.exit(2)
}

const LIGHT_SHOTS = [
  { key: 'dashboard', path: '/dashboard' },
  { key: 'leads', path: '/leads' },
  { key: 'deals', path: '/deals' },
  { key: 'contacts', path: '/contacts' },
  { key: 'companies', path: '/companies' },
  { key: 'campaigns', path: '/campaigns' },
  { key: 'quotations', path: '/quotations' },
  { key: 'orders', path: '/orders' },
  { key: 'price-lists', path: '/price-lists' },
  { key: 'notes', path: '/notes' },
  { key: 'appointments', path: '/appointments' },
  { key: 'reports', path: '/reports' },
  { key: 'settings-woo', path: '/settings/integrations/woocommerce' },
]

const DARK_SHOTS = [
  { key: 'dark-dashboard', path: '/dashboard' },
  { key: 'dark-leads', path: '/leads' },
  { key: 'dark-deals', path: '/deals' },
  { key: 'dark-reports', path: '/reports' },
]

const MOBILE_SHOTS = [
  { key: 'mobile-dashboard', path: '/dashboard' },
  { key: 'mobile-leads', path: '/leads' },
  { key: 'mobile-deals', path: '/deals' },
  { key: 'mobile-contacts', path: '/contacts' },
]

class CDPClient {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl)
    this.seq = 1
    this.pending = new Map()
  }
  async connect() {
    await new Promise((res, rej) => {
      this.ws.addEventListener('open', res, { once: true })
      this.ws.addEventListener('error', rej, { once: true })
    })
    this.ws.addEventListener('message', (evt) => {
      const msg = JSON.parse(String(evt.data))
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id)
        this.pending.delete(msg.id)
        if (msg.error) reject(new Error(msg.error.message || JSON.stringify(msg.error)))
        else resolve(msg.result)
      }
    })
  }
  send(method, params = {}) {
    const id = this.seq++
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject })
      this.ws.send(JSON.stringify({ id, method, params }))
    })
  }
  async eval(expression) {
    const res = await this.send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })
    return res.result?.value
  }
  close() {
    try { this.ws.close() } catch {}
  }
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

async function launchChrome() {
  const userDataDir = fs.mkdtempSync(path.join(os.tmpdir(), 'doublet-vis-'))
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
    const timer = setTimeout(() => reject(new Error('Chrome startup timeout')), 15000)
    let buf = ''
    proc.stderr.on('data', (c) => {
      buf += c.toString()
      const m = buf.match(/DevTools listening on (ws:\/\/[^\s]+)/)
      if (m) { clearTimeout(timer); resolve(m[1]) }
    })
    proc.on('exit', (code) => { clearTimeout(timer); reject(new Error(`Chrome exited ${code}`)) })
  })
  const port = new URL(wsEndpoint).port
  const targets = await fetch(`http://127.0.0.1:${port}/json/list`).then((r) => r.json())
  const page = targets.find((t) => t.type === 'page') || targets[0]
  const cdp = new CDPClient(page.webSocketDebuggerUrl)
  await cdp.connect()
  return {
    cdp,
    cleanup: () => {
      cdp.close()
      try { proc.kill() } catch {}
      try { fs.rmSync(userDataDir, { recursive: true, force: true }) } catch {}
    },
  }
}

async function waitReady(cdp, timeoutMs = 12000) {
  const start = Date.now()
  while (Date.now() - start < timeoutMs) {
    const s = await cdp.eval(`({ r: document.readyState, t: (document.body?.innerText || '').trim().length, sp: document.querySelectorAll('.animate-spin').length })`).catch(() => null)
    if (s && s.r === 'complete' && s.t > 20 && s.sp === 0) {
      await sleep(500)
      return
    }
    await sleep(300)
  }
  await sleep(600)
}

async function setTheme(cdp, mode) {
  await cdp.eval(`(() => {
    localStorage.setItem('theme', ${JSON.stringify(mode)});
    document.documentElement.setAttribute('data-theme', ${JSON.stringify(mode)});
    if (${JSON.stringify(mode)} === 'dark') document.documentElement.classList.add('dark');
    else document.documentElement.classList.remove('dark');
  })()`)
  await sleep(250)
}

async function probeContrastAndDom(cdp) {
  return await cdp.eval(`(() => {
    const parseRgb = (str) => {
      if (!str) return null;
      const m = str.match(/rgba?\\((\\d+),\\s*(\\d+),\\s*(\\d+)(?:,\\s*([\\d.]+))?\\)/);
      if (!m) return null;
      return { r: +m[1], g: +m[2], b: +m[3], a: m[4] === undefined ? 1 : +m[4] };
    };
    const lum = ({ r, g, b }) => {
      const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
      return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
    };
    const ratio = (c1, c2) => {
      const l1 = lum(c1), l2 = lum(c2);
      return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
    };
    const effectiveBg = (el) => {
      let cur = el;
      while (cur && cur !== document.documentElement) {
        const bg = parseRgb(getComputedStyle(cur).backgroundColor);
        if (bg && bg.a > 0.85) return bg;
        cur = cur.parentElement;
      }
      return parseRgb(getComputedStyle(document.body).backgroundColor) || { r: 255, g: 255, b: 255, a: 1 };
    };
    const isVisible = (el) => {
      const st = getComputedStyle(el);
      if (st.display === 'none' || st.visibility === 'hidden' || +st.opacity === 0) return false;
      const r = el.getBoundingClientRect();
      return r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < window.innerHeight;
    };

    const lowContrast = [];
    const seen = new Set();
    const candidates = document.querySelectorAll('main p, main span, main a, main button, main th, main td, main label, main h1, main h2, main h3, [role="tab"], [data-badge]');
    for (const el of candidates) {
      if (lowContrast.length >= 12) break;
      if (!isVisible(el)) continue;
      if (el.children.length > 1) continue;
      const text = (el.textContent || '').trim();
      if (!text || text.length > 60) continue;
      const st = getComputedStyle(el);
      const fg = parseRgb(st.color);
      const bg = effectiveBg(el);
      if (!fg || !bg) continue;
      const r = ratio(fg, bg);
      const fontSize = parseFloat(st.fontSize) || 14;
      const minRatio = fontSize >= 18 ? 3.0 : 4.5;
      if (r < minRatio) {
        const sig = text.slice(0, 25) + '|' + st.color + '|' + Math.round(r * 10);
        if (seen.has(sig)) continue;
        seen.add(sig);
        lowContrast.push({
          text: text.slice(0, 32),
          ratio: Math.round(r * 100) / 100,
          fg: st.color,
          bg: \`rgb(\${bg.r}, \${bg.g}, \${bg.b})\`,
        });
      }
    }

    const overflow = document.documentElement.scrollWidth > window.innerWidth + 2;
    const nativeDates = document.querySelectorAll('input[type="date"], input[type="datetime-local"]').length;
    const microsec = /\\.\\d{6}/.test(document.body?.innerText || '');
    const rawHtml = /<p[\\s>][\\s\\S]{0,120}<\\/p>/i.test(document.body?.innerText || '');
    return { lowContrast, overflow, nativeDates, microsec, rawHtml };
  })()`)
}

async function capture(cdp, fileName) {
  const { data } = await cdp.send('Page.captureScreenshot', { format: 'png' })
  fs.writeFileSync(path.join(OUT_DIR, fileName), Buffer.from(data, 'base64'))
}

async function main() {
  const sid = process.env.DOUBLET_AUDIT_SID
  if (!sid) {
    console.error('Missing DOUBLET_AUDIT_SID')
    process.exit(2)
  }

  const { cdp, cleanup } = await launchChrome()
  const report = []

  try {
    await cdp.send('Page.enable')
    await cdp.send('Network.enable')
    await cdp.send('Runtime.enable')
    await cdp.send('Network.setCookie', { name: 'sid', value: sid, url: BASE_URL, httpOnly: false, sameSite: 'Lax' })

    // Discover first Lead / Deal / Contact / Company detail URLs
    const detailShots = []
    await cdp.send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false })
    for (const d of [
      { key: 'lead-detail', list: '/leads', re: /\/doublet-crm\/leads\/([^/?#]+)/ },
      { key: 'deal-detail', list: '/deals', re: /\/doublet-crm\/deals\/([^/?#]+)/ },
      { key: 'contact-detail', list: '/contacts', re: /\/doublet-crm\/contacts\/([^/?#]+)/ },
      { key: 'company-detail', list: '/companies', re: /\/doublet-crm\/companies\/([^/?#]+)/ },
    ]) {
      await cdp.send('Page.navigate', { url: `${BASE_URL}${APP_PREFIX}${d.list}` })
      await waitReady(cdp, 9000)
      const href = await cdp.eval(`(() => {
        const hit = [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href') || '').find(h => ${d.re}.test(h) && !/\\/new$/.test(h));
        return hit || null;
      })()`)
      if (href) detailShots.push({ key: d.key, path: href.replace(APP_PREFIX, '') })
    }

    // Light Mode 1440x900
    for (const s of [...LIGHT_SHOTS, ...detailShots]) {
      await cdp.send('Page.navigate', { url: `${BASE_URL}${APP_PREFIX}${s.path}` })
      await waitReady(cdp)
      await setTheme(cdp, 'light')
      const probe = await probeContrastAndDom(cdp)
      await capture(cdp, `${s.key}.png`)
      report.push({ key: s.key, mode: 'light', viewport: '1440x900', path: s.path, ...probe })
      process.stdout.write(`[LIGHT] ${s.key} -> contrast_fails=${probe.lowContrast.length} overflow=${probe.overflow} microsec=${probe.microsec}\n`)
    }

    // Dark Mode 1440x900
    for (const s of [...DARK_SHOTS, ...detailShots.filter((d) => d.key === 'deal-detail').map((d) => ({ key: 'dark-deal-detail', path: d.path }))]) {
      await cdp.send('Page.navigate', { url: `${BASE_URL}${APP_PREFIX}${s.path}` })
      await waitReady(cdp)
      await setTheme(cdp, 'dark')
      const probe = await probeContrastAndDom(cdp)
      await capture(cdp, `${s.key}.png`)
      report.push({ key: s.key, mode: 'dark', viewport: '1440x900', path: s.path, ...probe })
      process.stdout.write(`[DARK]  ${s.key} -> contrast_fails=${probe.lowContrast.length} overflow=${probe.overflow}\n`)
    }

    // Mobile Light Mode 360x844
    await cdp.send('Emulation.setDeviceMetricsOverride', { width: 360, height: 844, deviceScaleFactor: 1, mobile: true })
    for (const s of MOBILE_SHOTS) {
      await cdp.send('Page.navigate', { url: `${BASE_URL}${APP_PREFIX}${s.path}` })
      await waitReady(cdp)
      await setTheme(cdp, 'light')
      const probe = await probeContrastAndDom(cdp)
      await capture(cdp, `${s.key}.png`)
      report.push({ key: s.key, mode: 'light', viewport: '360x844', path: s.path, ...probe })
      process.stdout.write(`[MOB]   ${s.key} -> contrast_fails=${probe.lowContrast.length} overflow=${probe.overflow}\n`)
    }

    fs.writeFileSync(path.join(OUT_DIR, 'report.json'), JSON.stringify(report, null, 2), 'utf8')
    console.log(`\nSaved ${report.length} screenshots + report.json to ${OUT_DIR}`)
  } finally {
    cleanup()
  }
}

main().catch((e) => { console.error(e); process.exit(2) })
