<!--
  ─────────────────────────────────────────────────────────────────────────────
  NotaBene — Admin Audit Log
  Filters (admin, action, type, date from/to), translated audit log table
  ─────────────────────────────────────────────────────────────────────────────
-->
<script setup lang="ts">
import { useAdminStore } from '~/stores/admin'

definePageMeta({ middleware: ['admin'], layout: 'admin' })
const { t } = useI18n()

const store = useAdminStore()

const adminFilter = ref('')
const actionFilter = ref('')
const typeFilter = ref('')
const dateFrom = ref('')
const dateTo = ref('')

function buildFilters(): Record<string, string> {
  const p: Record<string, string> = {}
  if (adminFilter.value) p.admin = adminFilter.value
  if (actionFilter.value) p.action = actionFilter.value
  if (typeFilter.value) p.type = typeFilter.value
  if (dateFrom.value) p.from = dateFrom.value
  if (dateTo.value) p.to = dateTo.value
  return p
}

async function load() {
  await store.fetchAuditLog(buildFilters())
}

watch([adminFilter, actionFilter, typeFilter, dateFrom, dateTo], load)

onMounted(load)
</script>

<template>
  <div class="admin-page">
    <div class="page-header">
      <div>
        <h1 class="page-title">{{ t('admin_audit_log') }}</h1>
        <p class="page-subtitle">{{ t('admin_audit_log_subtitle') }}</p>
      </div>
    </div>

    <!-- Filters -->
    <div class="admin-filters">
      <select v-model="adminFilter" class="admin-filter-select">
        <option value="">{{ t('admin_all') }}</option>
      </select>
      <select v-model="actionFilter" class="admin-filter-select">
        <option value="">{{ t('admin_all') }}</option>
        <option value="user.ban">{{ t('audit_user_ban') }}</option>
        <option value="user.unban">{{ t('audit_user_unban') }}</option>
        <option value="user.delete">{{ t('audit_user_delete') }}</option>
        <option value="user.admin_promote">{{ t('audit_user_promote') }}</option>
        <option value="user.admin_demote">{{ t('audit_user_demote') }}</option>
        <option value="user.impersonate">{{ t('audit_user_impersonate') }}</option>
        <option value="user.force_logout">{{ t('audit_user_force_logout') }}</option>
        <option value="team.suspend">{{ t('audit_team_suspend') }}</option>
        <option value="team.reactivate">{{ t('audit_team_reactivate') }}</option>
        <option value="team.delete">{{ t('audit_team_delete') }}</option>
        <option value="team.plan_change">{{ t('audit_team_plan_change') }}</option>
        <option value="team.code_regenerate">{{ t('audit_team_code_regenerate') }}</option>
        <option value="team.add_user">{{ t('audit_team_add_user') }}</option>
        <option value="team.remove_user">{{ t('audit_team_remove_user') }}</option>
        <option value="announcement.create">{{ t('audit_announcement_create') }}</option>
        <option value="announcement.update">{{ t('audit_announcement_update') }}</option>
        <option value="announcement.delete">{{ t('audit_announcement_delete') }}</option>
        <option value="system.alert_engine_trigger">{{ t('audit_system_alert_engine') }}</option>
        <option value="admin.login">{{ t('audit_admin_login') }}</option>
      </select>
      <select v-model="typeFilter" class="admin-filter-select">
        <option value="">{{ t('admin_all') }}</option>
        <option value="user">{{ t('admin_col_name') }}</option>
        <option value="team">{{ t('admin_stat_teams') }}</option>
        <option value="announcement">{{ t('admin_announcements') }}</option>
        <option value="system">{{ t('admin_system') }}</option>
        <option value="admin">Admin</option>
      </select>
      <input type="date" v-model="dateFrom" class="admin-filter-date" :placeholder="t('admin_filter_from')" />
      <input type="date" v-model="dateTo" class="admin-filter-date" :placeholder="t('admin_filter_to')" />
    </div>

    <AdminAuditLog
      :entries="store.auditLog"
      :loading="store.loading"
      :total="store.auditLogTotal"
    />
  </div>
</template>

<style scoped>
.admin-page { display: flex; flex-direction: column; gap: 24px; }
.admin-filters { display: flex; gap: 12px; flex-wrap: wrap; align-items: center; }
.admin-filter-select {
  background: rgba(0,0,0,0.3); border: 1.5px solid var(--border);
  border-radius: 8px; padding: 7px 12px; font-size: 13px;
  color: var(--text); outline: none;
}
.admin-filter-select:focus { border-color: var(--orange); }
.admin-filter-select option { background: var(--surface); color: var(--text); }
.admin-filter-date {
  background: rgba(0,0,0,0.3); border: 1.5px solid var(--border);
  border-radius: 8px; padding: 7px 12px; font-size: 13px;
  color: var(--text); outline: none;
}
.admin-filter-date:focus { border-color: var(--orange); }
</style>
