import type { AuthResponse } from '~/types'

// Runs client-side before any route middleware.
// Reads the persisted refresh token from localStorage, exchanges it for
// a fresh access token, and hydrates the auth store — so F5 does not log out.
export default defineNuxtPlugin(async () => {
  const stored = localStorage.getItem('nb_rt')
  if (!stored) return

  const config = useRuntimeConfig()
  const authStore = useAuthStore()

  try {
    const tokens = await $fetch<AuthResponse>(
      '/api/auth/refresh',
      {
        baseURL: config.public.apiBase,
        method: 'POST',
        body: { refresh_token: stored },
      },
    )
    authStore.setTokens(tokens)
    await authStore.fetchMe()
  } catch {
    localStorage.removeItem('nb_rt')
  }
})
