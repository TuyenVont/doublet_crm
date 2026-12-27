#!/usr/bin/env node
/**
 * Tier 1 Hard Static Guard for DoubleT CRM UI
 * Fails (exit 1) if ANY banned pattern exists in frontend/src/:
 *   1. Native <input type="date|datetime-local"> or <FormControl type="date|datetime-local">
 *   2. Unsearchable <select v-model="...owner|assigned_to|salesperson|executionUser...">
 *   3. Legacy crm.api.* calls
 */

import fs from 'node:fs'
import path from 'node:path'

function walk(dir, out = []) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name)
    if (e.isDirectory()) walk(p, out)
    else if (/\.(vue|js|ts)$/.test(p)) out.push(p)
  }
  return out
}

const files = walk('frontend/src')
const violations = []

for (const file of files) {
  const rel = file.replace(/\\/g, '/')
  const lines = fs.readFileSync(file, 'utf8').split(/\r?\n/)
  lines.forEach((line, idx) => {
    const ln = idx + 1
    if (/type\s*=\s*["'](date|datetime-local)["']/i.test(line)) {
      violations.push(`[NATIVE-DATE] ${rel}:${ln}: ${line.trim()}`)
    }
    if (/<select[^>]*v-model=[^>]*(owner|assigned_to|salesperson|executionUser|defaultOwner)/i.test(line)) {
      violations.push(`[UNSEARCHABLE-USER-SELECT] ${rel}:${ln}: ${line.trim()}`)
    }
    if (/\bcrm\.api\./.test(line)) {
      violations.push(`[LEGACY-CRM-API] ${rel}:${ln}: ${line.trim()}`)
    }
  })
}

console.log(`=== DoubleT CRM Tier 1 Static Guard (${violations.length} violation(s)) ===`)
for (const v of violations) console.log('  ' + v)
process.exit(violations.length === 0 ? 0 : 1)
