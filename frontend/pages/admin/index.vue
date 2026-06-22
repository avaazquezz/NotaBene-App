<!--
  ─────────────────────────────────────────────────────────────────────────────
  NotaBene — Admin Dashboard (Platform Overview)
  6 KPI cards, 2 area charts (registrations/week, experiments/week),
  team health table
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

  // Registrations chart
  if (regChartCanvas.value && store.stats.registrations_per_week.length > 0) {
    if (regChart) regChart.destroy()
    const data = store.stats.registrations_per_week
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

  // Experiments chart
  if (expChartCanvas.value && store.stats.experiments_per_week.length > 0) {
    if (expChart) expChart.destroy()
    const data = store.stats.experiments_per_week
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
  await store.fetchStats()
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
      <AdminStatCard
        icon="users" :label="t('admin_stat_users')" :value="store.stats?.total_users ?? '—'"
        variant="blue"
      />
      <AdminStatCard
        icon="teams" :label="t('admin_stat_teams')" :value="store.stats?.total_teams ?? '—'"
        variant="green"
      />
      <AdminStatCard
        icon="storage" :label="t('admin_stat_storage')"
        :value="`${store.stats?.total_storage ?? '—'} ${store.stats?.storage_unit || ''}`"
        variant="purple"
      />
      <AdminStatCard
        icon="sessions" :label="t('admin_stat_sessions')" :value="store.stats?.active_sessions ?? '—'"
        variant="orange"
      />
      <AdminStatCard
        icon="experiments" :label="t('admin_stat_experiments')" :value="store.stats?.total_experiments ?? '—'"
        variant="blue"
      />
      <AdminStatCard
        icon="alerts" :label="t('admin_stat_alerts')" :value="store.stats?.active_alerts ?? '—'"
        :variant="(store.stats?.active_alerts ?? 0) > 0 ? 'red' : 'green'"
      />
    </div>

    <!-- Charts -->
    <div class="admin-charts-row">
      <div class="admin-chart-card" v-if="store.stats?.registrations_per_week?.length">
        <h3 class="admin-chart-title">{{ t('admin_chart_registrations') }}</h3>
        <div class="admin-chart-wrap">
          <canvas ref="regChartCanvas" />
        </div>
      </div>
      <div class="admin-chart-card" v-if="store.stats?.experiments_per_week?.length">
        <h3 class="admin-chart-title">{{ t('admin_chart_experiments') }}</h3>
        <div class="admin-chart-wrap">
          <canvas ref="expChartCanvas" />
        </div>
      </div>
    </div>

    <!-- Team Health Table -->
    <div class="table-card">
      <div class="table-top">
        <h3>{{ t('admin_team_health') }}</h3>
      </div>
      <div v-if="store.loading" class="admin-loading">{{ t('general_loading') }}</div>
      <table v-else-if="store.stats?.team_health?.length">
        <thead>
          <tr>
            <th>{{ t('admin_col_team') }}</th>
            <th>{{ t('admin_col_plan') }}</th>
            <th>{{ t('admin_col_members') }}</th>
            <th>{{ t('admin_col_experiments') }}</th>
            <th>{{ t('admin_col_last_activity') }}</th>
            <th>{{ t('admin_col_status') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="th in store.stats.team_health" :key="th.id">
            <td class="admin-td-name">{{ th.name }}</td>
            <td>
              <span class="badge" :class="th.plan === 'pro' || th.plan === 'enterprise' ? 'badge-blue' : 'badge-grey'">
                {{ th.plan || 'Free' }}
              </span>
            </td>
            <td class="admin-td-num">{{ th.members }}</td>
            <td class="admin-td-num">{{ th.experiments }}</td>
            <td class="admin-td-muted">{{ th.last_activity_at ? new Date(th.last_activity_at).toLocaleDateString() : t('admin_never') }}</td>
            <td>
              <span class="badge" :class="th.status === 'active' ? 'badge-green' : th.status === 'suspended' ? 'badge-red' : 'badge-grey'">
                {{ th.status === 'active' ? t('admin_status_active') : th.status === 'suspended' ? t('admin_status_suspended') : th.status }}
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
