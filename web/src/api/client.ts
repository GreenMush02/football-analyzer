// Typed client for the Team Shape Analyzer REST API (SPEC.md §7).
// Fleshed out in Phase 5; Phase 0 provides the base fetch wrapper.

const API_BASE = '/api/v1'

export async function apiGet<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`)
  if (!res.ok) {
    throw new Error(`API ${path} failed: ${res.status} ${res.statusText}`)
  }
  return (await res.json()) as T
}
