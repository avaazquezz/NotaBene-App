// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — Auth Middleware (Route Guard)
// - No token → redirect /auth
// - Token exists but no user → fetchMe()
// - fetchMe fails → redirect /auth
// - Auth page is always allowed
// ─────────────────────────────────────────────────────────────────────────────
import { useAuthStore } from '~/stores/auth'

// Routes accessible without a team (onboarding + account)
const NO_TEAM_ALLOWED = ['/team', '/settings']

export default defineNuxtRouteMiddleware(async (to) => {
  // On the server we have no localStorage — the client-side auth-restore plugin
  // hydrates the store before this middleware re-runs on the client.
  if (import.meta.server) return

  if (to.path === '/auth') return

  const auth = useAuthStore()

  if (!auth.accessToken) {
    return navigateTo('/auth')
  }

  if (!auth.user) {
    try {
      await auth.fetchMe()
    } catch {
      auth.clearState()
      return navigateTo('/auth')
    }
  }

  // User authenticated but has no team yet → send to onboarding
  if (!auth.user?.team_id && !NO_TEAM_ALLOWED.includes(to.path)) {
    return navigateTo('/team')
  }
})
