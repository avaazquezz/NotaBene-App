<script setup lang="ts">
// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — Dashboard (index)
// ─────────────────────────────────────────────────────────────────────────────
import { useAuthStore } from '~/stores/auth'

const { t, locale } = useI18n()
const auth = useAuthStore()

// Today's date formatted
const today = computed(() => {
  return new Date().toLocaleDateString(locale.value === 'fr' ? 'fr-FR' : 'en-US', {
    weekday: 'long',
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  })
})
</script>

<template>
  <div class="page">
    <div class="page-header">
      <div>
        <div class="page-title">{{ t('nav_dashboard') }}</div>
        <div class="page-subtitle">{{ today }}</div>
      </div>
      <button class="btn btn-blue">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
          <line x1="12" y1="5" x2="12" y2="19" /><line x1="5" y1="12" x2="19" y2="12" />
        </svg>
        {{ t('dashboard_new_exp') }}
      </button>
    </div>

    <!-- Stats grid -->
    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-icon" style="background: var(--cyan-dim)">
          <svg viewBox="0 0 24 24" fill="none" stroke="var(--cyan)" stroke-width="2">
            <path d="M9 3H5a2 2 0 0 0-2 2v4m6-6h10a2 2 0 0 1 2 2v4M9 3v18m0 0h10a2 2 0 0 0 2-2V9M9 21H5a2 2 0 0 1-2-2V9m0 0h18" />
          </svg>
        </div>
        <div>
          <div class="stat-label">{{ t('dash_stat_exp') }}</div>
          <div class="stat-value">0</div>
          <div class="stat-sub">0 {{ t('dash_in_progress') }}</div>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon" style="background: var(--green-l)">
          <svg viewBox="0 0 24 24" fill="none" stroke="var(--green)" stroke-width="2">
            <path d="M20 7H4a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2z" /><path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16" />
          </svg>
        </div>
        <div>
          <div class="stat-label">{{ t('dash_stat_inv') }}</div>
          <div class="stat-value">0</div>
          <div class="stat-sub">0 {{ t('dash_low_stock') }}</div>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon" style="background: var(--red-l)">
          <svg viewBox="0 0 24 24" fill="none" stroke="var(--red)" stroke-width="2">
            <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" /><path d="M13.73 21a2 2 0 0 1-3.46 0" />
          </svg>
        </div>
        <div>
          <div class="stat-label">{{ t('dash_stat_alerts') }}</div>
          <div class="stat-value">0</div>
          <div class="stat-sub">{{ t('dash_no_active') }}</div>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon" style="background: var(--purple-l)">
          <svg viewBox="0 0 24 24" fill="none" stroke="var(--purple)" stroke-width="2">
            <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" /><path d="M23 21v-2a4 4 0 0 0-3-3.87" /><path d="M16 3.13a4 4 0 0 1 0 7.75" />
          </svg>
        </div>
        <div>
          <div class="stat-label">{{ t('dash_stat_team') }}</div>
          <div class="stat-value">1</div>
          <div class="stat-sub">{{ auth.user?.role || '' }}</div>
        </div>
      </div>
    </div>

    <!-- Content panels -->
    <div class="dash-panels">
      <div class="table-card">
        <div class="table-top">
          <h3>🔬 {{ t('dashboard_recent') }}</h3>
        </div>
        <AppEmptyState
          icon="experiments"
          :message="t('dash_no_exp_short')"
        />
      </div>
      <div class="table-card">
        <div class="table-top">
          <h3>🔔 {{ t('dashboard_alerts') }}</h3>
        </div>
        <AppEmptyState
          icon="alerts"
          :message="t('dash_no_alert')"
        />
      </div>
    </div>
  </div>
</template>

<style scoped>
/* Dashboard uses global styles from main.css */
.dash-panels {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--spacing-md, 20px);
}
</style>
