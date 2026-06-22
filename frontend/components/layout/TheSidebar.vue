<script setup lang="ts">
import type { NavItemKey } from '~/types'
import { useAuthStore } from '~/stores/auth'

const { t } = useI18n()
const route = useRoute()
const auth = useAuthStore()

const sidebarOpen = ref(false)

const mainNav: { key: NavItemKey; to: string }[] = [
  { key: 'dashboard',   to: '/' },
  { key: 'experiments', to: '/experiments' },
  { key: 'inventory',   to: '/inventory' },
  { key: 'animals',     to: '/animals' },
  { key: 'protocols',   to: '/protocols' },
  { key: 'team',        to: '/team' },
  { key: 'alerts',      to: '/alerts' },
]

function isActive(key: NavItemKey): boolean {
  if (key === 'dashboard') return route.path === '/'
  return route.path.startsWith(`/${key}`)
}

function closeSidebar() { sidebarOpen.value = false }
function toggleSidebar() { sidebarOpen.value = !sidebarOpen.value }

watch(sidebarOpen, (open) => {
  if (import.meta.client) {
    document.body.style.overflow = open ? 'hidden' : ''
  }
})

watch(() => route.path, () => { closeSidebar() })

defineExpose({ toggleSidebar })

// ── Swipe gesture (mobile only) ──────────────────────────────────────────────
const touchStartX = ref(0)
const touchStartY = ref(0)
const EDGE_ZONE = 44  // px from left edge that triggers open gesture
const SWIPE_MIN = 55  // minimum horizontal px to count as swipe

function onTouchStart(e: TouchEvent) {
  touchStartX.value = e.touches[0].clientX
  touchStartY.value = e.touches[0].clientY
}

function onTouchEnd(e: TouchEvent) {
  const dx = e.changedTouches[0].clientX - touchStartX.value
  const dy = Math.abs(e.changedTouches[0].clientY - touchStartY.value)
  if (dy > Math.abs(dx) * 0.9) return // mostly vertical — it's a scroll
  if (!sidebarOpen.value && touchStartX.value <= EDGE_ZONE && dx > SWIPE_MIN) {
    sidebarOpen.value = true
  } else if (sidebarOpen.value && dx < -SWIPE_MIN) {
    sidebarOpen.value = false
  }
}

onMounted(() => {
  if (import.meta.client) {
    document.addEventListener('touchstart', onTouchStart, { passive: true })
    document.addEventListener('touchend', onTouchEnd, { passive: true })
  }
})

onUnmounted(() => {
  if (import.meta.client) {
    document.removeEventListener('touchstart', onTouchStart)
    document.removeEventListener('touchend', onTouchEnd)
  }
})

const initials = computed(() => {
  if (!auth.user?.name) return '?'
  return auth.user.name.split(' ').map((n) => n[0]).join('').substring(0, 2).toUpperCase()
})

const roleLabel = computed(() => {
  const map: Record<string, string> = {
    'Chercheur':  t('role_chercheur'),
    'Technicien': t('role_technicien'),
    'PhD':        t('role_phd'),
    'Postdoc':    t('role_postdoc'),
    'PI':         t('role_pi'),
    'Étudiant':   t('role_etudiant'),
    'Etudiant':   t('role_etudiant'),
  }
  const role = auth?.user?.role || ''
  return map[role] ?? role
})

function avatarBg(name: string) {
  const hue = name.split('').reduce((a, c) => a + c.charCodeAt(0), 0) % 360
  return `linear-gradient(135deg, hsl(${hue},55%,22%), hsl(${(hue + 40) % 360},65%,32%))`
}

async function handleLogout() {
  await auth.logout()
}
</script>

