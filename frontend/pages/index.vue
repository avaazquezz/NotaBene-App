<template>
  <div class="dashboard">
    <!-- Header -->
    <div class="dash-header">
      <div>
        <h1 class="dash-greeting">{{ t('dash_hello', { name: firstName }) }}</h1>
        <p class="dash-date">{{ todayLabel }}</p>
      </div>
      <NuxtLink to="/experiments" class="btn btn--primary">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
          <line x1="12" y1="5" x2="12" y2="19" /><line x1="5" y1="12" x2="19" y2="12" />
        </svg>
        {{ t('dashboard_new_exp') }}
      </NuxtLink>
    </div>

    <!-- 4 Stat cards -->
    <div class="stat-grid" :class="{ 'stat-grid--loading': store.loading }">
      <!-- Experiments -->
      <div class="stat-card stat-card--blue">
        <div class="stat-card__icon">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M9 3H5a2 2 0 0 0-2 2v4m6-6h10a2 2 0 0 1 2 2v4M9 3v18m0 0h10a2 2 0 0 0 2-2V9M9 21H5a2 2 0 0 1-2-2V9m0 0h18" />
          </svg>
        </div>
        <div class="stat-card__body">
          <span class="stat-card__label">{{ t('dash_stat_exp') }}</span>
          <span class="stat-card__value">{{ store.stats.total_experiments }}</span>
          <span class="stat-card__sub">{{ store.stats.active_experiments }} {{ t('dash_in_progress') }}</span>
        </div>
      </div>

      <!-- Inventory -->
      <div class="stat-card stat-card--green">
        <div class="stat-card__icon">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M20 7H4a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2z" />
            <path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16" />
          </svg>
        </div>
        <div class="stat-card__body">
          <span class="stat-card__label">{{ t('dash_stat_inv') }}</span>
          <span class="stat-card__value">{{ store.stats.total_inventory }}</span>
          <span class="stat-card__sub">{{ store.stats.low_stock_items }} {{ t('dash_low_stock') }}</span>
        </div>
      </div>

      <!-- Alerts -->
      <div class="stat-card stat-card--orange" :class="{ 'stat-card--pulse': store.stats.active_alerts > 0 }">
        <div class="stat-card__icon">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" />
            <path d="M13.73 21a2 2 0 0 1-3.46 0" />
          </svg>
        </div>
        <div class="stat-card__body">
          <span class="stat-card__label">{{ t('dash_stat_alerts') }}</span>
          <span class="stat-card__value">{{ store.stats.active_alerts }}</span>
          <span class="stat-card__sub">{{ store.stats.total_alerts }} {{ t('dash_total') }}</span>
        </div>
      </div>

      <!-- Team -->
      <div class="stat-card stat-card--purple">
        <div class="stat-card__icon">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
            <circle cx="9" cy="7" r="4" />
            <path d="M23 21v-2a4 4 0 0 0-3-3.87" />
            <path d="M16 3.13a4 4 0 0 1 0 7.75" />
          </svg>
        </div>
        <div class="stat-card__body">
          <span class="stat-card__label">{{ t('dash_stat_team') }}</span>
          <span class="stat-card__value">{{ store.stats.team_members }}</span>
          <span class="stat-card__sub">{{ store.stats.team_name || t('dash_no_team') }}</span>
        </div>
      </div>
    </div>

    <!-- Quick Actions -->
    <div class="quick-actions">
      <NuxtLink to="/experiments" class="qa-btn">
        <span class="qa-icon qa-icon--blue">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
            <path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/>
            <polyline points="14 2 14 8 20 8"/>
            <path d="M8 13h2l2 3 2-6 2 3h2"/>
          </svg>
        </span>
        <span class="qa-label">{{ t('dashboard_new_exp') }}</span>
        <svg class="qa-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><polyline points="9 18 15 12 9 6"/></svg>
      </NuxtLink>
      <NuxtLink to="/inventory" class="qa-btn">
        <span class="qa-icon qa-icon--green">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
            <path d="M20 7H4a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2z"/>
            <path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/>
          </svg>
        </span>
        <span class="qa-label">{{ t('dash_quick_add_product') }}</span>
        <svg class="qa-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><polyline points="9 18 15 12 9 6"/></svg>
      </NuxtLink>
      <NuxtLink to="/protocols" class="qa-btn">
        <span class="qa-icon qa-icon--purple">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
            <polyline points="14 2 14 8 20 8"/>
            <line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/>
          </svg>
        </span>
        <span class="qa-label">{{ t('dash_quick_new_protocol') }}</span>
        <svg class="qa-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><polyline points="9 18 15 12 9 6"/></svg>
      </NuxtLink>
    </div>

    <!-- Main content: panels + chart -->
    <div class="dash-content">
      <!-- Left column: recent experiments + recent alerts + animals mini -->
      <div class="dash-left">
        <!-- Recent experiments -->
        <div class="panel">
          <div class="panel__header">
            <h3 class="panel__title">🔬 {{ t('dashboard_recent') }}</h3>
            <NuxtLink to="/experiments" class="panel__link">{{ t('dash_see_all') }} →</NuxtLink>
          </div>
          <template v-if="store.loading">
            <div v-for="i in 3" :key="i" class="skeleton-row" />
          </template>
          <template v-else-if="store.stats.recent_experiments.length === 0">
            <p class="panel__empty">{{ t('dash_no_exp_short') }}</p>
          </template>
          <template v-else>
            <NuxtLink
              v-for="exp in store.stats.recent_experiments"
              :key="exp.id"
              :to="`/experiments/${exp.id}`"
              class="exp-row"
            >
              <div class="exp-row__info">
                <span class="exp-row__title">{{ exp.title }}</span>
                <span class="exp-row__type">{{ exp.type || '—' }}</span>
              </div>
              <span class="status-badge" :class="`status--${slugify(exp.status)}`">
                {{ STATUS_LABELS[exp.status] ?? exp.status }}
              </span>
            </NuxtLink>
          </template>
        </div>

        <!-- Recent alerts -->
        <div class="panel">
          <div class="panel__header">
            <h3 class="panel__title">🔔 {{ t('dashboard_alerts') }}</h3>
            <NuxtLink to="/alerts" class="panel__link">{{ t('dash_see_all') }} →</NuxtLink>
          </div>
          <template v-if="store.loading">
            <div v-for="i in 3" :key="i" class="skeleton-row" />
          </template>
          <template v-else-if="store.stats.recent_alerts.length === 0">
            <p class="panel__empty">{{ t('dash_no_alert') }}</p>
          </template>
          <template v-else>
            <div
              v-for="alert in store.stats.recent_alerts"
              :key="alert.id"
              class="alert-row"
              :class="`alert-row--${alert.level}`"
            >
              <span class="alert-row__dot" />
              <div class="alert-row__body">
                <span class="alert-row__title">{{ alert.title || alert.message }}</span>
                <span class="alert-row__meta">{{ alertMetaLabel(alert) }} · {{ formatDate(alert.created_at) }}</span>
              </div>
            </div>
          </template>
        </div>

        <!-- Animals mini panel -->
        <div v-if="store.stats.live_animals > 0 || store.stats.animals_to_wean > 0" class="panel panel--row">
          <div class="animal-mini" :class="{ 'animal-mini--warn': store.stats.animals_to_wean > 0 }">
            <span class="animal-mini__count">{{ store.stats.animals_to_wean }}</span>
            <span class="animal-mini__label">{{ t('dash_to_wean') }}</span>
          </div>
          <div class="animal-mini">
            <span class="animal-mini__count">{{ store.stats.active_matings }}</span>
            <span class="animal-mini__label">{{ t('dash_active_matings') }}</span>
          </div>
          <div class="animal-mini">
            <span class="animal-mini__count">{{ store.stats.live_animals }}</span>
            <span class="animal-mini__label">{{ t('dash_live_animals') }}</span>
          </div>
        </div>
      </div>

      <!-- Right column: doughnut chart -->
      <div class="dash-right">
        <div class="panel panel--chart">
          <h3 class="panel__title">{{ t('dash_exp_by_status') }}</h3>
          <div v-if="hasExpData" class="chart-wrap">
            <canvas ref="chartCanvas" />
          </div>
          <p v-else class="panel__empty">{{ t('dash_no_exp_short') }}</p>

          <!-- Legend -->
          <div v-if="hasExpData" class="chart-legend">
            <div
              v-for="(entry, i) in chartLegend"
              :key="entry.label"
              class="legend-item"
            >
              <span class="legend-dot" :style="{ background: entry.color }" />
              <span class="legend-label">{{ entry.label }}</span>
              <span class="legend-count">{{ entry.count }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useDashboardStore } from '~/stores/dashboard'
