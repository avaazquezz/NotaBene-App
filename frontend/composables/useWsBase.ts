// Returns the correct WebSocket base URL regardless of environment.
// Mirrors the same localhost-detection logic used in plugins/api.ts.
export function useWsBase(): string {
  const config = useRuntimeConfig()
  const isLocalhost =
    typeof window !== 'undefined' &&
    (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1')
  const apiBase = isLocalhost ? 'http://localhost:8000' : config.public.apiBase
  return apiBase.replace(/^http/, 'ws')
}
