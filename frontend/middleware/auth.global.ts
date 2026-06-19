// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — Auth Middleware (Route Guard)
// - No token → redirect /auth
// - Token exists but no user → fetchMe()
// - fetchMe fails → redirect /auth
// - Auth page is always allowed
// ─────────────────────────────────────────────────────────────────────────────
import { useAuthStore } from '~/stores/auth'

export default defineNuxtRouteMiddleware(async (to) => {
  // Always allow access to auth page
  if (to.path === '/auth') return

  const auth = useAuthStore()

  // No token at all → redirect to login
  if (!auth.accessToken) {
    return navigateTo('/auth')
  }

  // Token exists but user not loaded → fetch user
  if (!auth.user) {
    try {
      await auth.fetchMe()
    } catch {
      // fetchMe failed — token invalid
      auth.clearState()
      return navigateTo('/auth')
    }
  }
})