import { useAuthStore } from '~/stores/auth'

definePageMeta({})

const { t } = useI18n()
const { tag, fmtDateShort } = useI18nDate()
const store = useDashboardStore()

useHead({ title: () => `${t('nav_dashboard')} — NotaBene` })
const auth = useAuthStore()

const chartCanvas = ref<HTMLCanvasElement | null>(null)
let chartInstance: any = null

const firstName = computed(() => {
  const name = auth.user?.name || ''
  return name.split(' ')[0] || name
})

const todayLabel = computed(() =>
  new Date().toLocaleDateString(tag.value, {
    weekday: 'long', year: 'numeric', month: 'long', day: 'numeric',
  })
)

// Chart colours matching prototype
const STATUS_COLOURS: Record<string, string> = {
  'En cours': '#6366f1',
  'Terminée': '#10b981',
  'Suspendue': '#ef4444',
  'Planifiée': '#94a3b8',
}
const DEFAULT_COLOUR = '#cbd5e1'

const STATUS_LABELS = computed<Record<string, string>>(() => ({
  'En cours':  t('status_in_progress'),
  'Terminée':  t('status_completed'),
  'Suspendue': t('status_suspended'),
  'Planifiée': t('status_planned'),
}))

const hasExpData = computed(() =>
  Object.values(store.stats.experiments_by_status).some(v => v > 0)
)

