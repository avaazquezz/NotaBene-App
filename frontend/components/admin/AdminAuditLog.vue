<!--
  ─────────────────────────────────────────────────────────────────────────────
  NotaBene — AdminAuditLog.vue
  Audit log table: timestamp, admin, action (translated), target, expandable
  detail, IP address
  ─────────────────────────────────────────────────────────────────────────────
-->
<script setup lang="ts">
import type { AuditLogEntry } from '~/types'
const { t } = useI18n()

defineProps<{
  entries: AuditLogEntry[]
  loading: boolean
  total: number
}>()

const expandedId = ref<string | null>(null)

function toggleExpand(id: string) {
  expandedId.value = expandedId.value === id ? null : id
}

function translateAction(action: string): string {
  const keyMap: Record<string, string> = {
    'user.ban': 'audit_user_ban',
    'user.unban': 'audit_user_unban',
    'user.delete': 'audit_user_delete',
    'user.admin_promote': 'audit_user_promote',
    'user.admin_demote': 'audit_user_demote',
    'user.impersonate': 'audit_user_impersonate',
    'user.force_logout': 'audit_user_force_logout',
    'user.email_change': 'audit_user_email_change',
    'team.suspend': 'audit_team_suspend',
    'team.reactivate': 'audit_team_reactivate',
    'team.delete': 'audit_team_delete',
    'team.plan_change': 'audit_team_plan_change',
    'team.code_regenerate': 'audit_team_code_regenerate',
    'team.add_user': 'audit_team_add_user',
    'team.remove_user': 'audit_team_remove_user',
    'announcement.create': 'audit_announcement_create',
    'announcement.update': 'audit_announcement_update',
    'announcement.delete': 'audit_announcement_delete',
    'system.alert_engine_trigger': 'audit_system_alert_engine',
    'system.config_change': 'audit_system_config_change',
    'admin.login': 'audit_admin_login',
  }
  const key = keyMap[action]
  return key ? t(key) : action
}

function formatTimestamp(iso: string): string {
  const d = new Date(iso)
  return d.toLocaleDateString() + ' ' + d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
}
</script>

<template>
  <div class="table-card">
    <div class="table-top">
      <h3>{{ t('admin_audit_log') }}</h3>
      <span class="table-count">{{ t('admin_entries_count', { n: total }) }}</span>
    </div>

    <div v-if="loading" class="admin-loading">{{ t('general_loading') }}</div>

    <table v-else-if="entries.length > 0">
      <thead>
        <tr>
          <th>{{ t('admin_col_timestamp') }}</th>
          <th>Admin</th>
          <th>{{ t('admin_col_action') }}</th>
          <th>{{ t('admin_col_target') }}</th>
          <th>{{ t('admin_col_detail') }}</th>
          <th>{{ t('admin_col_ip') }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="e in entries" :key="e.id">
          <td class="admin-td-muted">{{ formatTimestamp(e.timestamp) }}</td>
          <td>
            <span class="admin-audit-admin">{{ e.admin_name }}</span>
          </td>
          <td>
            <span class="badge" :class="e.action.includes('delete') || e.action.includes('ban') ? 'badge-red' : 'badge-blue'">
              {{ translateAction(e.action) }}
            </span>
          </td>
          <td class="admin-td-muted">{{ e.target_type }}</td>
          <td>
            <div class="admin-audit-detail" @click="e.detail ? toggleExpand(e.id) : undefined" :class="{ expandable: !!e.detail }">
              <span v-if="!e.detail" class="admin-td-muted">—</span>
              <span v-else-if="expandedId !== e.id" class="admin-td-muted admin-expand-hint">{{ t('admin_click_expand') }}</span>
              <span v-else class="admin-td-muted">{{ e.detail }}</span>
            </div>
          </td>
          <td class="admin-td-muted admin-td-ip">{{ e.ip_address || '—' }}</td>
        </tr>
      </tbody>
    </table>

    <div v-else class="empty">
      <h3>{{ t('admin_no_entries') }}</h3>
    </div>
  </div>
</template>

<style scoped>
.admin-td-muted { color: var(--muted); font-size: 13px; }
.admin-td-ip { font-family: monospace; font-size: 12px; }
.admin-audit-admin { font-weight: 600; color: var(--text); }
.admin-audit-detail { cursor: default; }
.admin-audit-detail.expandable { cursor: pointer; }
.admin-audit-detail.expandable:hover .admin-expand-hint { color: var(--orange); }
.admin-expand-hint { color: var(--muted); font-style: italic; }
.admin-loading { text-align: center; padding: 40px; color: var(--muted); }
.table-count { font-size: 12px; color: var(--muted); margin-left: auto; }
</style>
