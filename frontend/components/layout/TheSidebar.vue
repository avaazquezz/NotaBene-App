<script setup lang="ts">
// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — TheSidebar.vue
// nav-grid 2-column with 8 nav-items
// Each: SVG icon + label + optional .nav-badge (alert count)
// .nav-item.active highlighted with cyan border + glow
// ─────────────────────────────────────────────────────────────────────────────
import type { NavItemKey } from '~/types'
import { useAuthStore } from '~/stores/auth'

const { t } = useI18n()
const route = useRoute()

const sidebarOpen = ref(false)

const navItems: { key: NavItemKey; to: string; span?: number }[] = [
  { key: 'dashboard', to: '/' },
  { key: 'experiments', to: '/experiments' },
  { key: 'inventory', to: '/inventory' },
  { key: 'animals', to: '/animals' },
  { key: 'protocols', to: '/protocols' },
  { key: 'team', to: '/team' },
  { key: 'alerts', to: '/alerts' },
  { key: 'settings', to: '/settings' },
]

function isActive(key: NavItemKey): boolean {
  if (key === 'dashboard') return route.path === '/'
  return route.path.startsWith(`/${key}`)
}

function closeSidebar() {
  sidebarOpen.value = false
}

const auth = useAuthStore()

function toggleSidebar() {
  sidebarOpen.value = !sidebarOpen.value
}

defineExpose({ toggleSidebar })
</script>

<template>
  <!-- Overlay for mobile -->
  <div
    class="sidebar-overlay"
    :class="{ open: sidebarOpen }"
    @click="closeSidebar"
  />

  <aside class="sidebar" :class="{ open: sidebarOpen }">
    <!-- Hello user -->
    <div class="nav-user">
      {{ t('hello') }},&nbsp;<strong>{{ auth?.user?.name?.split(' ')[0] || '…' }}</strong>
    </div>

    <!-- Navigation grid -->
    <nav class="nav-grid">
      <NuxtLink
        v-for="item in navItems"
        :key="item.key"
        :to="item.to"
        class="nav-item"
        :class="{ active: isActive(item.key) }"
        :style="item.key === 'settings' ? { gridColumn: 'span 2' } : undefined"
        @click="closeSidebar"
      >
        <!-- Dashboard icon -->
        <svg v-if="item.key === 'dashboard'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <rect x="3" y="3" width="7" height="7" /><rect x="14" y="3" width="7" height="7" /><rect x="14" y="14" width="7" height="7" /><rect x="3" y="14" width="7" height="7" />
        </svg>
        <!-- Experiments icon -->
        <svg v-else-if="item.key === 'experiments'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M9 3H5a2 2 0 0 0-2 2v4m6-6h10a2 2 0 0 1 2 2v4M9 3v18m0 0h10a2 2 0 0 0 2-2V9M9 21H5a2 2 0 0 1-2-2V9m0 0h18" />
        </svg>
        <!-- Inventory icon -->
        <svg v-else-if="item.key === 'inventory'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M20 7H4a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2z" /><path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16" />
        </svg>
        <!-- Animals icon -->
        <svg v-else-if="item.key === 'animals'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <circle cx="12" cy="12" r="10" /><path d="M12 8v4l3 3" />
        </svg>
        <!-- Protocols icon -->
        <svg v-else-if="item.key === 'protocols'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" /><polyline points="14 2 14 8 20 8" /><line x1="16" y1="13" x2="8" y2="13" /><line x1="16" y1="17" x2="8" y2="17" /><polyline points="10 9 9 9 8 9" />
        </svg>
        <!-- Team icon -->
        <svg v-else-if="item.key === 'team'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" /><path d="M23 21v-2a4 4 0 0 0-3-3.87" /><path d="M16 3.13a4 4 0 0 1 0 7.75" />
        </svg>
        <!-- Alerts icon -->
        <svg v-else-if="item.key === 'alerts'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" /><path d="M13.73 21a2 2 0 0 1-3.46 0" />
        </svg>
        <!-- Settings icon -->
        <svg v-else-if="item.key === 'settings'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <circle cx="12" cy="12" r="3" /><path d="M19.07 4.93l-1.41 1.41M4.93 4.93l1.41 1.41M12 2v2M12 20v2M2 12h2M20 12h2M19.07 19.07l-1.41-1.41M4.93 19.07l1.41-1.41" />
        </svg>

        <span>{{ t(`nav_${item.key}`) }}</span>
      </NuxtLink>
    </nav>
  </aside>
</template>

<style scoped>
/* All sidebar styles are in main.css */
</style>
