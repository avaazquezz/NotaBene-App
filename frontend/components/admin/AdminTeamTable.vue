<!--
  ─────────────────────────────────────────────────────────────────────────────
  NotaBene — AdminTeamTable.vue
  Teams table: name, invite code (masked), plan badge, members, experiments,
  storage, last activity, status, actions
  ─────────────────────────────────────────────────────────────────────────────
-->
<script setup lang="ts">
import type { AdminTeam } from '~/types'
const { t } = useI18n()

defineProps<{
  teams: AdminTeam[]
  loading: boolean
  total: number
}>()

const emit = defineEmits<{
  changePlan: [team: AdminTeam]
  regenerateCode: [team: AdminTeam]
  suspend: [team: AdminTeam]
  reactivate: [team: AdminTeam]
  delete: [team: AdminTeam]
  view: [team: AdminTeam]
}>()

function planBadge(p: string): string {
  const map: Record<string, string> = { free: 'badge-grey', pro: 'badge-blue', enterprise: 'badge-purple' }
  return map[p] || 'badge-grey'
}

function formatDate(iso: string | null): string {
  if (!iso) return t('admin_never')
  return new Date(iso).toLocaleDateString()
}

function maskCode(code: string): string {
  if (!code) return '—'
  return code.substring(0, 3) + '•••'
}
</script>

<template>
  <div class="table-card">
    <div class="table-top">
      <h3>{{ t('admin_teams') }}</h3>
      <span class="table-count">{{ t('admin_total_count', { n: total }) }}</span>
    </div>

    <div v-if="loading" class="admin-loading">{{ t('general_loading') }}</div>

    <table v-else-if="teams.length > 0">
      <thead>
        <tr>
          <th>{{ t('admin_col_name') }}</th>
          <th>{{ t('admin_col_code') }}</th>
          <th>{{ t('admin_col_plan') }}</th>
          <th>{{ t('admin_col_members') }}</th>
          <th>{{ t('admin_col_experiments') }}</th>
          <th>{{ t('admin_col_storage') }}</th>
          <th>{{ t('admin_col_last_activity') }}</th>
          <th>{{ t('admin_col_status') }}</th>
          <th>{{ t('admin_col_actions') }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="team in teams" :key="team.id">
          <td :data-label="t('admin_col_name')">
            <span class="admin-team-name">{{ team.name }}</span>
            <div class="admin-td-sub">{{ team.created_by_name || '—' }}</div>
          </td>
          <td :data-label="t('admin_col_code')" class="admin-td-code">{{ maskCode(team.invite_code) }}</td>
          <td :data-label="t('admin_col_plan')">
            <span class="badge" :class="planBadge(team.plan)">{{ team.plan || 'Free' }}</span>
          </td>
          <td :data-label="t('admin_col_members')" class="admin-td-num">{{ team.members_count }}</td>
          <td :data-label="t('admin_col_experiments')" class="admin-td-num">{{ team.experiments_count }}</td>
          <td :data-label="t('admin_col_storage')" class="admin-td-muted">{{ team.storage_used }} {{ team.storage_unit }}</td>
          <td :data-label="t('admin_col_last_activity')" class="admin-td-muted">{{ formatDate(team.last_activity_at) }}</td>
          <td :data-label="t('admin_col_status')">
            <span class="badge" :class="team.is_active ? 'badge-green' : 'badge-red'">
              {{ team.is_active ? t('admin_status_active') : t('admin_status_suspended') }}
            </span>
          </td>
          <td :data-label="t('admin_col_actions')">
            <div class="admin-actions">
              <button class="icon-btn" :title="t('admin_action_view')" @click="emit('view', team)">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
                  <circle cx="12" cy="12" r="3" />
                </svg>
              </button>
              <button class="icon-btn admin-icon-blue" :title="t('admin_action_change_plan')" @click="emit('changePlan', team)">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <polyline points="16 3 21 3 21 8" /><line x1="4" y1="20" x2="21" y2="3" />
                  <polyline points="21 16 21 21 16 21" /><line x1="15" y1="15" x2="21" y2="21" />
                  <line x1="4" y1="4" x2="9" y2="9" />
                </svg>
              </button>
              <button class="icon-btn admin-icon-purple" :title="t('admin_action_regenerate_code')" @click="emit('regenerateCode', team)">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <polyline points="23 4 23 10 17 10" /><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10" />
                </svg>
              </button>
              <button v-if="team.is_active" class="icon-btn admin-icon-orange" :title="t('admin_action_suspend')" @click="emit('suspend', team)">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <circle cx="12" cy="12" r="10" /><line x1="4.93" y1="4.93" x2="19.07" y2="19.07" />
                </svg>
              </button>
              <button v-else class="icon-btn admin-icon-green" :title="t('admin_action_reactivate')" @click="emit('reactivate', team)">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <polyline points="1 4 1 10 7 10" /><path d="M3.51 15a9 9 0 1 0 2.13-9.36L1 10" />
                </svg>
              </button>
              <button class="icon-btn admin-icon-red" :title="t('admin_action_delete')" @click="emit('delete', team)">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <polyline points="3 6 5 6 21 6" /><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
                </svg>
              </button>
            </div>
          </td>
        </tr>
      </tbody>
    </table>

    <div v-else class="empty">
      <h3>{{ t('admin_no_teams') }}</h3>
    </div>
  </div>
</template>

<style scoped>
.admin-team-name { font-weight: 600; color: var(--text); }
.admin-td-sub { font-size: 11px; color: var(--muted); margin-top: 2px; }
.admin-td-code { font-family: monospace; color: var(--orange); font-size: 13px; }
.admin-td-num { font-weight: 600; color: var(--text); }
.admin-td-muted { color: var(--muted); font-size: 13px; }
.admin-actions { display: flex; gap: 4px; }
.admin-icon-blue:hover { color: var(--cyan); background: var(--blue-l); }
.admin-icon-purple:hover { color: var(--purple); background: var(--purple-l); }
.admin-icon-green:hover { color: var(--green); background: var(--green-l); }
.admin-icon-orange:hover { color: var(--orange); background: var(--orange-l); }
.admin-icon-red:hover { color: var(--red); background: var(--red-l); }
.admin-loading { text-align: center; padding: 40px; color: var(--muted); }
.table-count { font-size: 12px; color: var(--muted); margin-left: auto; }

@media (max-width: 768px) {
  table { display: block; }
  thead { display: none; }
  tbody tr {
    display: block;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 12px 16px;
    margin-bottom: 10px;
  }
  tbody td {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 5px 0;
    border: none !important;
    gap: 8px;
    font-size: 13px;
  }
  tbody td:not(:last-child) {
    border-bottom: 1px solid rgba(0,212,255,0.06) !important;
    padding-bottom: 8px;
    margin-bottom: 2px;
  }
  tbody td::before {
    content: attr(data-label);
    font-size: 10px;
    color: var(--muted);
    text-transform: uppercase;
    font-weight: 700;
    letter-spacing: 0.05em;
    flex-shrink: 0;
    min-width: 90px;
  }
  .admin-actions { justify-content: flex-end; flex-wrap: wrap; }
}
</style>
