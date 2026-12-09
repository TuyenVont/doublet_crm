// Frappe accepts UUID hex. getRandomValues also works on HTTP QA origins.
export function emailRequestId() {
  return Array.from(crypto.getRandomValues(new Uint8Array(16)), byte => byte.toString(16).padStart(2, '0')).join('')
}
