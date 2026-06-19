// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — API Plugin
// Configured $fetch instance with:
//  - baseURL from runtime config
//  - Auto-attach Authorization header from auth store
//  - On 401: refresh token, retry, or redirect to /auth
// ─────────────────────────────────────────────────────────────────────────────

export default defineNuxtPlugin(() => {
  const config = useRuntimeConfig()
  const router = useRouter()

  const api = $fetch.create({
    baseURL: config.public.apiBase,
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
            return $fetch(response.url, options)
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
