<!--
  ─────────────────────────────────────────────────────────────────────────────
  NotaBene — AdminUserTable.vue
  Users table for admin: avatar initials, name, email, role badge, team, plan,
  joined, last seen, status chip, actions (suspend/reactivate, impersonate, delete)
  ─────────────────────────────────────────────────────────────────────────────
-->
<script setup lang="ts">
import type { AdminUser } from '~/types'
const { t } = useI18n()

const props = defineProps<{
  users: AdminUser[]
  loading: boolean
  total: number
}>()

const emit = defineEmits<{
  suspend: [user: AdminUser]
  reactivate: [user: AdminUser]
  impersonate: [user: AdminUser]
  delete: [user: AdminUser]
  view: [user: AdminUser]
}>()

function initials(name: string): string {
  return name.split(' ').map((n) => n[0]).join('').substring(0, 2).toUpperCase()
}

function roleLabel(role: string): string {
  const map: Record<string, string> = {
    chercheur: t('role_chercheur'), technicien: t('role_technicien'), phd: t('role_phd'),
    postdoc: t('role_postdoc'), pi: t('role_pi'), etudiant: t('role_etudiant'),
  }
  return map[role] || role
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString()
}
</script>

<template>
  <div class="table-card">
    <div class="table-top">
      <h3>{{ t('admin_users') }}</h3>
      <span class="table-count">{{ t('admin_total_count', { n: total }) }}</span>
    </div>

    <div v-if="loading" class="admin-loading">{{ t('general_loading') }}</div>

    <table v-else-if="users.length > 0">
      <thead>
        <tr>
          <th>{{ t('admin_col_name') }}</th>
          <th>{{ t('admin_col_email') }}</th>
          <th>{{ t('admin_col_role') }}</th>
          <th>{{ t('admin_col_team') }}</th>
          <th>{{ t('admin_col_plan') }}</th>
          <th>{{ t('admin_col_joined') }}</th>
          <th>{{ t('admin_col_last_seen') }}</th>
          <th>{{ t('admin_col_status') }}</th>
          <th>{{ t('admin_col_actions') }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="u in users" :key="u.id">
          <td :data-label="t('admin_col_name')">
            <div class="admin-user-cell">
              <div class="admin-user-avatar" :class="{ 'admin-user-admin': u.is_admin }">
                {{ initials(u.name) }}
              </div>
              <div>
                <div class="admin-user-name">{{ u.name }}</div>
                <div v-if="u.is_admin" class="admin-user-badge-admin">Admin</div>
              </div>
            </div>
          </td>
          <td :data-label="t('admin_col_email')" class="admin-td-muted">{{ u.email }}</td>
          <td :data-label="t('admin_col_role')">
            <span class="badge badge-purple">{{ roleLabel(u.role) }}</span>
          </td>
          <td :data-label="t('admin_col_team')" class="admin-td-muted">{{ u.team_name || '—' }}</td>
          <td :data-label="t('admin_col_plan')">
            <span class="badge" :class="u.plan === 'pro' || u.plan === 'enterprise' ? 'badge-blue' : 'badge-grey'">
              {{ u.plan || 'Free' }}
            </span>
          </td>
          <td :data-label="t('admin_col_joined')" class="admin-td-muted">{{ formatDate(u.created_at) }}</td>
          <td :data-label="t('admin_col_last_seen')" class="admin-td-muted">{{ u.last_seen_at ? formatDate(u.last_seen_at) : t('admin_never') }}</td>
          <td :data-label="t('admin_col_status')">
            <span class="badge" :class="u.is_active ? 'badge-green' : 'badge-red'">
              {{ u.is_active ? t('admin_status_active') : t('admin_status_suspended') }}
            </span>
          </td>
          <td :data-label="t('admin_col_actions')">
            <div class="admin-actions">
              <button class="icon-btn" :title="t('admin_action_view')" @click="emit('view', u)">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
                  <circle cx="12" cy="12" r="3" />
                </svg>
              </button>
              <button v-if="u.is_active" class="icon-btn" :title="t('admin_action_suspend')" @click="emit('suspend', u)">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <circle cx="12" cy="12" r="10" /><line x1="4.93" y1="4.93" x2="19.07" y2="19.07" />
                </svg>
              </button>
              <button v-else class="icon-btn admin-icon-green" :title="t('admin_action_reactivate')" @click="emit('reactivate', u)">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <polyline points="1 4 1 10 7 10" /><path d="M3.51 15a9 9 0 1 0 2.13-9.36L1 10" />
                </svg>
              </button>
              <button class="icon-btn admin-icon-orange" :title="t('admin_action_impersonate')" @click="emit('impersonate', u)">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4" />
                  <polyline points="10 17 15 12 10 7" /><line x1="15" y1="12" x2="3" y2="12" />
                </svg>
              </button>
              <button class="icon-btn admin-icon-red" :title="t('admin_action_delete')" @click="emit('delete', u)">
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
      <h3>{{ t('admin_no_users') }}</h3>
    </div>
  </div>
</template>

<style scoped>
.admin-user-cell { display: flex; align-items: center; gap: 10px; }
.admin-user-avatar {
  width: 32px; height: 32px; border-radius: 50%;
  background: linear-gradient(135deg, #555, #777);
  color: #fff; display: flex; align-items: center; justify-content: center;
  font-size: 11px; font-weight: 700; flex-shrink: 0;
}
.admin-user-admin {
  background: linear-gradient(135deg, #e65100, #ffab40);
  color: #000;
}
.admin-user-name { font-weight: 600; color: var(--text); }
.admin-user-badge-admin { font-size: 10px; color: var(--orange); font-weight: 600; margin-top: 1px; }
.admin-td-muted { color: var(--muted); font-size: 13px; }
.admin-actions { display: flex; gap: 4px; }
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
