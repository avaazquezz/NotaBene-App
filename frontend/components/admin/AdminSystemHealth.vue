<!--
  ─────────────────────────────────────────────────────────────────────────────
  NotaBene — AdminSystemHealth.vue
  5 service cards (postgres, redis, minio, api, frontend), alert engine,
  websocket + refresh tokens, storage breakdown, sentry errors
  ─────────────────────────────────────────────────────────────────────────────
-->
<script setup lang="ts">
import type { SystemHealth, StorageBreakdown } from '~/types'
const { t } = useI18n()

const props = defineProps<{
  health: SystemHealth | null
  storageBreakdown: StorageBreakdown[]
  loading: boolean
  triggering?: boolean
}>()

const emit = defineEmits<{
  triggerAlertEngine: []
}>()

function statusDot(status: string): string {
  if (status === 'ok') return 'admin-dot-green'
  if (status === 'error') return 'admin-dot-red'
  return 'admin-dot-grey'
}

function statusLabel(status: string): string {
  if (status === 'ok') return 'OK'
  if (status === 'error') return t('admin_health_down')
  return '—'
}

function formatLatency(ms: number | null | undefined): string {
  if (ms == null) return '—'
  return ms < 1 ? '< 1 ms' : ms < 1000 ? `${Math.round(ms)} ms` : `${(ms / 1000).toFixed(1)} s`
}

function levelBadge(level: string): string {
  const map: Record<string, string> = { error: 'badge-red', warning: 'badge-orange', info: 'badge-blue' }
  return map[level] || 'badge-grey'
}

const services = computed(() => {
  if (!props.health) return []
  const s = props.health.services
  return [
    { key: 'postgres', name: 'PostgreSQL',              ...s.postgres },
    { key: 'redis',    name: 'Redis',                   ...s.redis },
    { key: 'minio',    name: 'MinIO',                   ...s.minio },
    { key: 'api',      name: t('admin_system_api'),      ...s.api },
    { key: 'frontend', name: t('admin_system_frontend'), ...s.frontend },
  ]
})
</script>

