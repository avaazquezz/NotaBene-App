// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — API Plugin
// Configured $fetch instance with:
//  - baseURL from runtime config
//  - Auto-attach Authorization header from auth store
//  - On 401: refresh token, retry, or redirect to /auth
// ─────────────────────────────────────────────────────────────────────────────

export default defineNuxtPlugin((nuxtApp) => {
  const config = useRuntimeConfig()
  const isLocalhost = !import.meta.server &&
    typeof window !== 'undefined' &&
    (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1')
  const baseURL = import.meta.server
    ? config.apiInternalUrl
    : isLocalhost
      ? 'http://localhost:8000'   // Dev: browser → local backend directly (avoids CORS with prod API)
      : config.public.apiBase
  const router = useRouter()

  const api = $fetch.create({
    baseURL,
    onRequest({ options }) {
      try {
        const authStore = useAuthStore()
        if (authStore.accessToken) {
          options.headers = new Headers(options.headers)
          options.headers.set('Authorization', `Bearer ${authStore.accessToken}`)
        }
      } catch {
        // Store not available (SSR context without Pinia active)
      }
    },
    async onResponseError({ response, options }) {
      if (response.status === 401) {
        try {
          const authStore = useAuthStore()
          const ok = await authStore.refreshAccessToken()
          if (ok && authStore.accessToken) {
            // Retry with new token
            options.headers = new Headers(options.headers)
            options.headers.set('Authorization', `Bearer ${authStore.accessToken}`)
            return $fetch(response.url, options as any)
          }
          // Refresh failed → redirect to login
          authStore.clearState()
          await router.push('/auth')
          return
        } catch {
          // If store not available, let the error propagate
        }
      }
    },
  })

  return {
    provide: {
      api,
    },
  }
})
