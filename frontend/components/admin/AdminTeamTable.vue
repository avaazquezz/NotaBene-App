<!--
  ─────────────────────────────────────────────────────────────────────────────
  NotaBene — AdminTeamTable.vue
  Teams table: name, invite code (masked), plan badge, members, experiments,
  storage, last activity, status, actions
  ─────────────────────────────────────────────────────────────────────────────
-->
<script setup lang="ts">
import type { AdminTeam } from '~/types'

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
  if (!iso) return 'Jamais'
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
      <h3>Équipes</h3>
      <span class="table-count">{{ total }} au total</span>
    </div>

    <div v-if="loading" class="admin-loading">Chargement…</div>

    <table v-else-if="teams.length > 0">
      <thead>
        <tr>
          <th>Nom</th>
          <th>Code invitation</th>
          <th>Plan</th>
          <th>Membres</th>
          <th>Expériences</th>
          <th>Stockage</th>
          <th>Dernière activité</th>
          <th>Statut</th>
          <th>Actions</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="t in teams" :key="t.id">
          <td>
            <span class="admin-team-name">{{ t.name }}</span>
            <div class="admin-td-sub">{{ t.created_by_name || '—' }}</div>
          </td>
          <td class="admin-td-code">{{ maskCode(t.invite_code) }}</td>
          <td>
            <span class="badge" :class="planBadge(t.plan)">{{ t.plan || 'Free' }}</span>
          </td>
          <td class="admin-td-num">{{ t.members_count }}</td>
          <td class="admin-td-num">{{ t.experiments_count }}</td>
          <td class="admin-td-muted">{{ t.storage_used }} {{ t.storage_unit }}</td>
          <td class="admin-td-muted">{{ formatDate(t.last_activity_at) }}</td>
          <td>
            <span class="badge" :class="t.is_active ? 'badge-green' : 'badge-red'">
              {{ t.is_active ? 'Actif' : 'Suspendu' }}
            </span>
          </td>
          <td>
            <div class="admin-actions">
              <button class="icon-btn" title="Voir détails" @click="emit('view', t)">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
                  <circle cx="12" cy="12" r="3" />
                </svg>
              </button>
              <button class="icon-btn admin-icon-blue" title="Changer plan" @click="emit('changePlan', t)">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <polyline points="16 3 21 3 21 8" /><line x1="4" y1="20" x2="21" y2="3" />
                  <polyline points="21 16 21 21 16 21" /><line x1="15" y1="15" x2="21" y2="21" />
                  <line x1="4" y1="4" x2="9" y2="9" />
                </svg>
              </button>
              <button class="icon-btn admin-icon-purple" title="Régénérer code" @click="emit('regenerateCode', t)">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <polyline points="23 4 23 10 17 10" /><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10" />
                </svg>
              </button>
              <button v-if="t.is_active" class="icon-btn admin-icon-orange" title="Suspendre" @click="emit('suspend', t)">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <circle cx="12" cy="12" r="10" /><line x1="4.93" y1="4.93" x2="19.07" y2="19.07" />
                </svg>
              </button>
              <button v-else class="icon-btn admin-icon-green" title="Réactiver" @click="emit('reactivate', t)">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <polyline points="1 4 1 10 7 10" /><path d="M3.51 15a9 9 0 1 0 2.13-9.36L1 10" />
                </svg>
              </button>
              <button class="icon-btn admin-icon-red" title="Supprimer" @click="emit('delete', t)">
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
      <h3>Aucune équipe</h3>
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
</style>
