// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — Admin Middleware
// Only allows users with is_admin === true. Redirects others to /.
// ─────────────────────────────────────────────────────────────────────────────
import { useAuthStore } from '~/stores/auth'

export default defineNuxtRouteMiddleware((to) => {
  if (import.meta.server) return  // auth-restore plugin is client-only; skip SSR check
  const auth = useAuthStore()
  if (!auth.user?.is_admin) {
    return navigateTo('/')
  }
})
