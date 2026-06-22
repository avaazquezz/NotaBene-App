<!--
  ─────────────────────────────────────────────────────────────────────────────
  NotaBene — Admin Teams Management
  Filters, team table, side panel for team detail with suspend/reactivate
  ─────────────────────────────────────────────────────────────────────────────
-->
<script setup lang="ts">
import { useAdminStore } from '~/stores/admin'
import type { AdminTeam } from '~/types'

definePageMeta({ middleware: ['admin'], layout: 'admin' })

const store = useAdminStore()
const { t } = useI18n()

const search = ref('')
const planFilter = ref('')
const statusFilter = ref('')

const selectedTeam = ref<AdminTeam | null>(null)
const drawerOpen = ref(false)
const forceAddEmail = ref('')

const confirmOpen = ref(false)
const confirmAction = ref('')
const confirmTarget = ref<AdminTeam | null>(null)
const confirmMessage = ref('')
const confirmLoading = ref(false)

function openDrawer(team: AdminTeam) {
  selectedTeam.value = team
  forceAddEmail.value = ''
  drawerOpen.value = true
}

function closeDrawer() {
  drawerOpen.value = false
  selectedTeam.value = null
}

function buildFilters(): Record<string, string> {
  const p: Record<string, string> = {}
  if (search.value) p.search = search.value
  if (planFilter.value) p.plan = planFilter.value
  if (statusFilter.value) p.is_active = statusFilter.value
  return p
}

async function loadTeams() {
  await store.fetchTeams(buildFilters())
}

// Confirm actions
function confirmChangePlan(team: AdminTeam) {
  confirmTarget.value = team
  confirmAction.value = 'changePlan'
  const plans = ['free', 'pro', 'enterprise']
  const current = plans.indexOf(team.plan?.toLowerCase() || 'free')
  const next = plans[(current + 1) % 3]
  confirmMessage.value = `Change plan for "${team.name}" from "${team.plan || 'free'}" to "${next}"?`
  confirmOpen.value = true
}

function confirmRegenerateCode(team: AdminTeam) {
  confirmTarget.value = team
  confirmAction.value = 'regenerateCode'
  confirmMessage.value = t('admin_regenerate_code_confirm')
  confirmOpen.value = true
}

function confirmSuspendTeam(team: AdminTeam) {
  confirmTarget.value = team
  confirmAction.value = team.is_active ? 'suspend' : 'reactivate'
  confirmMessage.value = team.is_active
    ? t('admin_suspend_confirm', { name: team.name })
    : t('admin_reactivate_confirm', { name: team.name })
  confirmOpen.value = true
}

function confirmDeleteTeam(team: AdminTeam) {
  confirmTarget.value = team
  confirmAction.value = 'delete'
  confirmMessage.value = t('admin_delete_team_confirm', { name: team.name })
  confirmOpen.value = true
}

async function executeConfirm() {
  if (!confirmTarget.value) return
  confirmLoading.value = true
  try {
    const teamId = confirmTarget.value.id
    if (confirmAction.value === 'changePlan') {
      const plans = ['free', 'pro', 'enterprise']
      const current = plans.indexOf(confirmTarget.value.plan?.toLowerCase() || 'free')
      const next = plans[(current + 1) % 3]
      await store.updateTeam(teamId, { plan: next } as any)
      if (selectedTeam.value?.id === teamId) selectedTeam.value = { ...selectedTeam.value, plan: next }
    } else if (confirmAction.value === 'regenerateCode') {
      const { invite_code } = await store.regenerateTeamCode(teamId)
      if (selectedTeam.value?.id === teamId) selectedTeam.value.invite_code = invite_code
      confirmTarget.value.invite_code = invite_code
    } else if (confirmAction.value === 'suspend') {
      await store.updateTeam(teamId, { is_active: false } as any)
      if (selectedTeam.value?.id === teamId) selectedTeam.value.is_active = false
    } else if (confirmAction.value === 'reactivate') {
      await store.updateTeam(teamId, { is_active: true } as any)
      if (selectedTeam.value?.id === teamId) selectedTeam.value.is_active = true
    } else if (confirmAction.value === 'delete') {
      await store.deleteTeam(teamId)
      if (selectedTeam.value?.id === teamId) closeDrawer()
    }
  } catch { /* handled */ } finally {
    confirmLoading.value = false
    confirmOpen.value = false
    confirmTarget.value = null
  }
}

async function forceAddUser() {
  if (!selectedTeam.value || !forceAddEmail.value.trim()) return
  await store.addUserToTeam(selectedTeam.value.id, forceAddEmail.value.trim())
  forceAddEmail.value = ''
  await loadTeams()
}

let searchTimer: ReturnType<typeof setTimeout> | null = null
watch(search, () => {
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => loadTeams(), 300)
})
watch([planFilter, statusFilter], loadTeams)

onMounted(loadTeams)
</script>

