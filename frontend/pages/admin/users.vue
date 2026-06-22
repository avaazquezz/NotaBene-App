<!--
  ─────────────────────────────────────────────────────────────────────────────
  NotaBene — Admin Users Management
  Filters, user table, slide-over right drawer for user detail
  ─────────────────────────────────────────────────────────────────────────────
-->
<script setup lang="ts">
import { useAdminStore } from '~/stores/admin'
import type { AdminUser } from '~/types'

definePageMeta({ middleware: ['admin'], layout: 'admin' })

const store = useAdminStore()
const { t } = useI18n()

// Filters
const search = ref('')
const statusFilter = ref('')
const roleFilter = ref('')
const adminFilter = ref('')
const hasTeamFilter = ref('')

// Selected user for side panel
const selectedUser = ref<AdminUser | null>(null)
const drawerOpen = ref(false)
const editingUser = ref<{ name: string; role: string; lab: string }>({ name: '', role: '', lab: '' })

// Confirm dialog state
const confirmOpen = ref(false)
const confirmAction = ref('')
const confirmTarget = ref<AdminUser | null>(null)
const confirmMessage = ref('')
const confirmLoading = ref(false)

function openDrawer(user: AdminUser) {
  selectedUser.value = user
  editingUser.value = { name: user.name, role: user.role, lab: user.lab || '' }
  drawerOpen.value = true
}

function closeDrawer() {
  drawerOpen.value = false
  selectedUser.value = null
}

function buildFilters(): Record<string, string> {
  const p: Record<string, string> = {}
  if (search.value) p.search = search.value
  if (statusFilter.value) p.is_active = statusFilter.value
  if (roleFilter.value) p.role = roleFilter.value
  if (adminFilter.value) p.is_admin = adminFilter.value
  if (hasTeamFilter.value) p.has_team = hasTeamFilter.value
  return p
}

async function loadUsers() {
  await store.fetchUsers(buildFilters())
}

// Confirm dialog actions
function confirmSuspend(user: AdminUser) {
  confirmTarget.value = user
  confirmAction.value = user.is_active ? 'suspend' : 'reactivate'
  confirmMessage.value = user.is_active
    ? t('admin_suspend_confirm', { name: user.name })
    : t('admin_reactivate_confirm', { name: user.name })
  confirmOpen.value = true
}

function confirmDelete(user: AdminUser) {
  confirmTarget.value = user
  confirmAction.value = 'delete'
  confirmMessage.value = t('admin_delete_user_confirm', { name: user.name })
  confirmOpen.value = true
}

function confirmImpersonate(user: AdminUser) {
  confirmTarget.value = user
  confirmAction.value = 'impersonate'
  confirmMessage.value = t('admin_impersonate_confirm', { name: user.name })
  confirmOpen.value = true
}

async function executeConfirm() {
  if (!confirmTarget.value) return
  confirmLoading.value = true
  try {
    if (confirmAction.value === 'suspend') {
      await store.updateUser(confirmTarget.value.id, { is_active: false } as any)
    } else if (confirmAction.value === 'reactivate') {
      await store.updateUser(confirmTarget.value.id, { is_active: true } as any)
    } else if (confirmAction.value === 'delete') {
      await store.deleteUser(confirmTarget.value.id)
      if (selectedUser.value?.id === confirmTarget.value.id) closeDrawer()
    } else if (confirmAction.value === 'impersonate') {
      const { access_token } = await store.impersonateUser(confirmTarget.value.id)
      const baseUrl = window.location.origin
      window.open(`${baseUrl}/?impersonate=${access_token}`, '_blank')
    }
  } catch {
    // Error handled by toast
  } finally {
    confirmLoading.value = false
    confirmOpen.value = false
    confirmTarget.value = null
  }
}

async function saveUserProfile() {
  if (!selectedUser.value) return
  await store.updateUser(selectedUser.value.id, editingUser.value as any)
  selectedUser.value = { ...selectedUser.value, ...editingUser.value }
}

async function toggleAdmin() {
  if (!selectedUser.value) return
  const newVal = !selectedUser.value.is_admin
  await store.updateUser(selectedUser.value.id, { is_admin: newVal } as any)
  selectedUser.value.is_admin = newVal
}

async function forceUserLogout() {
  if (!selectedUser.value) return
  await store.forceLogout(selectedUser.value.id)
}

// Debounced search
let searchTimer: ReturnType<typeof setTimeout> | null = null
watch(search, () => {
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => loadUsers(), 300)
})
watch([statusFilter, roleFilter, adminFilter, hasTeamFilter], loadUsers)

onMounted(loadUsers)
</script>

