<!--
  ─────────────────────────────────────────────────────────────────────────────
  NotaBene — AdminSystemHealth.vue
  Service status cards, alert engine, websocket, storage breakdown, sentry errors
  ─────────────────────────────────────────────────────────────────────────────
-->
<script setup lang="ts">
import type { SystemHealth } from '~/types'
const { t } = useI18n()

defineProps<{
  health: SystemHealth | null
  loading: boolean
}>()

const emit = defineEmits<{
  triggerAlertEngine: []
}>()

function statusDot(status: string): string {
  const map: Record<string, string> = {
    healthy: 'admin-dot-green',
    degraded: 'admin-dot-orange',
    down: 'admin-dot-red',
  }
  return map[status] || 'admin-dot-grey'
}

function statusLabel(status: string): string {
  const map: Record<string, string> = {
    healthy: 'OK',
    degraded: t('admin_health_degraded'),
    down: t('admin_health_down'),
  }
  return map[status] || status
}

function formatLatency(ms: number): string {
  return ms < 1 ? '< 1 ms' : ms < 1000 ? `${Math.round(ms)} ms` : `${(ms / 1000).toFixed(1)} s`
}

function levelBadge(level: string): string {
  const map: Record<string, string> = {
    error: 'badge-red', warning: 'badge-orange', info: 'badge-blue',
  }
  return map[level] || 'badge-grey'
}
</script>

