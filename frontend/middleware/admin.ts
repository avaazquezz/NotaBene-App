// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — Admin Middleware
// Only allows users with is_admin === true. Redirects others to /.
// ─────────────────────────────────────────────────────────────────────────────
import { useAuthStore } from '~/stores/auth'

export default defineNuxtRouteMiddleware((to) => {
  const auth = useAuthStore()
  if (!auth.user?.is_admin) {
    return navigateTo('/')
  }
})