<template>
  <!-- Mobile overlay -->
  <div class="sidebar-overlay" :class="{ open: sidebarOpen }" @click="closeSidebar" />

  <aside class="sidebar" :class="{ open: sidebarOpen }">

    <!-- Mobile header: logo + close -->
    <div class="sidebar-mobile-header">
      <div class="sidebar-mobile-logo">
        <svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
          <defs>
            <radialGradient id="sb-bg" cx="42%" cy="33%" r="75%">
              <stop offset="0%" stop-color="#2478d0"/>
              <stop offset="60%" stop-color="#0e3e96"/>
              <stop offset="100%" stop-color="#040d2e"/>
            </radialGradient>
          </defs>
          <circle cx="32" cy="32" r="30" fill="url(#sb-bg)"/>
          <circle cx="32" cy="32" r="29.5" fill="none" stroke="#70baff" stroke-width="1.5" opacity="0.85"/>
          <text x="32" y="42" text-anchor="middle"
            font-family="'Arial Black','Helvetica Neue',Arial,sans-serif"
            font-weight="900" font-size="26" fill="white">NB</text>
        </svg>
        <span>NotaBene</span>
      </div>
      <button class="sidebar-close" @click="closeSidebar" :aria-label="t('general_close')">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round">
          <line x1="18" y1="6" x2="6" y2="18" />
          <line x1="6" y1="6" x2="18" y2="18" />
        </svg>
      </button>
    </div>

    <!-- Desktop user card -->
    <div class="nav-user-card">
      <div class="nav-user-avatar" :style="{ background: avatarBg(auth?.user?.name || '') }">{{ initials }}</div>
      <div class="nav-user-info">
        <strong class="nav-user-name">{{ auth?.user?.name || '…' }}</strong>
        <span class="nav-user-role">{{ roleLabel }}</span>
      </div>
    </div>

    <!-- Main navigation — vertical list -->
    <nav class="nav-grid">
      <NuxtLink
        v-for="item in mainNav"
        :key="item.key"
        :to="item.to"
        class="nav-item"
        :class="{ active: isActive(item.key) }"
        :title="t(`nav_${item.key}`)"
        @click="closeSidebar"
      >
        <!-- Dashboard -->
        <svg v-if="item.key === 'dashboard'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
          <rect x="3" y="3" width="7" height="7" rx="1"/>
          <rect x="14" y="3" width="7" height="7" rx="1"/>
          <rect x="14" y="14" width="7" height="7" rx="1"/>
          <rect x="3" y="14" width="7" height="7" rx="1"/>
        </svg>
        <!-- Experiments -->
        <svg v-else-if="item.key === 'experiments'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
          <path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/>
          <polyline points="14 2 14 8 20 8"/>
          <path d="M8 13h2l2 3 2-6 2 3h2"/>
        </svg>
        <!-- Inventory -->
        <svg v-else-if="item.key === 'inventory'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
          <path d="M20 7H4a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2z"/>
          <path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/>
        </svg>
        <!-- Animals -->
        <svg v-else-if="item.key === 'animals'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
          <circle cx="11" cy="4" r="2"/>
          <circle cx="18" cy="8" r="2"/>
          <circle cx="20" cy="16" r="2"/>
          <path d="M9 10a5 5 0 0 1 5 5v3.5a3.5 3.5 0 0 1-6.84 1.045Q6.52 17.48 4.46 16.84A3.5 3.5 0 0 1 5.5 10Z"/>
        </svg>
        <!-- Protocols -->
        <svg v-else-if="item.key === 'protocols'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
          <polyline points="14 2 14 8 20 8"/>
          <line x1="16" y1="13" x2="8" y2="13"/>
          <line x1="16" y1="17" x2="8" y2="17"/>
          <polyline points="10 9 9 9 8 9"/>
        </svg>
        <!-- Team -->
        <svg v-else-if="item.key === 'team'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
          <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/>
          <circle cx="9" cy="7" r="4"/>
          <path d="M23 21v-2a4 4 0 0 0-3-3.87"/>
          <path d="M16 3.13a4 4 0 0 1 0 7.75"/>
        </svg>
        <!-- Alerts -->
        <svg v-else-if="item.key === 'alerts'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
          <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/>
          <path d="M13.73 21a2 2 0 0 1-3.46 0"/>
        </svg>

        <span>{{ t(`nav_${item.key}`) }}</span>
      </NuxtLink>

      <!-- Divider before settings -->
      <div class="nav-divider" />

      <!-- Settings (separate, at the bottom) -->
      <NuxtLink
        to="/settings"
        class="nav-item"
        :class="{ active: isActive('settings') }"
        :title="t('nav_settings')"
        @click="closeSidebar"
      >
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
          <circle cx="12" cy="12" r="3"/>
          <path d="M19.07 4.93l-1.41 1.41M4.93 4.93l1.41 1.41M12 2v2M12 20v2M2 12h2M20 12h2M19.07 19.07l-1.41-1.41M4.93 19.07l1.41-1.41"/>
        </svg>
        <span>{{ t('nav_settings') }}</span>
      </NuxtLink>
    </nav>

    <!-- Mobile footer: user info + logout -->
    <div class="sidebar-footer">
      <div class="sidebar-user-info">
        <div class="avatar" :style="{ background: avatarBg(auth?.user?.name || '') }">{{ initials }}</div>
        <div class="sidebar-user-name">
          <strong>{{ auth?.user?.name || '…' }}</strong>
          <span>{{ roleLabel }}</span>
        </div>
        <button class="sidebar-logout-btn" @click="handleLogout" :title="t('logout')">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
            <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/>
            <polyline points="16 17 21 12 16 7"/>
            <line x1="21" y1="12" x2="9" y2="12"/>
          </svg>
        </button>
      </div>
    </div>

  </aside>
</template>

<style scoped>
/* All sidebar styles are in main.css */
</style>