<template>
  <div class="admin-page">
    <div class="page-header">
      <div>
        <h1 class="page-title">{{ t('admin_teams_title') }}</h1>
        <p class="page-subtitle">{{ t('admin_teams_subtitle') }}</p>
      </div>
    </div>

    <div class="admin-filters">
      <div class="search-box">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <circle cx="11" cy="11" r="8" /><line x1="21" y1="21" x2="16.65" y2="16.65" />
        </svg>
        <input v-model="search" :placeholder="t('admin_filter_search')" />
      </div>
      <select v-model="planFilter" class="admin-filter-select">
        <option value="">{{ t('admin_all') }}</option>
        <option value="free">Free</option>
        <option value="pro">Pro</option>
        <option value="enterprise">Enterprise</option>
      </select>
      <select v-model="statusFilter" class="admin-filter-select">
        <option value="">{{ t('admin_all') }}</option>
        <option value="true">{{ t('admin_status_active') }}</option>
        <option value="false">{{ t('admin_status_suspended') }}</option>
      </select>
    </div>

    <AdminTeamTable
      :teams="store.teams"
      :loading="store.loading"
      :total="store.teamsTotal"
      @view="openDrawer"
      @changePlan="confirmChangePlan"
      @regenerateCode="confirmRegenerateCode"
      @suspend="confirmSuspendTeam"
      @reactivate="confirmSuspendTeam"
      @delete="confirmDeleteTeam"
    />

    <!-- Drawer -->
    <div class="admin-drawer-overlay" :class="{ open: drawerOpen }" @click="closeDrawer"></div>
    <div class="admin-drawer" :class="{ open: drawerOpen }">
      <template v-if="selectedTeam">
        <div class="admin-drawer-header">
          <h3>{{ t('admin_team_detail') }}</h3>
          <button class="icon-btn" @click="closeDrawer">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <line x1="18" y1="6" x2="6" y2="18" /><line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>
        <div class="admin-drawer-body">
          <!-- Team name + status -->
          <div class="admin-drawer-section">
            <h4 class="admin-drawer-section-title">{{ t('admin_team_metadata') }}</h4>
            <div class="admin-drawer-meta">
              <div class="admin-meta-row">
                <span class="admin-meta-label">{{ t('admin_col_name') }}</span>
                <span class="admin-meta-value">{{ selectedTeam.name }}</span>
              </div>
              <div class="admin-meta-row">
                <span class="admin-meta-label">{{ t('admin_col_code') }}</span>
                <span class="admin-meta-value admin-meta-code">{{ selectedTeam.invite_code }}</span>
              </div>
              <div class="admin-meta-row">
                <span class="admin-meta-label">{{ t('admin_col_plan') }}</span>
                <span class="badge" :class="selectedTeam.plan === 'pro' || selectedTeam.plan === 'enterprise' ? 'badge-blue' : 'badge-grey'">
                  {{ selectedTeam.plan || 'Free' }}
                </span>
              </div>
              <div class="admin-meta-row">
                <span class="admin-meta-label">{{ t('admin_col_status') }}</span>
                <span class="badge" :class="selectedTeam.is_active ? 'badge-green' : 'badge-red'">
                  {{ selectedTeam.is_active ? t('admin_status_active') : t('admin_status_suspended') }}
                </span>
              </div>
              <div class="admin-meta-row">
                <span class="admin-meta-label">{{ t('created') }}</span>
                <span class="admin-meta-value">{{ new Date(selectedTeam.created_at).toLocaleDateString() }}</span>
              </div>
            </div>
          </div>

          <!-- Stats -->
          <div class="admin-drawer-section">
            <h4 class="admin-drawer-section-title">{{ t('admin_team_stats') }}</h4>
            <div class="admin-drawer-stats">
              <div class="admin-drawer-stat">
                <span class="admin-drawer-stat-value">{{ selectedTeam.members_count ?? '—' }}</span>
                <span class="admin-drawer-stat-label">{{ t('admin_col_members') }}</span>
              </div>
              <div class="admin-drawer-stat">
                <span class="admin-drawer-stat-value">{{ selectedTeam.experiments_count ?? '—' }}</span>
                <span class="admin-drawer-stat-label">{{ t('admin_col_experiments') }}</span>
              </div>
              <div class="admin-drawer-stat">
                <span class="admin-drawer-stat-value">{{ (selectedTeam.storage_used ?? 0).toFixed(2) }} {{ selectedTeam.storage_unit || 'GB' }}</span>
                <span class="admin-drawer-stat-label">{{ t('admin_col_storage') }}</span>
              </div>
            </div>
          </div>

          <!-- Force add user -->
          <div class="admin-drawer-section">
            <h4 class="admin-drawer-section-title">{{ t('admin_team_force_add') }}</h4>
            <div class="admin-force-add">
              <input v-model="forceAddEmail" :placeholder="t('admin_team_force_add_placeholder')" class="admin-force-input" type="email" />
              <button class="btn btn-blue btn-sm" :disabled="!forceAddEmail.trim()" @click="forceAddUser">
                {{ t('admin_team_force_add_btn') }}
              </button>
            </div>
          </div>

          <!-- Danger Zone -->
          <div class="admin-drawer-section admin-danger-section">
            <h4 class="admin-drawer-section-title admin-danger-title">{{ t('admin_user_danger_zone') }}</h4>
            <div class="admin-danger-actions">
              <button class="btn btn-outline btn-sm" @click="confirmRegenerateCode(selectedTeam)">
                {{ t('admin_action_regenerate_code') }}
              </button>
              <button class="btn btn-outline btn-sm" @click="confirmChangePlan(selectedTeam)">
                {{ t('admin_action_change_plan') }}
              </button>
              <button v-if="selectedTeam.is_active" class="btn btn-red btn-sm" @click="confirmSuspendTeam(selectedTeam); closeDrawer()">
                {{ t('admin_action_suspend') }}
              </button>
              <button v-else class="btn btn-outline btn-sm" style="border-color: #34d399; color: #34d399;" @click="confirmSuspendTeam(selectedTeam); closeDrawer()">
                {{ t('admin_action_reactivate') }}
              </button>
              <button class="btn btn-red btn-sm" @click="confirmDeleteTeam(selectedTeam); closeDrawer()">
                {{ t('admin_action_delete') }}
              </button>
            </div>
          </div>
        </div>
      </template>
    </div>

    <!-- Confirm Dialog -->
    <AppModal :open="confirmOpen" :title="t('admin_confirm_title')" @close="confirmOpen = false">
      <p style="color: var(--text); margin-bottom: 16px;">{{ confirmMessage }}</p>
      <template #footer>
        <button class="btn btn-outline" @click="confirmOpen = false">{{ t('general_cancel') }}</button>
        <button class="btn btn-red" :disabled="confirmLoading" @click="executeConfirm">
          {{ confirmLoading ? t('admin_saving') : t('general_confirm') }}
        </button>
      </template>
    </AppModal>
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