const chartLegend = computed(() =>
  Object.entries(store.stats.experiments_by_status).map(([key, count]) => ({
    label: STATUS_LABELS.value[key] ?? key, count, color: STATUS_COLOURS[key] ?? DEFAULT_COLOUR,
  }))
)

const ALERT_CAT_KEYS: Record<string, string> = {
  stock_bas:       'alert_cat_stock_bas',
  peremption:      'alert_cat_peremption',
  expire:          'alert_cat_expire',
  commande_retard: 'alert_cat_commande_retard',
  sevrage:         'alert_cat_sevrage',
}

const ALERT_LEVEL_KEYS: Record<string, string> = {
  info:     'alert_level_info',
  warning:  'alert_level_warning',
  critical: 'alert_level_critical',
}

function alertMetaLabel(alert: { category?: string; level: string }): string {
  if (alert.category) {
    const key = ALERT_CAT_KEYS[alert.category]
    return key ? t(key) : alert.category
  }
  const key = ALERT_LEVEL_KEYS[alert.level]
  return key ? t(key) : alert.level
}

function slugify(s: string) {
  return s.toLowerCase().replace(/[^a-z0-9]/g, '-')
}

function formatDate(iso: string) {
  return fmtDateShort(iso)
}

async function renderChart() {
  if (!chartCanvas.value || !hasExpData.value) return

  const { Chart, ArcElement, DoughnutController, Tooltip, Legend } = await import('chart.js')
  Chart.register(ArcElement, DoughnutController, Tooltip, Legend)

  if (chartInstance) {
    chartInstance.destroy()
    chartInstance = null
  }

  const keys = Object.keys(store.stats.experiments_by_status)
  const labels = keys.map(k => STATUS_LABELS.value[k] ?? k)
  const data = Object.values(store.stats.experiments_by_status)
  const colors = keys.map(k => STATUS_COLOURS[k] ?? DEFAULT_COLOUR)

  chartInstance = new Chart(chartCanvas.value, {
    type: 'doughnut',
    data: {
      labels,
      datasets: [{ data, backgroundColor: colors, borderWidth: 0, hoverOffset: 6 }],
    },
    options: {
      cutout: '68%',
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: ctx => ` ${ctx.label}: ${ctx.parsed}`,
          },
        },
      },
    },
  })
}

