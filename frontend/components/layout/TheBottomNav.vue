<script setup lang="ts">
import { useAlertsStore } from '~/stores/alerts'

const { t } = useI18n()
const route = useRoute()
const alertsStore = useAlertsStore()

const emit = defineEmits<{ openSidebar: [] }>()

const unresolvedAlerts = computed(() => alertsStore.stats?.unresolved ?? 0)

const navItems = [
  { key: 'dashboard',   to: '/' },
  { key: 'experiments', to: '/experiments' },
  { key: 'inventory',   to: '/inventory' },
  { key: 'animals',     to: '/animals' },
]

function isActive(key: string, to: string) {
  if (key === 'dashboard') return route.path === '/'
  return route.path.startsWith(to)
}
</script>

<template>
  <nav class="bottom-nav" aria-label="Main navigation">

    <!-- 4 main routes -->
    <NuxtLink
      v-for="item in navItems"
      :key="item.key"
      :to="item.to"
      class="bottom-nav-item"
      :class="{ active: isActive(item.key, item.to) }"
    >
      <!-- Dashboard -->
      <svg v-if="item.key === 'dashboard'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
        <rect x="3" y="3" width="7" height="7" rx="1.5"/>
        <rect x="14" y="3" width="7" height="7" rx="1.5"/>
        <rect x="14" y="14" width="7" height="7" rx="1.5"/>
        <rect x="3" y="14" width="7" height="7" rx="1.5"/>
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

      <span>{{ t(`nav_${item.key}`) }}</span>
    </NuxtLink>

    <!-- More button — opens sidebar drawer -->
    <button class="bottom-nav-item bottom-nav-more" @click="emit('openSidebar')">
      <span class="bottom-nav-more-icon">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
          <line x1="3" y1="6" x2="21" y2="6"/>
          <line x1="3" y1="12" x2="21" y2="12"/>
          <line x1="3" y1="18" x2="21" y2="18"/>
        </svg>
        <!-- Alert badge -->
        <span v-if="unresolvedAlerts > 0" class="bottom-nav-badge">
          {{ unresolvedAlerts > 9 ? '9+' : unresolvedAlerts }}
        </span>
      </span>
      <span>{{ t('nav_more') }}</span>
    </button>

  </nav>
</template>

<style scoped>
.bottom-nav {
  display: none;
}

@media (max-width: 768px) {
  .bottom-nav {
    display: flex;
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    height: calc(60px + env(safe-area-inset-bottom, 0px));
    padding-bottom: env(safe-area-inset-bottom, 0px);
    background: rgba(6, 13, 24, 0.97);
    border-top: 1px solid rgba(255,255,255,0.1);
    backdrop-filter: blur(20px);
    -webkit-backdrop-filter: blur(20px);
    z-index: calc(var(--z-topbar) - 1);
    align-items: stretch;
  }

  .bottom-nav-item {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 4px;
    color: var(--muted);
    text-decoration: none;
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.02em;
    background: transparent;
    border: none;
    cursor: pointer;
    padding: 6px 4px;
    transition: color var(--t-fast);
    -webkit-tap-highlight-color: transparent;
    min-height: 44px;
    font-family: inherit;
    position: relative;
  }

  .bottom-nav-item svg {
    width: 22px;
    height: 22px;
    flex-shrink: 0;
    stroke: currentColor;
    transition: stroke var(--t-fast), transform var(--t-fast);
  }

  .bottom-nav-item.active {
    color: var(--cyan);
  }

  .bottom-nav-item.active svg {
    transform: translateY(-1px);
  }

  /* Active dot indicator */
  .bottom-nav-item.active::after {
    content: '';
    position: absolute;
    bottom: calc(env(safe-area-inset-bottom, 0px) + 4px);
    left: 50%;
    transform: translateX(-50%);
    width: 4px;
    height: 4px;
    border-radius: 50%;
    background: var(--cyan);
    box-shadow: 0 0 6px var(--cyan);
  }

  .bottom-nav-item:active svg {
    transform: scale(0.88);
  }

  /* More button */
  .bottom-nav-more-icon {
    position: relative;
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .bottom-nav-badge {
    position: absolute;
    top: -6px;
    right: -8px;
    background: var(--red);
    color: #fff;
    font-size: 9px;
    font-weight: 800;
    padding: 1px 4px;
    border-radius: 10px;
    line-height: 1.4;
    box-shadow: 0 2px 6px rgba(239, 68, 68, .5);
  }
}
</style>
