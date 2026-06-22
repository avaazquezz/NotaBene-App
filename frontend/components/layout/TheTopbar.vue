<script setup lang="ts">
// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — TheTopbar.vue
// Logo, language toggle FR/EN, WS status, user avatar, logout
// Announcement banner polling (every 5 min)
// ─────────────────────────────────────────────────────────────────────────────
import { useAuthStore } from '~/stores/auth'
import { wsGlobalStatus } from '~/composables/useWebSocket'
import type { Announcement } from '~/types'

const { t } = useI18n()
const auth = useAuthStore()

// ── Announcement banner ───────────────────────────────────────────────────
const announcementBanner = ref<Announcement | null>(null)
let announceInterval: ReturnType<typeof setInterval> | null = null

function getApi() {
  const { $api } = useNuxtApp()
  return $api as ReturnType<typeof $fetch.create>
}

async function fetchActiveAnnouncement() {
  try {
    const api = getApi()
    const res = await api<Announcement[]>('/api/announcements/active')
    announcementBanner.value = Array.isArray(res) && res.length > 0 ? res[0] : null
  } catch {
    announcementBanner.value = null
  }
}

watchEffect(() => {
  if (import.meta.client) {
    document.documentElement.style.setProperty(
      '--banner-offset',
      announcementBanner.value ? '36px' : '0px'
    )
  }
})

onMounted(() => {
  fetchActiveAnnouncement()
  announceInterval = setInterval(fetchActiveAnnouncement, 5 * 60 * 1000)
})
onUnmounted(() => {
  if (announceInterval) { clearInterval(announceInterval); announceInterval = null }
})

const emit = defineEmits<{ toggleSidebar: [] }>()

async function handleLogout() {
  await auth.logout()
}

const initials = computed(() => {
  if (!auth.user?.name) return '?'
  return auth.user.name.split(' ').map((n) => n[0]).join('').substring(0, 2).toUpperCase()
})

// ── WS status dot ─────────────────────────────────────────────────────────
const wsDotClass = computed(() => {
  if (wsGlobalStatus.overall === 'all-connected') return 'ws-dot-on'
  if (wsGlobalStatus.overall === 'some-reconnecting') return 'ws-dot-reconnecting'
  if (wsGlobalStatus.overall === 'all-disconnected') return 'ws-dot-off'
  return 'ws-dot-hidden'
})
const wsDotTitle = computed(() => {
  if (wsGlobalStatus.overall === 'all-connected') return t('ws_connected')
  if (wsGlobalStatus.overall === 'some-reconnecting') return t('ws_reconnecting')
  if (wsGlobalStatus.overall === 'all-disconnected') return t('ws_disconnected')
  return ''
})

// ── Breadcrumb ─────────────────────────────────────────────────────────────
const route = useRoute()
const breadcrumb = computed(() => {
  const path = route.path
  const navMap: [string, string][] = [
    ['/experiments', 'nav_experiments'],
    ['/inventory',   'nav_inventory'],
    ['/animals',     'nav_animals'],
    ['/protocols',   'nav_protocols'],
    ['/team',        'nav_team'],
    ['/alerts',      'nav_alerts'],
    ['/settings',    'nav_settings'],
    ['/admin',       'nav_admin'],
  ]
  if (path === '/') return [{ label: t('nav_dashboard'), to: null }]
  const match = navMap.find(([prefix]) => path.startsWith(prefix))
  if (!match) return []
  const [prefix, key] = match
  const crumbs: { label: string; to: string | null }[] = [{ label: t(key), to: path === prefix ? null : prefix }]
  if (path !== prefix) crumbs.push({ label: '…', to: null })
  return crumbs
})

// ── Avatar color ──────────────────────────────────────────────────────────
function avatarBg(name: string) {
  const hue = name.split('').reduce((a, c) => a + c.charCodeAt(0), 0) % 360
  return `linear-gradient(135deg, hsl(${hue},55%,22%), hsl(${(hue + 40) % 360},65%,32%))`
}

// ── User dropdown ─────────────────────────────────────────────────────────
const dropdownOpen = ref(false)
const userMenuRef = ref<HTMLElement | null>(null)

function onDocClick() {
  dropdownOpen.value = false
}

onMounted(() => {
  document.addEventListener('click', onDocClick)
})

onUnmounted(() => {
  document.removeEventListener('click', onDocClick)
})
</script>