onMounted(async () => {
  await store.fetchStats()
  await nextTick()
  renderChart()
})

watch(() => store.stats.experiments_by_status, async () => {
  await nextTick()
  renderChart()
})

onUnmounted(() => {
  chartInstance?.destroy()
})
</script>

<style scoped>
.dashboard {
  display: flex;
  flex-direction: column;
  gap: var(--spacing-lg);
  padding: var(--spacing-lg);
}

/* Header */
.dash-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--spacing-md);
  flex-wrap: wrap;
}
.dash-greeting {
  font-size: var(--font-xl);
  font-weight: 700;
  color: var(--color-text);
  margin: 0;
}
.dash-date {
  font-size: var(--font-sm);
  color: var(--color-text-muted);
  margin: 4px 0 0;
  text-transform: capitalize;
}
.btn {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 8px 18px;
  border-radius: var(--radius-md);
  font-size: var(--font-sm);
  font-weight: 500;
  cursor: pointer;
  border: none;
  text-decoration: none;
  transition: opacity 0.15s;
}
.btn--primary { background: var(--color-primary); color: #fff; }
.btn--primary:hover { opacity: 0.88; }

/* Stat grid */
.stat-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: var(--spacing-md);
}
@media (max-width: 900px) { .stat-grid { grid-template-columns: repeat(2, 1fr); } }
@media (max-width: 500px) { .stat-grid { grid-template-columns: 1fr; } }

.stat-card {
  display: flex;
  align-items: center;
  gap: var(--spacing-md);
  padding: 20px 22px;
  background: linear-gradient(135deg, var(--surface) 0%, var(--surface2) 100%);
  border-radius: var(--radius-lg);
  border: 1px solid var(--border2);
  transition: transform 0.15s, box-shadow 0.15s, border-color 0.15s;
  box-shadow: 0 2px 12px rgba(0,0,0,.35);
  position: relative; overflow: hidden;
}
.stat-card:hover { transform: translateY(-2px); box-shadow: 0 8px 28px rgba(0,0,0,.5); border-color: var(--border3); }

.stat-card__icon {
  width: 48px; height: 48px;
  border-radius: var(--radius-md);
  display: flex; align-items: center; justify-content: center;
  flex-shrink: 0;
}
.stat-card__icon svg { width: 24px; height: 24px; }

