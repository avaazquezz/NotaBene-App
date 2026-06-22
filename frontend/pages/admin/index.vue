<!--
  ─────────────────────────────────────────────────────────────────────────────
  NotaBene — Admin Dashboard (Platform Overview)
  6 KPI cards, 2 area charts (registrations/week, experiments/week),
  team health table from store.teams
  ─────────────────────────────────────────────────────────────────────────────
-->
<script setup lang="ts">
import { useAdminStore } from '~/stores/admin'
const { t } = useI18n()

definePageMeta({ middleware: ['admin'], layout: 'admin' })

const store = useAdminStore()

const regChartCanvas = ref<HTMLCanvasElement | null>(null)
const expChartCanvas = ref<HTMLCanvasElement | null>(null)
let regChart: any = null
let expChart: any = null

async function renderCharts() {
  if (!store.stats) return
  const { Chart, CategoryScale, LinearScale, PointElement, LineElement, Filler, Tooltip, Legend, LineController } = await import('chart.js')
  Chart.register(CategoryScale, LinearScale, PointElement, LineElement, Filler, Tooltip, Legend, LineController)

  const gridColor = 'rgba(0,212,255,0.06)'
  const textColor = '#5c7fa0'

  if (regChartCanvas.value && store.stats.registrations_by_week.length > 0) {
    if (regChart) regChart.destroy()
    const data = store.stats.registrations_by_week
    regChart = new Chart(regChartCanvas.value, {
      type: 'line',
      data: {
        labels: data.map((d) => d.week),
        datasets: [{
          label: t('admin_stat_signups'),
          data: data.map((d) => d.count),
          borderColor: '#ffab40',
          backgroundColor: 'rgba(255,171,64,0.08)',
          fill: true,
          tension: 0.4,
          pointRadius: 3,
          pointBackgroundColor: '#ffab40',
          borderWidth: 2,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { grid: { color: gridColor }, ticks: { color: textColor, font: { size: 11 } } },
          y: { grid: { color: gridColor }, ticks: { color: textColor, font: { size: 11 } }, beginAtZero: true },
        },
      },
    })
  }

  if (expChartCanvas.value && store.stats.experiments_by_week.length > 0) {
    if (expChart) expChart.destroy()
    const data = store.stats.experiments_by_week
    expChart = new Chart(expChartCanvas.value, {
      type: 'line',
      data: {
        labels: data.map((d) => d.week),
        datasets: [{
          label: t('admin_stat_experiments'),
          data: data.map((d) => d.count),
          borderColor: '#00d4ff',
          backgroundColor: 'rgba(0,212,255,0.08)',
          fill: true,
          tension: 0.4,
          pointRadius: 3,
          pointBackgroundColor: '#00d4ff',
          borderWidth: 2,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { grid: { color: gridColor }, ticks: { color: textColor, font: { size: 11 } } },
          y: { grid: { color: gridColor }, ticks: { color: textColor, font: { size: 11 } }, beginAtZero: true },
        },
      },
    })
  }
}

onMounted(async () => {
  await Promise.all([store.fetchStats(), store.fetchTeams({ limit: '20' })])
  await nextTick()
  renderCharts()
})

watch(() => store.stats, async () => {
  await nextTick()
  renderCharts()
})

onUnmounted(() => {
  regChart?.destroy()
  expChart?.destroy()
})
</script>

<template>
  <div class="admin-page">
    <div class="page-header">
      <div>
        <h1 class="page-title">{{ t('admin_dashboard_title') }}</h1>
        <p class="page-subtitle">{{ t('admin_dashboard_subtitle') }}</p>
      </div>
    </div>

    <!-- KPI Cards -->
    <div class="admin-stats-grid">
      <div class="admin-kpi-card admin-kpi-blue">
        <div class="admin-kpi-icon">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="20" height="20">
            <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/>
            <path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>
          </svg>
        </div>
        <div class="admin-kpi-body">
          <div class="admin-kpi-label">{{ t('admin_stat_users') }}</div>
          <div class="admin-kpi-value">{{ store.stats?.users.total ?? '—' }}</div>
          <div class="admin-kpi-sub">+{{ store.stats?.users.new_this_week ?? 0 }} {{ t('admin_kpi_this_week') }}</div>
        </div>
      </div>

      <div class="admin-kpi-card admin-kpi-green">
        <div class="admin-kpi-icon">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="20" height="20">
            <path d="M12 2L2 7l10 5 10-5-10-5z"/><path d="M2 17l10 5 10-5"/><path d="M2 12l10 5 10-5"/>
          </svg>
        </div>
        <div class="admin-kpi-body">
          <div class="admin-kpi-label">{{ t('admin_stat_teams') }}</div>
          <div class="admin-kpi-value">{{ store.stats?.teams.total ?? '—' }}</div>
          <div class="admin-kpi-sub">{{ store.stats?.teams.total !== undefined ? store.stats.teams.total - store.stats.teams.active : 0 }} {{ t('admin_kpi_suspended') }}</div>
        </div>
      </div>

      <div class="admin-kpi-card admin-kpi-purple">
        <div class="admin-kpi-icon">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="20" height="20">
            <ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/>
            <path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/>
          </svg>
        </div>
        <div class="admin-kpi-body">
          <div class="admin-kpi-label">{{ t('admin_stat_storage') }}</div>
          <div class="admin-kpi-value">{{ store.stats?.storage.total_gb.toFixed(2) ?? '—' }} GB</div>
          <div class="admin-kpi-sub">{{ store.stats?.storage.by_team.length ?? 0 }} {{ t('admin_kpi_teams_using') }}</div>
        </div>
      </div>

      <div class="admin-kpi-card admin-kpi-orange">
        <div class="admin-kpi-icon">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="20" height="20">
            <rect x="2" y="3" width="20" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/>
            <line x1="12" y1="17" x2="12" y2="21"/>
          </svg>
        </div>
        <div class="admin-kpi-body">
          <div class="admin-kpi-label">{{ t('admin_stat_sessions') }}</div>
          <div class="admin-kpi-value">{{ store.stats?.active_sessions ?? '—' }}</div>
          <div class="admin-kpi-sub">{{ t('admin_kpi_active_now') }}</div>
        </div>
      </div>

      <div class="admin-kpi-card admin-kpi-blue">
        <div class="admin-kpi-icon">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="20" height="20">
            <path d="M9 3H5a2 2 0 0 0-2 2v4m6-6h10a2 2 0 0 1 2 2v4M9 3v18m0 0h10a2 2 0 0 0 2-2V9M9 21H5a2 2 0 0 1-2-2V9m0 0h18"/>
          </svg>
        </div>
        <div class="admin-kpi-body">
          <div class="admin-kpi-label">{{ t('admin_stat_experiments') }}</div>
          <div class="admin-kpi-value">{{ store.stats?.experiments.total ?? '—' }}</div>
          <div class="admin-kpi-sub">+{{ store.stats?.experiments.created_this_week ?? 0 }} {{ t('admin_kpi_this_week') }}</div>
        </div>
      </div>

      <div class="admin-kpi-card" :class="(store.stats?.alerts_unresolved ?? 0) > 0 ? 'admin-kpi-red' : 'admin-kpi-green'">
        <div class="admin-kpi-icon">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="20" height="20">
            <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/>
          </svg>
        </div>
        <div class="admin-kpi-body">
          <div class="admin-kpi-label">{{ t('admin_stat_alerts') }}</div>
          <div class="admin-kpi-value">{{ store.stats?.alerts_unresolved ?? '—' }}</div>
          <div class="admin-kpi-sub">{{ t('admin_kpi_unresolved') }}</div>
        </div>
      </div>
    </div>

    <!-- Charts -->
    <div class="admin-charts-row">
      <div class="admin-chart-card" v-if="store.stats?.registrations_by_week?.length">
        <h3 class="admin-chart-title">{{ t('admin_chart_registrations') }}</h3>
        <div class="admin-chart-wrap">
          <canvas ref="regChartCanvas" />
        </div>
      </div>
      <div class="admin-chart-card" v-if="store.stats?.experiments_by_week?.length">
        <h3 class="admin-chart-title">{{ t('admin_chart_experiments') }}</h3>
        <div class="admin-chart-wrap">
          <canvas ref="expChartCanvas" />
        </div>
      </div>
    </div>

    <!-- Team Health Table (from store.teams) -->
    <div class="table-card">
      <div class="table-top">
        <h3>{{ t('admin_team_health') }}</h3>
      </div>
      <div v-if="store.loading" class="admin-loading">{{ t('general_loading') }}</div>
      <table v-else-if="store.teams.length">
        <thead>
          <tr>
            <th>{{ t('admin_col_team') }}</th>
            <th>{{ t('admin_col_plan') }}</th>
            <th>{{ t('admin_col_members') }}</th>
            <th>{{ t('admin_col_last_activity') }}</th>
            <th>{{ t('admin_col_status') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="team in store.teams" :key="team.id">
            <td class="admin-td-name">{{ team.name }}</td>
            <td>
              <span class="badge" :class="team.plan === 'pro' || team.plan === 'enterprise' ? 'badge-blue' : 'badge-grey'">
                {{ team.plan || 'Free' }}
              </span>
            </td>
            <td class="admin-td-num">{{ team.members_count ?? '—' }}</td>
            <td class="admin-td-muted">{{ team.last_activity_at ? new Date(team.last_activity_at).toLocaleDateString() : t('admin_never') }}</td>
            <td>
              <span class="badge" :class="team.is_active ? 'badge-green' : 'badge-red'">
                {{ team.is_active ? t('admin_status_active') : t('admin_status_suspended') }}
              </span>
            </td>
          </tr>
        </tbody>
      </table>
      <div v-else class="empty"><h3>{{ t('admin_no_data') }}</h3></div>
    </div>
  </div>
</template>

<style scoped>
.admin-page { display: flex; flex-direction: column; gap: 24px; }
.admin-stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 16px;
}

/* KPI Cards */
.admin-kpi-card {
  display: flex; align-items: center; gap: 16px;
  padding: 20px; border-radius: 14px; border: 1px solid var(--border);
  background: var(--surface);
}
.admin-kpi-icon {
  width: 44px; height: 44px; border-radius: 10px;
  display: flex; align-items: center; justify-content: center; flex-shrink: 0;
}
.admin-kpi-body { display: flex; flex-direction: column; gap: 2px; }
.admin-kpi-label { font-size: 11px; font-weight: 600; color: var(--muted); text-transform: uppercase; letter-spacing: .6px; }
.admin-kpi-value { font-size: 24px; font-weight: 800; color: #fff; line-height: 1.1; }
.admin-kpi-sub { font-size: 12px; color: var(--muted); }

.admin-kpi-blue  .admin-kpi-icon { background: rgba(0,180,255,.12); color: #00d4ff; }
.admin-kpi-green .admin-kpi-icon { background: rgba(16,185,129,.12); color: #34d399; }
.admin-kpi-purple .admin-kpi-icon { background: rgba(139,92,246,.12); color: #a78bfa; }
.admin-kpi-orange .admin-kpi-icon { background: rgba(255,171,64,.12); color: #ffab40; }
.admin-kpi-red   .admin-kpi-icon { background: rgba(239,68,68,.12); color: #f87171; }

.admin-charts-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 24px;
}
@media (max-width: 900px) { .admin-charts-row { grid-template-columns: 1fr; } }
.admin-chart-card {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 14px; padding: 20px;
}
.admin-chart-title { font-size: 14px; font-weight: 700; color: #fff; margin-bottom: 16px; }
.admin-chart-wrap { height: 220px; position: relative; }
.admin-td-name { font-weight: 600; color: var(--text); }
.admin-td-num { font-weight: 600; color: var(--text); }
.admin-td-muted { color: var(--muted); font-size: 13px; }
.admin-loading { text-align: center; padding: 40px; color: var(--muted); }
</style>
