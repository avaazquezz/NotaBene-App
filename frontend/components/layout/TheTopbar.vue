<script setup lang="ts">
// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — TheTopbar.vue
// Logo, language toggle FR/EN, WS status, user avatar, logout
// Announcement banner polling (every 5 min)
// ─────────────────────────────────────────────────────────────────────────────
import { useAuthStore } from '~/stores/auth'
import { wsGlobalStatus } from '~/composables/useWebSocket'
import type { Announcement } from '~/types'

const { t, locale, setLocale } = useI18n()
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

async function toggleLang() {
  const newLang = locale.value === 'fr' ? 'en' : 'fr'
  await setLocale(newLang)
  if (import.meta.client) localStorage.setItem('notabene_lang', newLang)
}

async function handleLogout() {
  await auth.logout()
}

const initials = computed(() => {
  if (!auth.user?.name) return '?'
  return auth.user.name.split(' ').map((n) => n[0]).join('').substring(0, 2).toUpperCase()
})

const langLabel = computed(() => (locale.value === 'fr' ? 'EN' : 'FR'))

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

    <!-- Spacer -->
    <div class="topbar-center" />

    <!-- Right side -->
    <div class="topbar-right">
      <!-- WS indicator -->
      <span class="ws-dot" :class="wsDotClass" :title="wsDotTitle" />

      <!-- Language toggle -->
      <button class="btn-lang" @click="toggleLang" :title="t('language')">
        {{ langLabel }}
      </button>

      <!-- User name (hidden on mobile via CSS) -->
      <span class="topbar-name">{{ auth.user?.name || '…' }}</span>

      <!-- Avatar -->
      <div class="avatar" :title="auth.user?.name || ''">{{ initials }}</div>

      <!-- Logout — shows text on desktop, icon only on mobile -->
      <button class="btn-logout" @click="handleLogout" :title="t('logout')">
        <!-- Exit icon -->
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/>
          <polyline points="16 17 21 12 16 7"/>
          <line x1="21" y1="12" x2="9" y2="12"/>
        </svg>
        <span class="btn-logout-text">{{ t('logout') }}</span>
      </button>
    </div>
  </header>
</template>

<style scoped>
/* All topbar styles are in main.css */
</style>