.stat-card--blue  .stat-card__icon { background: rgba(99,102,241,.15);  color: #818cf8; }
.stat-card--green .stat-card__icon { background: rgba(16,185,129,.15);  color: #34d399; }
.stat-card--orange .stat-card__icon { background: rgba(245,158,11,.15); color: #fbbf24; }
.stat-card--purple .stat-card__icon { background: rgba(168,85,247,.15); color: #c084fc; }

.stat-card__body { display: flex; flex-direction: column; gap: 3px; flex: 1; min-width: 0; overflow: hidden; }
.stat-card__label { font-size: var(--font-xs); font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: .07em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.stat-card__value { font-size: 2rem; font-weight: 800; color: var(--white); line-height: 1.1; }
.stat-card__sub   { font-size: var(--font-xs); color: var(--text2); }

@keyframes pulse-border {
  0%, 100% { box-shadow: 0 0 0 0 rgba(245,158,11,.4); }
  50%       { box-shadow: 0 0 0 6px rgba(245,158,11,0); }
}
.stat-card--pulse { animation: pulse-border 2s ease-in-out infinite; }

/* Skeleton */
.stat-grid--loading .stat-card__value { background: var(--color-bg-alt); color: transparent; border-radius: 4px; }

/* Main content */
.dash-content {
  display: grid;
  grid-template-columns: 1fr 360px;
  gap: var(--spacing-lg);
  align-items: start;
}
@media (max-width: 1024px) { .dash-content { grid-template-columns: 1fr; } }

.dash-left { display: flex; flex-direction: column; gap: var(--spacing-md); }

/* Panels */
.panel {
  background: var(--surface);
  border-radius: var(--radius-lg);
  border: 1px solid var(--border2);
  padding: var(--spacing-md) var(--spacing-lg);
  box-shadow: 0 2px 12px rgba(0,0,0,.3);
}
.panel--row {
  display: flex;
  gap: var(--spacing-md);
  flex-wrap: wrap;
  align-items: center;
}
.panel--chart { display: flex; flex-direction: column; gap: var(--spacing-md); }

.panel__header { display: flex; align-items: center; justify-content: space-between; margin-bottom: var(--spacing-sm); }
.panel__title  { font-size: var(--font-base); font-weight: 600; color: var(--color-text); margin: 0; }
.panel__link   { font-size: var(--font-xs); color: var(--color-primary); text-decoration: none; }
.panel__link:hover { text-decoration: underline; }
.panel__empty  { font-size: var(--font-sm); color: var(--color-text-muted); padding: var(--spacing-md) 0; text-align: center; margin: 0; }

/* Experiment rows */
.exp-row {
  display: flex; align-items: center; justify-content: space-between;
  padding: 10px 0;
  border-bottom: 1px solid var(--color-border-soft, var(--color-border));
  text-decoration: none;
  gap: var(--spacing-sm);
  transition: background 0.1s;
  border-radius: var(--radius-sm);
}
.exp-row:last-child { border-bottom: none; }
.exp-row:hover { background: var(--color-bg-alt); }
.exp-row__info { display: flex; flex-direction: column; gap: 2px; overflow: hidden; }
.exp-row__title { font-size: var(--font-sm); font-weight: 500; color: var(--color-text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.exp-row__type  { font-size: var(--font-xs); color: var(--color-text-muted); }

.status-badge {
  font-size: var(--font-xs); font-weight: 500;
  padding: 2px 8px; border-radius: 9999px;
  white-space: nowrap; flex-shrink: 0;
}
.status--en-cours   { background: rgba(99,102,241,.12);  color: #6366f1; }
.status--termin-e   { background: rgba(16,185,129,.12);  color: #10b981; }
.status--suspendue  { background: rgba(239,68,68,.12);   color: #ef4444; }
.status--planifi-e  { background: rgba(148,163,184,.15); color: #64748b; }

/* Alert rows */
.alert-row {
  display: flex; align-items: flex-start; gap: var(--spacing-sm);
  padding: 10px 0;
  border-bottom: 1px solid var(--color-border-soft, var(--color-border));
}
.alert-row:last-child { border-bottom: none; }
.alert-row__dot {
  width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; margin-top: 5px;
}
.alert-row--info     .alert-row__dot { background: #3b82f6; }
.alert-row--warning  .alert-row__dot { background: #f59e0b; }
.alert-row--critical .alert-row__dot { background: #ef4444; }
.alert-row__body { display: flex; flex-direction: column; gap: 2px; overflow: hidden; }
.alert-row__title { font-size: var(--font-sm); color: var(--color-text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.alert-row__meta  { font-size: var(--font-xs); color: var(--color-text-muted); }

/* Animals mini */
.animal-mini {
  display: flex; flex-direction: column; align-items: center;
  padding: var(--spacing-sm) var(--spacing-md);
  background: var(--color-bg-alt);
  border-radius: var(--radius-md);
  flex: 1; min-width: 80px;
}
.animal-mini--warn .animal-mini__count { color: #f59e0b; }
.animal-mini__count { font-size: 1.5rem; font-weight: 700; color: var(--color-text); }
.animal-mini__label { font-size: var(--font-xs); color: var(--color-text-muted); text-align: center; margin-top: 2px; }

/* Chart */
.chart-wrap { max-width: 240px; margin: 0 auto; }
.chart-legend { display: flex; flex-direction: column; gap: 6px; }
.legend-item { display: flex; align-items: center; gap: 8px; font-size: var(--font-sm); }
.legend-dot { width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0; }
.legend-label { flex: 1; color: var(--color-text-secondary); }
.legend-count { font-weight: 600; color: var(--color-text); }

/* Skeleton rows */
.skeleton-row {
  height: 40px; background: var(--color-bg-alt);
  border-radius: var(--radius-sm); margin-bottom: 8px;
  animation: pulse 1.5s ease-in-out infinite;
}
@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.5} }

/* Quick Actions */
.quick-actions {
  display: flex; flex-direction: column; gap: 2px;
  background: var(--surface);
  border: 1px solid var(--border2);
  border-radius: var(--radius-lg);
  overflow: hidden;
}
.qa-btn {
  display: flex; align-items: center; gap: 12px;
  padding: 13px 16px;
  background: transparent;
  border: none;
  border-bottom: 1px solid var(--border);
  font-size: 14px; font-weight: 500;
  color: var(--text); text-decoration: none;
  transition: background .15s, color .15s;
  -webkit-tap-highlight-color: transparent;
}
.qa-btn:hover { background: rgba(16,185,129,.07); color: #34d399; }
.qa-btn:last-child { border-bottom: none; }
.qa-btn:active { background: rgba(16,185,129,.14); }
.qa-icon {
  width: 34px; height: 34px; border-radius: 9px;
  display: flex; align-items: center; justify-content: center;
  flex-shrink: 0;
}
.qa-icon svg { width: 16px; height: 16px; }
.qa-icon--blue   { background: rgba(99,102,241,.18); color: #818cf8; }
.qa-icon--green  { background: rgba(16,185,129,.15); color: #34d399; }
.qa-icon--purple { background: rgba(168,85,247,.15); color: #c084fc; }
.qa-label { flex: 1; }
.qa-arrow { width: 15px; height: 15px; color: var(--border3); flex-shrink: 0; }

/* Stat card top color bars */
.stat-card { position: relative; overflow: hidden; }
.stat-card::before {
  content: ''; position: absolute; top: 0; left: 0; right: 0; height: 2.5px;
  opacity: 0.85;
}
.stat-card--blue::before   { background: linear-gradient(90deg, #6366f1, transparent); }
.stat-card--green::before  { background: linear-gradient(90deg, #10b981, transparent); }
.stat-card--orange::before { background: linear-gradient(90deg, #f59e0b, transparent); }
.stat-card--purple::before { background: linear-gradient(90deg, #a855f7, transparent); }

/* Mobile improvements */
@media (max-width: 768px) {
  /* Remove double padding — .main already provides outer spacing */
  .dashboard { padding: 0; gap: var(--spacing-md); }

  /* Header: stack title + full-width CTA */
  .dash-header { flex-direction: column; align-items: stretch; gap: var(--spacing-sm); }
  .btn { width: 100%; justify-content: center; min-height: 44px; }

  /* Reduce panel side padding for more content width */
  .panel { padding: var(--spacing-md); }

  .stat-card__value { font-size: 1.6rem; }
}

@media (max-width: 480px) {
  .stat-grid { grid-template-columns: repeat(2, 1fr); gap: 10px; }
  .stat-card { padding: 12px 14px; gap: 10px; }
  .stat-card__icon { width: 36px; height: 36px; border-radius: 8px; }
  .stat-card__icon svg { width: 18px; height: 18px; }
  .stat-card__label { font-size: 10px; letter-spacing: .04em; }
  .stat-card__value { font-size: 1.6rem; }
}
</style>