<template>
  <!-- Announcement Banner -->
  <div
    v-if="announcementBanner"
    class="announcement-banner"
    :class="announcementBanner.level"
  >
    <span>{{ announcementBanner.level === 'info' ? 'ℹ️' : announcementBanner.level === 'warning' ? '⚠️' : '🚨' }}</span>
    <span class="announcement-banner-text">{{ announcementBanner.message }}</span>
  </div>

  <header class="topbar" :style="announcementBanner ? { top: '36px' } : undefined">
    <!-- Hamburger (mobile only) -->
    <button class="hamburger" @click="emit('toggleSidebar')" :aria-label="t('nav_menu')">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round">
        <line x1="3" y1="6" x2="21" y2="6" />
        <line x1="3" y1="12" x2="21" y2="12" />
        <line x1="3" y1="18" x2="21" y2="18" />
      </svg>
    </button>

    <!-- Logo — NB circular badge -->
    <NuxtLink to="/" class="topbar-logo" :aria-label="'NotaBene'">
      <svg class="topbar-logo-img" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <radialGradient id="tl-bg" cx="42%" cy="33%" r="75%">
            <stop offset="0%" stop-color="#2478d0"/>
            <stop offset="60%" stop-color="#0e3e96"/>
            <stop offset="100%" stop-color="#040d2e"/>
          </radialGradient>
          <radialGradient id="tl-shine" cx="38%" cy="28%" r="45%">
            <stop offset="0%" stop-color="rgba(255,255,255,0.22)"/>
            <stop offset="100%" stop-color="rgba(255,255,255,0)"/>
          </radialGradient>
        </defs>
        <circle cx="32" cy="32" r="30" fill="url(#tl-bg)"/>
        <circle cx="32" cy="32" r="30" fill="url(#tl-shine)"/>
        <circle cx="32" cy="32" r="29.5" fill="none" stroke="#70baff" stroke-width="1.5" opacity="0.85"/>
        <circle cx="32" cy="32" r="24.5" fill="none" stroke="rgba(100,175,255,0.2)" stroke-width="1"/>
        <text x="32" y="42" text-anchor="middle"
          font-family="'Arial Black','Helvetica Neue',Arial,sans-serif"
          font-weight="900" font-size="26" fill="white"
          filter="drop-shadow(0 1px 4px rgba(0,40,160,0.6))">NB</text>
      </svg>
      <span class="topbar-logo-text">NotaBene</span>
    </NuxtLink>

    <!-- Breadcrumb (desktop only) -->
    <div class="topbar-center">
      <nav v-if="breadcrumb.length" class="topbar-breadcrumb" aria-label="breadcrumb">
        <template v-for="(crumb, i) in breadcrumb" :key="i">
          <span v-if="i > 0" class="bc-sep">›</span>
          <NuxtLink v-if="crumb.to" :to="crumb.to" class="bc-link">{{ crumb.label }}</NuxtLink>
          <span v-else class="bc-current">{{ crumb.label }}</span>
        </template>
      </nav>
    </div>

    <!-- Right side -->
    <div class="topbar-right">
      <!-- WS indicator -->
      <span class="ws-dot" :class="wsDotClass" :title="wsDotTitle" />

      <!-- User menu with dropdown -->
      <div class="topbar-user" ref="userMenuRef" @click.stop="dropdownOpen = !dropdownOpen">
        <span class="topbar-name">{{ auth.user?.name || '…' }}</span>
        <div class="avatar" :style="{ background: avatarBg(auth.user?.name || '') }">{{ initials }}</div>
        <svg class="topbar-chevron" :class="{ open: dropdownOpen }" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round">
          <polyline points="6 9 12 15 18 9"/>
        </svg>

        <!-- Dropdown -->
        <Transition name="dd">
          <div v-if="dropdownOpen" class="user-dropdown" @click.stop>
            <div class="dd-header">
              <div class="avatar dd-avatar" :style="{ background: avatarBg(auth.user?.name || '') }">{{ initials }}</div>
              <div class="dd-info">
                <span class="dd-name">{{ auth.user?.name || '…' }}</span>
                <span class="dd-email">{{ auth.user?.email }}</span>
              </div>
            </div>
            <div class="dd-divider" />
            <NuxtLink to="/settings" class="dd-item" @click="dropdownOpen = false">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14">
                <circle cx="12" cy="12" r="3"/>
                <path d="M19.07 4.93l-1.41 1.41M4.93 4.93l1.41 1.41M12 2v2M12 20v2M2 12h2M20 12h2M19.07 19.07l-1.41-1.41M4.93 19.07l1.41-1.41"/>
              </svg>
              {{ t('nav_settings') }}
            </NuxtLink>
            <button class="dd-item dd-item--danger" @click="handleLogout">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14">
                <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/>
                <polyline points="16 17 21 12 16 7"/>
                <line x1="21" y1="12" x2="9" y2="12"/>
              </svg>
              {{ t('logout') }}
            </button>
          </div>
        </Transition>
      </div>
    </div>
  </header>
</template>

<style scoped>
/* All topbar styles are in main.css */
</style>
