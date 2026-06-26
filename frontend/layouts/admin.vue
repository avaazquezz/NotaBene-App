<!--
  ─────────────────────────────────────────────────────────────────────────────
  NotaBene — Admin Layout
  Separate layout with orange accent (#ffab40), sidebar 200px, topbar.
  No circuit pattern — solid dark background. Renders only if is_admin.
  ─────────────────────────────────────────────────────────────────────────────
-->
<script setup lang="ts">
import { useAuthStore } from '~/stores/auth'

const auth = useAuthStore()
const { t, locale, setLocale } = useI18n()
const route = useRoute()

useHead({ title: 'NotaBene Admin Panel' })

// If not admin, don't render — skip on SSR (auth-restore plugin is client-only)
if (import.meta.client && !auth.user?.is_admin) {
  await navigateTo('/')
}

const sidebarItems = [
  { key: 'admin', path: '/admin', icon: 'dashboard', label: t('admin_dashboard') },
  { key: 'admin-users', path: '/admin/users', icon: 'users', label: t('admin_users') },
  { key: 'admin-teams', path: '/admin/teams', icon: 'teams', label: t('admin_teams') },
  { key: 'admin-system', path: '/admin/system', icon: 'system', label: t('admin_system') },
  { key: 'admin-announcements', path: '/admin/announcements', icon: 'announcements', label: t('admin_announcements') },
  { key: 'admin-audit-log', path: '/admin/audit-log', icon: 'audit', label: t('admin_audit_log') },
]

const isSidebarOpen = ref(false)

function toggleSidebar() {
  isSidebarOpen.value = !isSidebarOpen.value
}

function closeSidebar() {
  isSidebarOpen.value = false
}

function isActive(item: { key: string; path: string }) {
  if (item.path === '/admin') return route.path === '/admin'
  return route.path.startsWith(item.path)
}

const initials = computed(() => {
  if (!auth.user?.name) return '?'
  return auth.user.name
    .split(' ')
    .map((n) => n[0])
    .join('')
    .substring(0, 2)
    .toUpperCase()
})

const langLabel = computed(() => {
  if (locale.value === 'fr') return 'EN'
  if (locale.value === 'en') return 'ES'
  return 'FR'
})

function toggleLang() {
  const next = locale.value === 'fr' ? 'en' : locale.value === 'en' ? 'es' : 'fr'
  setLocale(next)
  localStorage.setItem('notabene_lang', next)
}

async function handleLogout() {
  await auth.logout()
}
</script>

<template>
  <div class="admin-shell">
    <!-- Topbar -->
    <header class="admin-topbar">
      <button class="admin-hamburger" @click="toggleSidebar" aria-label="Menu">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
          <line x1="3" y1="6" x2="21" y2="6" />
          <line x1="3" y1="12" x2="21" y2="12" />
          <line x1="3" y1="18" x2="21" y2="18" />
        </svg>
      </button>

      <div class="admin-topbar-brand">
        <svg width="28" height="28" viewBox="0 0 48 48" fill="none" aria-hidden="true">
          <circle cx="24" cy="24" r="22" stroke="var(--admin-accent)" stroke-width="1.5" opacity="0.4" />
          <path d="M16 34 L32 34" stroke="var(--admin-accent)" stroke-width="2" stroke-linecap="round" />
          <path d="M24 34 L24 14" stroke="var(--admin-accent)" stroke-width="2" stroke-linecap="round" />
          <path d="M18 20 L30 20" stroke="var(--admin-accent)" stroke-width="1.5" stroke-linecap="round" />
          <circle cx="24" cy="30" r="6" stroke="var(--admin-accent)" stroke-width="1.5" />
          <path d="M14 16 L22 14" stroke="var(--admin-accent)" stroke-width="1.5" stroke-linecap="round" />
          <circle cx="13" cy="16" r="1.5" fill="var(--admin-accent)" />
        </svg>
        <span class="admin-topbar-title">{{ t('admin_title') }}</span>
      </div>

      <div class="admin-topbar-spacer" />

      <div class="admin-topbar-right">
        <button class="btn-lang" @click="toggleLang" :title="t('language')">
          {{ langLabel }}
        </button>
        <span class="admin-topbar-name">{{ auth.user?.name || '…' }}</span>
        <div class="admin-avatar">{{ initials }}</div>
        <button class="admin-btn-logout" @click="handleLogout">{{ t('logout') }}</button>
      </div>
    </header>

    <!-- Sidebar -->
    <aside class="admin-sidebar" :class="{ open: isSidebarOpen }">
      <nav class="admin-nav">
        <NuxtLink
          v-for="item in sidebarItems"
          :key="item.key"
          :to="item.path"
          class="admin-nav-item"
          :class="{ active: isActive(item) }"
          @click="closeSidebar"
        >
          <!-- Dashboard icon -->
          <svg v-if="item.icon === 'dashboard'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <rect x="3" y="3" width="7" height="7" rx="1" /><rect x="14" y="3" width="7" height="7" rx="1" />
            <rect x="3" y="14" width="7" height="7" rx="1" /><rect x="14" y="14" width="7" height="7" rx="1" />
          </svg>
          <!-- Users icon -->
          <svg v-else-if="item.icon === 'users'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" />
            <path d="M23 21v-2a4 4 0 0 0-3-3.87" /><path d="M16 3.13a4 4 0 0 1 0 7.75" />
          </svg>
          <!-- Teams icon -->
          <svg v-else-if="item.icon === 'teams'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M12 2L2 7l10 5 10-5-10-5z" /><path d="M2 17l10 5 10-5" /><path d="M2 12l10 5 10-5" />
          </svg>
          <!-- System icon -->
          <svg v-else-if="item.icon === 'system'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <rect x="2" y="3" width="20" height="14" rx="2" /><line x1="8" y1="21" x2="16" y2="21" />
            <line x1="12" y1="17" x2="12" y2="21" />
          </svg>
          <!-- Announcements icon -->
          <svg v-else-if="item.icon === 'announcements'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" /><path d="M13.73 21a2 2 0 0 1-3.46 0" />
          </svg>
          <!-- Audit icon -->
          <svg v-else-if="item.icon === 'audit'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
            <polyline points="14 2 14 8 20 8" /><line x1="16" y1="13" x2="8" y2="13" />
            <line x1="16" y1="17" x2="8" y2="17" /><polyline points="10 9 9 9 8 9" />
          </svg>

          <span>{{ item.label }}</span>
        </NuxtLink>
      </nav>

      <div class="admin-sidebar-footer">
        <NuxtLink to="/" class="admin-back-link">{{ t('admin_back') }}</NuxtLink>
      </div>
    </aside>

    <!-- Overlay for mobile -->
    <div v-if="isSidebarOpen" class="admin-overlay" @click="closeSidebar" />

    <!-- Main content -->
    <main class="admin-main">
      <NuxtPage />
    </main>

    <AppToast />
    <AppConfirm />
  </div>
</template>

<style scoped>
/* Admin layout styles defined in assets/css/admin.css */
</style>
