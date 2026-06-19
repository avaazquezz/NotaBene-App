<script setup lang="ts">
// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — TheTopbar.vue
// Logo, breadcrumb, language toggle FR/EN, WS status dot, user avatar + name, logout
// ─────────────────────────────────────────────────────────────────────────────
import { useAuthStore } from '~/stores/auth'
import { wsGlobalStatus } from '~/composables/useWebSocket'

const { t, locale } = useI18n()
const auth = useAuthStore()

const emit = defineEmits<{
  toggleSidebar: []
}>()

function toggleLang() {
  locale.value = locale.value === 'fr' ? 'en' : 'fr'
}

async function handleLogout() {
  await auth.logout()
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

const langLabel = computed(() => (locale.value === 'fr' ? 'EN' : 'FR'))

// ── WS status dot (Branch 13) ─────────────────────────────────────────────
const wsDotClass = computed(() => {
  if (wsGlobalStatus.overall === 'all-connected') return 'ws-dot-on'
  if (wsGlobalStatus.overall === 'some-reconnecting') return 'ws-dot-reconnecting'
  if (wsGlobalStatus.overall === 'all-disconnected') return 'ws-dot-off'
  return 'ws-dot-hidden'
})
const wsDotTitle = computed(() => {
  if (wsGlobalStatus.overall === 'all-connected') return 'Temps réel connecté'
  if (wsGlobalStatus.overall === 'some-reconnecting') return 'Reconnexion en cours…'
  if (wsGlobalStatus.overall === 'all-disconnected') return 'Temps réel déconnecté'
  return ''
})
</script>

<template>
  <header class="topbar">
    <!-- Hamburger (mobile) -->
    <button class="hamburger" @click="emit('toggleSidebar')" aria-label="Menu">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
        <line x1="3" y1="6" x2="21" y2="6" />
        <line x1="3" y1="12" x2="21" y2="12" />
        <line x1="3" y1="18" x2="21" y2="18" />
      </svg>
    </button>

    <!-- Logo area -->
    <div class="topbar-logo">
      <!-- Microscope SVG -->
      <svg
        width="34" height="34" viewBox="0 0 48 48" fill="none"
        xmlns="http://www.w3.org/2000/svg" aria-hidden="true"
      >
        <circle cx="24" cy="24" r="22" stroke="var(--cyan)" stroke-width="1.5" opacity="0.4" />
        <path d="M16 34 L32 34" stroke="var(--cyan)" stroke-width="2" stroke-linecap="round" />
        <path d="M24 34 L24 14" stroke="var(--cyan)" stroke-width="2" stroke-linecap="round" />
        <path d="M18 20 L30 20" stroke="var(--cyan)" stroke-width="1.5" stroke-linecap="round" />
        <circle cx="24" cy="30" r="6" stroke="var(--cyan)" stroke-width="1.5" />
        <path d="M14 16 L22 14" stroke="var(--cyan)" stroke-width="1.5" stroke-linecap="round" />
        <circle cx="13" cy="16" r="1.5" fill="var(--cyan)" />
      </svg>
      NotaBene
    </div>

    <!-- Center (breadcrumb placeholder) -->
    <div class="topbar-center" />

    <!-- Right: WS indicator + lang + user + logout -->
    <div class="topbar-right">
      <span class="ws-dot" :class="wsDotClass" :title="wsDotTitle"></span>
      <button class="btn-lang" @click="toggleLang" :title="t('language')">
        {{ langLabel }}
      </button>
      <span class="topbar-name">{{ auth.user?.name || '…' }}</span>
      <div class="avatar" :title="auth.user?.name || ''">
        {{ initials }}
      </div>
      <button class="btn-logout" @click="handleLogout">
        {{ t('logout') }}
      </button>
    </div>
  </header>
</template>

<style scoped>
/* All topbar styles in main.css */
</style>
