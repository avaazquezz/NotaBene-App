<!--
  ─────────────────────────────────────────────────────────────────────────────
  NotaBene — Admin Audit Log
  Filters (admin, action, type, date from/to), translated audit log table
  ─────────────────────────────────────────────────────────────────────────────
-->
<script setup lang="ts">
import { useAdminStore } from '~/stores/admin'

definePageMeta({ middleware: ['auth', 'admin'], layout: 'admin' })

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
        <h1 class="page-title">Journal d'audit</h1>
        <p class="page-subtitle">Traçabilité des actions d'administration</p>
      </div>
    </div>

    <!-- Filters -->
    <div class="admin-filters">
      <select v-model="adminFilter" class="admin-filter-select">
        <option value="">Tous les admins</option>
        <option value="all">—</option>
      </select>
      <select v-model="actionFilter" class="admin-filter-select">
        <option value="">Toutes les actions</option>
        <option value="user.ban">Compte suspendu</option>
        <option value="user.unban">Compte réactivé</option>
        <option value="user.delete">Utilisateur supprimé</option>
        <option value="user.admin_promote">Promu admin</option>
        <option value="user.admin_demote">Rétrogradé admin</option>
        <option value="user.impersonate">Impersonation</option>
        <option value="user.force_logout">Déconnexion forcée</option>
        <option value="team.suspend">Équipe suspendue</option>
        <option value="team.reactivate">Équipe réactivée</option>
        <option value="team.delete">Équipe supprimée</option>
        <option value="team.plan_change">Plan modifié</option>
        <option value="team.code_regenerate">Code régénéré</option>
        <option value="team.add_user">Membre ajouté</option>
        <option value="team.remove_user">Membre retiré</option>
        <option value="announcement.create">Annonce créée</option>
        <option value="announcement.update">Annonce modifiée</option>
        <option value="announcement.delete">Annonce supprimée</option>
        <option value="system.alert_engine_trigger">Moteur alertes</option>
        <option value="admin.login">Connexion admin</option>
      </select>
      <select v-model="typeFilter" class="admin-filter-select">
        <option value="">Tous les types</option>
        <option value="user">Utilisateur</option>
        <option value="team">Équipe</option>
        <option value="announcement">Annonce</option>
        <option value="system">Système</option>
        <option value="admin">Admin</option>
      </select>
      <input type="date" v-model="dateFrom" class="admin-filter-date" placeholder="Du" />
      <input type="date" v-model="dateTo" class="admin-filter-date" placeholder="Au" />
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
