<!--
  ─────────────────────────────────────────────────────────────────────────────
  NotaBene — AdminAuditLog.vue
  Audit log table: timestamp, admin, action (translated), target, expandable
  detail, IP address
  ─────────────────────────────────────────────────────────────────────────────
-->
<script setup lang="ts">
import type { AuditLogEntry } from '~/types'

defineProps<{
  entries: AuditLogEntry[]
  loading: boolean
  total: number
}>()

const expandedId = ref<string | null>(null)

function toggleExpand(id: string) {
  expandedId.value = expandedId.value === id ? null : id
}

// Translate action keys to human-readable french strings
function translateAction(action: string): string {
  const translations: Record<string, string> = {
    'user.ban': 'Compte suspendu',
    'user.unban': 'Compte réactivé',
    'user.delete': 'Utilisateur supprimé',
    'user.admin_promote': 'Promu administrateur',
    'user.admin_demote': 'Rétrogradé admin',
    'user.impersonate': 'Impersonation',
    'user.force_logout': 'Déconnexion forcée',
    'user.email_change': 'Email modifié',
    'team.suspend': 'Équipe suspendue',
    'team.reactivate': 'Équipe réactivée',
    'team.delete': 'Équipe supprimée',
    'team.plan_change': 'Plan modifié',
    'team.code_regenerate': 'Code régénéré',
    'team.add_user': 'Membre ajouté',
    'team.remove_user': 'Membre retiré',
    'announcement.create': 'Annonce créée',
    'announcement.update': 'Annonce modifiée',
    'announcement.delete': 'Annonce supprimée',
    'system.alert_engine_trigger': 'Moteur alertes déclenché',
    'system.config_change': 'Configuration modifiée',
    'admin.login': 'Connexion admin',
  }
  return translations[action] || action
}

function formatTimestamp(iso: string): string {
  const d = new Date(iso)
  return d.toLocaleDateString() + ' ' + d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
}
</script>

<template>
  <div class="table-card">
    <div class="table-top">
      <h3>Journal d'audit</h3>
      <span class="table-count">{{ total }} entrées</span>
    </div>

    <div v-if="loading" class="admin-loading">Chargement…</div>

    <table v-else-if="entries.length > 0">
      <thead>
        <tr>
          <th>Horodatage</th>
          <th>Admin</th>
          <th>Action</th>
          <th>Cible</th>
          <th>Détail</th>
          <th>IP</th>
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
              <span v-else-if="expandedId !== e.id" class="admin-td-muted admin-expand-hint">Cliquer pour voir…</span>
              <span v-else class="admin-td-muted">{{ e.detail }}</span>
            </div>
          </td>
          <td class="admin-td-muted admin-td-ip">{{ e.ip_address || '—' }}</td>
        </tr>
      </tbody>
    </table>

    <div v-else class="empty">
      <h3>Aucune entrée</h3>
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