<template>
  <div v-if="loading" class="admin-loading">{{ t('general_loading') }}</div>

  <div v-else-if="health" class="admin-system">
    <!-- Services grid — 5 cards -->
    <div class="admin-section">
      <h3 class="admin-section-title">{{ t('admin_system_services') }}</h3>
      <div class="admin-service-grid">
        <div v-for="svc in services" :key="svc.key" class="admin-service-card">
          <div class="admin-service-header">
            <span class="admin-service-name">{{ svc.name }}</span>
            <span class="admin-dot" :class="statusDot(svc.status)"></span>
          </div>
          <div class="admin-service-body">
            <span class="admin-service-status" :class="svc.status === 'ok' ? 'text-green' : svc.status === 'error' ? 'text-red' : 'text-muted'">
              {{ statusLabel(svc.status) }}
            </span>
            <span class="admin-service-latency">{{ formatLatency(svc.latency_ms) }}</span>
          </div>
          <div v-if="svc.message && svc.status !== 'ok'" class="admin-service-msg">{{ svc.message }}</div>
        </div>
      </div>
    </div>

    <!-- Alert Engine + Connections row -->
    <div class="admin-engine-row">
      <!-- Alert Engine -->
      <div class="admin-section admin-section-half">
        <h3 class="admin-section-title">{{ t('admin_alert_engine_title') }}</h3>
        <div class="admin-engine-card">
          <div class="admin-engine-info">
            <div class="admin-engine-stat">
              <span class="admin-engine-label">{{ t('admin_col_status') }}</span>
              <span class="badge" :class="health.alert_engine.status === 'running' ? 'badge-green' : health.alert_engine.status === 'error' ? 'badge-red' : 'badge-grey'">
                {{ health.alert_engine.status === 'running' ? t('admin_engine_running') : health.alert_engine.status === 'error' ? t('admin_health_down') : t('admin_engine_waiting') }}
              </span>
            </div>
            <div class="admin-engine-stat">
              <span class="admin-engine-label">{{ t('admin_last_run') }}</span>
              <span class="admin-engine-value">
                {{ health.alert_engine.last_run_at ? new Date(health.alert_engine.last_run_at).toLocaleString() : t('admin_never') }}
              </span>
            </div>
            <div class="admin-engine-stat">
              <span class="admin-engine-label">{{ t('admin_next_run') }}</span>
              <span class="admin-engine-value">
                {{ health.alert_engine.next_run_at ? new Date(health.alert_engine.next_run_at).toLocaleString() : '—' }}
              </span>
            </div>
            <div v-if="health.alert_engine.last_run_error" class="admin-engine-stat">
              <span class="admin-engine-label" style="color: var(--red);">Last error</span>
              <span class="admin-engine-value" style="color: var(--red); font-size: 12px;">{{ health.alert_engine.last_run_error }}</span>
            </div>
          </div>
          <button class="btn btn-orange" :disabled="triggering" @click="emit('triggerAlertEngine')" style="margin-top: 12px; width: 100%;">
            {{ triggering ? '…' : t('admin_run_now') }}
          </button>
        </div>
      </div>

      <!-- Connections + Tokens -->
      <div class="admin-section admin-section-half">
        <h3 class="admin-section-title">{{ t('admin_system_websocket') }}</h3>
        <div class="admin-counters-card">
          <div class="admin-counter-item">
            <span class="admin-counter-value">{{ health.ws_connections }}</span>
            <span class="admin-counter-label">{{ t('admin_ws_connections') }}</span>
          </div>
          <div class="admin-counter-divider"></div>
          <div class="admin-counter-item">
            <span class="admin-counter-value">{{ health.refresh_tokens_count }}</span>
            <span class="admin-counter-label">{{ t('admin_sys_tokens') }}</span>
          </div>
        </div>

        <!-- Sentry status -->
        <h3 class="admin-section-title" style="margin-top: 16px;">{{ t('admin_system_sentry') }}</h3>
        <div class="admin-sentry-status">
          <span class="admin-dot" :class="health.sentry_dsn_configured ? 'admin-dot-green' : 'admin-dot-grey'"></span>
          <span class="admin-sentry-conf">{{ health.sentry_dsn_configured ? t('admin_sys_configured') : t('admin_sys_not_configured') }}</span>
        </div>
      </div>
    </div>

    <!-- Storage Breakdown -->
    <div class="admin-section">
      <h3 class="admin-section-title">{{ t('admin_storage_by_team') }}</h3>
      <div class="table-card">
        <table v-if="storageBreakdown.length > 0">
          <thead>
            <tr>
              <th>{{ t('admin_col_name') }}</th>
              <th>{{ t('admin_system_col_files') }}</th>
              <th>{{ t('admin_col_storage') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="s in storageBreakdown" :key="s.team_id">
              <td class="admin-td-name">{{ s.team_name }}</td>
              <td class="admin-td-num">{{ s.file_count }}</td>
              <td class="admin-td-num">{{ s.gb_used.toFixed(3) }} GB</td>
            </tr>
          </tbody>
        </table>
        <div v-else class="admin-td-muted" style="padding: 20px; text-align: center;">{{ t('admin_no_data') }}</div>
      </div>
    </div>

    <!-- Sentry errors -->
    <div v-if="health.sentry_dsn_configured" class="admin-section">
      <h3 class="admin-section-title">{{ t('admin_sentry_errors_title') }}</h3>
      <div v-if="health.sentry_recent_errors && health.sentry_recent_errors.length > 0" class="admin-sentry-list">
        <div v-for="(err, i) in health.sentry_recent_errors" :key="i" class="admin-sentry-item">
          <span class="badge" :class="levelBadge(err.level)">{{ err.level }}</span>
          <span class="admin-sentry-msg">{{ err.message }}</span>
          <span v-if="err.count" class="admin-sentry-count">×{{ err.count }}</span>
          <span v-if="err.timestamp" class="admin-sentry-time">{{ new Date(err.timestamp).toLocaleString() }}</span>
        </div>
      </div>
      <div v-else class="admin-td-muted" style="padding: 16px 0;">{{ t('admin_system_sentry_none') }}</div>
    </div>
  </div>

  <div v-else class="admin-td-muted" style="padding: 40px; text-align: center;">
    {{ t('admin_error_fetch') }}
  </div>
</template>

<style scoped>
.admin-system { display: flex; flex-direction: column; gap: 24px; }
.admin-section { display: flex; flex-direction: column; gap: 12px; }
.admin-section-title { font-size: 15px; font-weight: 700; color: #fff; }
.admin-service-grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; }
@media (max-width: 1100px) { .admin-service-grid { grid-template-columns: repeat(3, 1fr); } }
@media (max-width: 700px)  { .admin-service-grid { grid-template-columns: 1fr 1fr; } }

.admin-service-card {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 12px; padding: 14px; display: flex; flex-direction: column; gap: 8px;
}
.admin-service-header { display: flex; align-items: center; justify-content: space-between; }
.admin-service-name { font-weight: 600; color: var(--text); font-size: 13px; }
.admin-service-body { display: flex; align-items: center; gap: 10px; font-size: 13px; }
.admin-service-status { font-weight: 600; }
.text-green { color: #34d399; }
.text-red   { color: #f87171; }
.text-muted { color: var(--muted); }
.admin-service-latency { color: var(--muted); font-size: 12px; }
.admin-service-msg { font-size: 12px; color: var(--orange); word-break: break-word; }

.admin-dot {
  width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0;
}
.admin-dot-green { background: #34d399; box-shadow: 0 0 6px #34d399; }
.admin-dot-orange { background: var(--orange); box-shadow: 0 0 6px var(--orange); }
.admin-dot-red { background: #f87171; box-shadow: 0 0 6px #f87171; }
.admin-dot-grey { background: var(--muted); }

.admin-engine-row { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }
@media (max-width: 768px) { .admin-engine-row { grid-template-columns: 1fr; } }
.admin-section-half { min-width: 0; }

.admin-engine-card {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 12px; padding: 16px;
}
.admin-engine-info { display: flex; flex-direction: column; gap: 10px; }
.admin-engine-stat { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.admin-engine-label { font-size: 13px; color: var(--muted); flex-shrink: 0; }
.admin-engine-value { font-size: 13px; color: var(--text); text-align: right; }

.admin-counters-card {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 12px; padding: 16px;
  display: flex; align-items: center; gap: 0;
}
.admin-counter-item { flex: 1; text-align: center; padding: 8px; }
.admin-counter-value { font-size: 32px; font-weight: 800; color: var(--orange); display: block; }
.admin-counter-label { font-size: 12px; color: var(--muted); margin-top: 4px; display: block; }
.admin-counter-divider { width: 1px; height: 50px; background: var(--border); }

.admin-sentry-status { display: flex; align-items: center; gap: 8px; padding: 10px 0; }
.admin-sentry-conf { font-size: 13px; color: var(--text2); }

.btn-orange {
  background: var(--orange); color: #000; border: none;
  padding: 8px 16px; border-radius: 8px; font-weight: 700; cursor: pointer; font-size: 13px;
}
.btn-orange:hover { opacity: 0.85; }
.btn-orange:disabled { opacity: 0.5; cursor: not-allowed; }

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
.admin-sentry-count { color: #f87171; font-weight: 600; }
.admin-sentry-time { color: var(--muted); font-size: 12px; white-space: nowrap; }
.admin-loading { text-align: center; padding: 40px; color: var(--muted); }
</style>