.admin-drawer-overlay {
  position: fixed; inset: 0; background: rgba(0,0,0,.6); z-index: 150;
  opacity: 0; pointer-events: none; transition: opacity .25s;
}
.admin-drawer-overlay.open { opacity: 1; pointer-events: auto; }
.admin-drawer {
  position: fixed; top: 0; right: 0; bottom: 0; width: 400px; max-width: 90vw;
  background: var(--surface2); border-left: 1px solid var(--border);
  z-index: 151; transform: translateX(100%); transition: transform .25s ease;
  display: flex; flex-direction: column; overflow: hidden;
  box-shadow: -8px 0 30px rgba(0,0,0,.5);
}
.admin-drawer.open { transform: translateX(0); }
.admin-drawer-header {
  display: flex; align-items: center; justify-content: space-between;
  padding: 20px; border-bottom: 1px solid var(--border);
}
.admin-drawer-header h3 { font-size: 16px; font-weight: 700; color: #fff; }
.admin-drawer-body {
  flex: 1; overflow-y: auto; padding: 20px;
  display: flex; flex-direction: column; gap: 20px;
}
.admin-drawer-section { display: flex; flex-direction: column; gap: 10px; }
.admin-drawer-section-title {
  font-size: 11px; font-weight: 700; color: var(--muted);
  text-transform: uppercase; letter-spacing: .8px;
}
.admin-drawer-meta { display: flex; flex-direction: column; gap: 8px; }
.admin-meta-row { display: flex; justify-content: space-between; align-items: center; }
.admin-meta-label { font-size: 13px; color: var(--muted); }
.admin-meta-value { font-size: 13px; color: var(--text); font-weight: 600; }
.admin-meta-code { font-family: monospace; color: var(--orange); }
.admin-drawer-stats { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 10px; }
.admin-drawer-stat {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 8px; padding: 12px; text-align: center;
}
.admin-drawer-stat-value { font-size: 14px; font-weight: 700; color: #fff; display: block; }
.admin-drawer-stat-label { font-size: 11px; color: var(--muted); margin-top: 2px; }
.admin-force-add { display: flex; gap: 8px; }
.admin-force-input {
  flex: 1; padding: 8px 12px; border: 1.5px solid var(--border); border-radius: 8px;
  font-size: 13px; background: rgba(0,0,0,0.3); color: var(--text); outline: none;
}
.admin-force-input:focus { border-color: var(--orange); }
.admin-force-input::placeholder { color: var(--muted); }
.admin-danger-section { border-top: 1px solid rgba(255,77,109,.2); padding-top: 16px; }
.admin-danger-title { color: var(--red); }
.admin-danger-actions { display: flex; flex-direction: column; gap: 8px; }
</style>