<template>
  <div v-if="loading" class="admin-loading">{{ t('general_loading') }}</div>

  <div v-else-if="health" class="admin-system">
    <!-- Services -->
    <div class="admin-section">
      <h3 class="admin-section-title">Services</h3>
      <div class="admin-service-grid">
        <!-- PostgreSQL -->
        <div class="admin-service-card">
          <div class="admin-service-header">
            <span class="admin-service-name">PostgreSQL</span>
            <span class="admin-dot" :class="statusDot(health.services.postgres.status)"></span>
          </div>
          <div class="admin-service-body">
            <span class="admin-service-status">{{ statusLabel(health.services.postgres.status) }}</span>
            <span class="admin-service-latency">{{ formatLatency(health.services.postgres.latency_ms) }}</span>
          </div>
          <div v-if="health.services.postgres.message" class="admin-service-msg">{{ health.services.postgres.message }}</div>
        </div>

        <!-- Redis -->
        <div class="admin-service-card">
          <div class="admin-service-header">
            <span class="admin-service-name">Redis</span>
            <span class="admin-dot" :class="statusDot(health.services.redis.status)"></span>
          </div>
          <div class="admin-service-body">
            <span class="admin-service-status">{{ statusLabel(health.services.redis.status) }}</span>
            <span class="admin-service-latency">{{ formatLatency(health.services.redis.latency_ms) }}</span>
          </div>
          <div v-if="health.services.redis.message" class="admin-service-msg">{{ health.services.redis.message }}</div>
        </div>

        <!-- MinIO -->
        <div class="admin-service-card">
          <div class="admin-service-header">
            <span class="admin-service-name">MinIO</span>
            <span class="admin-dot" :class="statusDot(health.services.minio.status)"></span>
          </div>
          <div class="admin-service-body">
            <span class="admin-service-status">{{ statusLabel(health.services.minio.status) }}</span>
            <span class="admin-service-latency">{{ formatLatency(health.services.minio.latency_ms) }}</span>
          </div>
          <div v-if="health.services.minio.message" class="admin-service-msg">{{ health.services.minio.message }}</div>
        </div>
      </div>
    </div>

    <!-- Alert Engine + WebSocket row -->
    <div class="admin-engine-row">
      <div class="admin-section admin-section-half">
        <h3 class="admin-section-title">{{ t('admin_alert_engine_title') }}</h3>
        <div class="admin-engine-card">
          <div class="admin-engine-info">
            <div class="admin-engine-stat">
              <span class="admin-engine-label">{{ t('admin_last_run') }}</span>
              <span class="admin-engine-value">{{ health.alert_engine.last_run ? new Date(health.alert_engine.last_run).toLocaleString() : t('admin_never') }}</span>
            </div>
            <div class="admin-engine-stat">
              <span class="admin-engine-label">{{ t('admin_next_run') }}</span>
              <span class="admin-engine-value">{{ health.alert_engine.next_run ? new Date(health.alert_engine.next_run).toLocaleString() : '—' }}</span>
            </div>
            <div class="admin-engine-stat">
              <span class="admin-engine-label">{{ t('admin_col_status') }}</span>
              <span class="badge" :class="health.alert_engine.status === 'running' ? 'badge-green' : 'badge-grey'">
                {{ health.alert_engine.status === 'running' ? t('admin_engine_running') : t('admin_engine_waiting') }}
              </span>
            </div>
          </div>
          <button class="btn btn-orange" @click="emit('triggerAlertEngine')" style="margin-top: 12px;">
            {{ t('admin_run_now') }}
          </button>
        </div>
      </div>

      <div class="admin-section admin-section-half">
        <h3 class="admin-section-title">WebSocket</h3>
        <div class="admin-ws-card">
          <div class="admin-ws-stat">
            <span class="admin-ws-count">{{ health.websocket.active_connections }}</span>
            <span class="admin-ws-label">{{ t('admin_ws_connections') }}</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Storage Breakdown -->
    <div class="admin-section">
      <h3 class="admin-section-title">{{ t('admin_storage_by_team') }}</h3>
      <div class="table-card">
        <table v-if="health.storage_breakdown.length > 0">
          <thead>
            <tr>
              <th>{{ t('admin_col_name') }}</th>
              <th>{{ t('admin_col_experiments') }}</th>
              <th>{{ t('exp_file_col_name') }}</th>
              <th>{{ t('admin_col_storage') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="s in health.storage_breakdown" :key="s.team_id">
              <td class="admin-td-name">{{ s.team_name }}</td>
              <td class="admin-td-num">{{ s.experiments }}</td>
              <td class="admin-td-num">{{ s.files }}</td>
              <td class="admin-td-num">{{ s.size_mb }}</td>
            </tr>
          </tbody>
        </table>
        <div v-else class="admin-td-muted" style="padding: 20px; text-align: center;">{{ t('admin_no_data') }}</div>
      </div>
    </div>

    <!-- Sentry errors -->
    <div class="admin-section">
      <h3 class="admin-section-title">{{ t('admin_sentry_errors_title') }}</h3>
      <div v-if="health.sentry_errors && health.sentry_errors.length > 0" class="admin-sentry-list">
        <div v-for="err in health.sentry_errors" :key="err.id" class="admin-sentry-item">
          <span class="badge" :class="levelBadge(err.level)">{{ err.level }}</span>
          <span class="admin-sentry-msg">{{ err.message }}</span>
          <span class="admin-sentry-count">×{{ err.count }}</span>
          <span class="admin-sentry-time">{{ new Date(err.timestamp).toLocaleString() }}</span>
        </div>
      </div>
      <div v-else class="admin-td-muted" style="padding: 16px 0;">
        {{ t('admin_system_sentry_none') }}
      </div>
    </div>
  </div>

  <div v-else class="admin-td-muted" style="padding: 40px; text-align: center;">
    Impossible de charger les données système.
  </div>
</template>

<style scoped>
.admin-system { display: flex; flex-direction: column; gap: 24px; }
.admin-section { display: flex; flex-direction: column; gap: 12px; }
.admin-section-title { font-size: 15px; font-weight: 700; color: #fff; }
.admin-service-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }
@media (max-width: 768px) { .admin-service-grid { grid-template-columns: 1fr; } }

.admin-service-card {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 12px; padding: 16px; display: flex; flex-direction: column; gap: 8px;
}
.admin-service-header { display: flex; align-items: center; justify-content: space-between; }
.admin-service-name { font-weight: 600; color: var(--text); }
.admin-service-body { display: flex; align-items: center; gap: 12px; font-size: 13px; }
.admin-service-status { color: var(--text2); }
.admin-service-latency { color: var(--muted); }
.admin-service-msg { font-size: 12px; color: var(--orange); }

.admin-dot {
  width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0;
}
.admin-dot-green { background: var(--green); box-shadow: 0 0 6px var(--green); }
.admin-dot-orange { background: var(--orange); box-shadow: 0 0 6px var(--orange); }
.admin-dot-red { background: var(--red); box-shadow: 0 0 6px var(--red); }
.admin-dot-grey { background: var(--muted); }

.admin-engine-row { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }
@media (max-width: 768px) { .admin-engine-row { grid-template-columns: 1fr; } }
.admin-section-half { min-width: 0; }

.admin-engine-card {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 12px; padding: 16px;
}
.admin-engine-info { display: flex; flex-direction: column; gap: 10px; }
.admin-engine-stat { display: flex; justify-content: space-between; align-items: center; }
.admin-engine-label { font-size: 13px; color: var(--muted); }
.admin-engine-value { font-size: 13px; color: var(--text); }

.admin-ws-card {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 12px; padding: 24px; text-align: center;
}
.admin-ws-count { font-size: 36px; font-weight: 800; color: var(--orange); display: block; }
.admin-ws-label { font-size: 13px; color: var(--muted); margin-top: 4px; display: block; }

.btn-orange {
  background: var(--orange); color: #000; border: none;
  padding: 8px 16px; border-radius: 8px; font-weight: 700; cursor: pointer; font-size: 13px;
}
.btn-orange:hover { opacity: 0.85; }

.admin-td-name { font-weight: 600; color: var(--text); }
.admin-td-num { font-weight: 600; color: var(--text); }
.admin-td-muted { color: var(--muted); font-size: 13px; }

.admin-sentry-list { display: flex; flex-direction: column; gap: 8px; }
.admin-sentry-item {
  display: flex; align-items: center; gap: 10px;
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 8px; padding: 10px 14px; font-size: 13px;
}
.admin-sentry-msg { flex: 1; color: var(--text); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.admin-sentry-count { color: var(--red); font-weight: 600; }
.admin-sentry-time { color: var(--muted); font-size: 12px; white-space: nowrap; }
.admin-loading { text-align: center; padding: 40px; color: var(--muted); }
</style>