<template>
  <div class="admin-page">
    <div class="page-header">
      <div>
        <h1 class="page-title">{{ t('admin_users_title') }}</h1>
        <p class="page-subtitle">{{ t('admin_users_subtitle') }}</p>
      </div>
    </div>

    <!-- Filters -->
    <div class="admin-filters">
      <div class="search-box">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <circle cx="11" cy="11" r="8" /><line x1="21" y1="21" x2="16.65" y2="16.65" />
        </svg>
        <input v-model="search" :placeholder="t('admin_filter_search')" />
      </div>
      <select v-model="statusFilter" class="admin-filter-select">
        <option value="">{{ t('admin_all') }}</option>
        <option value="true">{{ t('admin_status_active') }}</option>
        <option value="false">{{ t('admin_status_suspended') }}</option>
      </select>
      <select v-model="roleFilter" class="admin-filter-select">
        <option value="">{{ t('admin_all') }}</option>
        <option value="chercheur">{{ t('role_chercheur') }}</option>
        <option value="technicien">{{ t('role_technicien') }}</option>
        <option value="phd">{{ t('role_phd') }}</option>
        <option value="postdoc">{{ t('role_postdoc') }}</option>
        <option value="pi">{{ t('role_pi') }}</option>
        <option value="etudiant">{{ t('role_etudiant') }}</option>
      </select>
      <select v-model="adminFilter" class="admin-filter-select">
        <option value="">{{ t('admin_all') }}</option>
        <option value="true">Admin</option>
        <option value="false">{{ t('admin_unknown') }}</option>
      </select>
      <select v-model="hasTeamFilter" class="admin-filter-select">
        <option value="">{{ t('admin_all') }}</option>
        <option value="true">{{ t('admin_filter_has_team') }}</option>
        <option value="false">{{ t('admin_no_team') }}</option>
      </select>
    </div>

    <!-- Table -->
    <AdminUserTable
      :users="store.users"
      :loading="store.loading"
      :total="store.usersTotal"
      @suspend="confirmSuspend"
      @reactivate="confirmSuspend"
      @impersonate="confirmImpersonate"
      @delete="confirmDelete"
      @view="openDrawer"
    />

    <!-- Slide-over Drawer -->
    <div v-if="selectedUser" class="admin-drawer-overlay" :class="{ open: drawerOpen }" @click="closeDrawer"></div>
    <div class="admin-drawer" :class="{ open: drawerOpen }">
      <template v-if="selectedUser">
        <div class="admin-drawer-header">
          <h3>{{ t('admin_user_detail') }}</h3>
          <button class="icon-btn" @click="closeDrawer">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <line x1="18" y1="6" x2="6" y2="18" /><line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>

        <div class="admin-drawer-body">
          <!-- Avatar + name -->
          <div class="admin-drawer-user">
            <div class="admin-drawer-avatar" :class="{ 'admin-user-admin': selectedUser.is_admin }">
              {{ selectedUser.name.split(' ').map(n => n[0]).join('').substring(0, 2).toUpperCase() }}
            </div>
            <div>
              <div class="admin-drawer-name">{{ selectedUser.name }}</div>
              <div class="admin-drawer-email">{{ selectedUser.email }}</div>
            </div>
          </div>

          <!-- Profile section -->
          <div class="admin-drawer-section">
            <h4 class="admin-drawer-section-title">{{ t('admin_user_profile') }}</h4>
            <div class="form-group">
              <label>{{ t('admin_col_name') }}</label>
              <input v-model="editingUser.name" @blur="saveUserProfile" />
            </div>
            <div class="form-group">
              <label>{{ t('admin_col_role') }}</label>
              <select v-model="editingUser.role" @change="saveUserProfile">
                <option value="chercheur">{{ t('role_chercheur') }}</option>
                <option value="technicien">{{ t('role_technicien') }}</option>
                <option value="phd">{{ t('role_phd') }}</option>
                <option value="postdoc">{{ t('role_postdoc') }}</option>
                <option value="pi">{{ t('role_pi') }}</option>
                <option value="etudiant">{{ t('role_etudiant') }}</option>
              </select>
            </div>
            <div class="form-group">
              <label>Lab</label>
              <input v-model="editingUser.lab" @blur="saveUserProfile" />
            </div>
          </div>

          <!-- Team -->
          <div class="admin-drawer-section">
            <h4 class="admin-drawer-section-title">{{ t('admin_user_team') }}</h4>
            <div v-if="selectedUser.team_name" class="admin-drawer-team-card">
              <span class="admin-drawer-team-name">{{ selectedUser.team_name }}</span>
              <span class="badge" :class="selectedUser.plan === 'pro' || selectedUser.plan === 'enterprise' ? 'badge-blue' : 'badge-grey'">
                {{ selectedUser.plan || 'Free' }}
              </span>
            </div>
            <span v-else class="admin-td-muted">{{ t('admin_no_team') }}</span>
          </div>

          <!-- Stats -->
          <div class="admin-drawer-section">
            <h4 class="admin-drawer-section-title">{{ t('admin_user_stats') }}</h4>
            <div class="admin-drawer-stats">
              <div class="admin-drawer-stat">
                <span class="admin-drawer-stat-value">{{ new Date(selectedUser.created_at).toLocaleDateString() }}</span>
                <span class="admin-drawer-stat-label">{{ t('admin_col_joined') }}</span>
              </div>
              <div class="admin-drawer-stat">
                <span class="admin-drawer-stat-value">{{ selectedUser.last_seen_at ? new Date(selectedUser.last_seen_at).toLocaleDateString() : t('admin_never') }}</span>
                <span class="admin-drawer-stat-label">{{ t('admin_col_last_seen') }}</span>
              </div>
            </div>
          </div>

          <!-- Admin Toggle -->
          <div class="admin-drawer-section">
            <h4 class="admin-drawer-section-title">{{ t('admin_user_admin_toggle') }}</h4>
            <label class="admin-toggle">
              <input type="checkbox" :checked="selectedUser.is_admin" @change="toggleAdmin" />
              <span class="admin-toggle-slider"></span>
              <span class="admin-toggle-label">{{ selectedUser.is_admin ? 'Admin' : t('admin_unknown') }}</span>
            </label>
          </div>

          <!-- Danger Zone -->
          <div class="admin-drawer-section admin-danger-section">
            <h4 class="admin-drawer-section-title admin-danger-title">{{ t('admin_user_danger_zone') }}</h4>
            <div class="admin-danger-actions">
              <button class="btn btn-outline btn-sm" @click="forceUserLogout">
                {{ t('admin_force_logout') }}
              </button>
              <button class="btn btn-outline btn-sm" @click="confirmImpersonate(selectedUser); closeDrawer()">
                {{ t('admin_action_impersonate') }}
              </button>
              <button v-if="selectedUser.is_active" class="btn btn-red btn-sm" @click="confirmSuspend(selectedUser); closeDrawer()">
                {{ t('admin_action_suspend') }}
              </button>
              <button v-else class="btn btn-outline btn-sm" style="border-color: #34d399; color: #34d399;" @click="confirmSuspend(selectedUser); closeDrawer()">
                {{ t('admin_action_reactivate') }}
              </button>
              <button class="btn btn-red btn-sm" @click="confirmDelete(selectedUser); closeDrawer()">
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

/* Drawer (slide-over from right) */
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
.admin-drawer-user { display: flex; align-items: center; gap: 14px; }
.admin-drawer-avatar {
  width: 48px; height: 48px; border-radius: 50%;
  background: linear-gradient(135deg, #555, #777);
  color: #fff; display: flex; align-items: center; justify-content: center;
  font-size: 16px; font-weight: 700; flex-shrink: 0;
}
.admin-drawer-avatar.admin-user-admin {
  background: linear-gradient(135deg, #e65100, #ffab40); color: #000;
}
.admin-drawer-name { font-size: 16px; font-weight: 700; color: #fff; }
.admin-drawer-email { font-size: 13px; color: var(--muted); }
.admin-drawer-section { display: flex; flex-direction: column; gap: 10px; }
.admin-drawer-section-title {
  font-size: 11px; font-weight: 700; color: var(--muted);
  text-transform: uppercase; letter-spacing: .8px;
}
.admin-drawer-team-card {
  display: flex; align-items: center; gap: 10px;
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 8px; padding: 10px 14px;
}
.admin-drawer-team-name { font-weight: 600; color: var(--text); }
.admin-drawer-stats { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.admin-drawer-stat {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 8px; padding: 12px; text-align: center;
}
.admin-drawer-stat-value { font-size: 16px; font-weight: 700; color: #fff; display: block; }
.admin-drawer-stat-label { font-size: 11px; color: var(--muted); margin-top: 2px; }

/* Toggle switch */
.admin-toggle {
  display: flex; align-items: center; gap: 10px; cursor: pointer;
}
.admin-toggle input { display: none; }
.admin-toggle-slider {
  width: 40px; height: 22px; border-radius: 11px;
  background: rgba(255,255,255,0.1); position: relative; transition: .2s;
}
.admin-toggle-slider::after {
  content: ''; position: absolute; top: 3px; left: 3px;
  width: 16px; height: 16px; border-radius: 50%;
  background: var(--muted); transition: .2s;
}
.admin-toggle input:checked + .admin-toggle-slider {
  background: var(--orange); box-shadow: 0 0 8px rgba(255,171,64,.4);
}
.admin-toggle input:checked + .admin-toggle-slider::after {
  transform: translateX(18px); background: #fff;
}
.admin-toggle-label { font-size: 13px; color: var(--text); }

.admin-danger-section {
  border-top: 1px solid rgba(255,77,109,.2);
  padding-top: 16px;
}
.admin-danger-title { color: var(--red); }
.admin-danger-actions { display: flex; flex-direction: column; gap: 8px; }
.admin-td-muted { color: var(--muted); font-size: 13px; }
</style>
