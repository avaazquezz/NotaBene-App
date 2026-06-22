// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — Admin Store (Pinia setup store)
// State: stats, users, teams, announcements, auditLog, systemHealth
// Actions for each admin endpoint using $api (getApi pattern)
// ─────────────────────────────────────────────────────────────────────────────
import { defineStore } from 'pinia'
import type {
  AdminStats,
  AdminUser,
  AdminTeam,
  SystemHealth,
  StorageBreakdown,
  Announcement,
  AnnouncementCreatePayload,
  AuditLogEntry,
  PaginatedResponse,
} from '~/types'

export const useAdminStore = defineStore('admin', () => {
  // ── State ───────────────────────────────────────────────────────────────
  const stats = ref<AdminStats | null>(null)
  const users = ref<AdminUser[]>([])
  const usersTotal = ref(0)
  const teams = ref<AdminTeam[]>([])
  const teamsTotal = ref(0)
  const announcements = ref<Announcement[]>([])
  const auditLog = ref<AuditLogEntry[]>([])
  const auditLogTotal = ref(0)
  const systemHealth = ref<SystemHealth | null>(null)
  const storageBreakdown = ref<StorageBreakdown[]>([])
  const loading = ref(false)

  // ── API helper ───────────────────────────────────────────────────────────
  function getApi() {
    const { $api } = useNuxtApp()
    return $api as ReturnType<typeof $fetch.create>
  }

  // ── Platform Dashboard ───────────────────────────────────────────────────
  async function fetchStats() {
    loading.value = true
    try {
      stats.value = await getApi()('/api/admin/stats')
    } catch {
      stats.value = null
    } finally {
      loading.value = false
    }
  }

  // ── Users ────────────────────────────────────────────────────────────────
  async function fetchUsers(params?: Record<string, string>) {
    loading.value = true
    try {
      const query = new URLSearchParams(params || {}).toString()
      const res = await getApi()<PaginatedResponse<AdminUser>>(`/api/admin/users?${query}`)
      users.value = res.items
      usersTotal.value = res.total
    } catch {
      users.value = []
      usersTotal.value = 0
    } finally {
      loading.value = false
    }
  }

  async function updateUser(userId: string, data: Partial<AdminUser>) {
    const api = getApi()
    const updated = await api<AdminUser>(`/api/admin/users/${userId}`, {
      method: 'PATCH',
      body: data,
    })
    const idx = users.value.findIndex((u) => u.id === userId)
    if (idx !== -1) users.value[idx] = updated
    return updated
  }

  async function deleteUser(userId: string) {
    await getApi()(`/api/admin/users/${userId}?confirm=true`, { method: 'DELETE' })
    users.value = users.value.filter((u) => u.id !== userId)
    usersTotal.value = Math.max(0, usersTotal.value - 1)
  }

  async function impersonateUser(userId: string) {
    return await getApi()<{ access_token: string; user: AdminUser }>(`/api/admin/users/${userId}/impersonate`, {
      method: 'POST',
    })
  }

  async function forceLogout(userId: string) {
    await getApi()(`/api/admin/users/${userId}/force-logout`, { method: 'POST' })
  }

  // ── Teams ────────────────────────────────────────────────────────────────
  async function fetchTeams(params?: Record<string, string>) {
    loading.value = true
    try {
      const query = new URLSearchParams(params || {}).toString()
      const res = await getApi()<PaginatedResponse<AdminTeam>>(`/api/admin/teams?${query}`)
      teams.value = res.items
      teamsTotal.value = res.total
    } catch {
      teams.value = []
      teamsTotal.value = 0
    } finally {
      loading.value = false
    }
  }

  async function updateTeam(teamId: string, data: Partial<AdminTeam>) {
    const api = getApi()
    const updated = await api<AdminTeam>(`/api/admin/teams/${teamId}`, {
      method: 'PATCH',
      body: data,
    })
    const idx = teams.value.findIndex((t) => t.id === teamId)
    if (idx !== -1) teams.value[idx] = updated
    return updated
  }

  async function deleteTeam(teamId: string) {
    await getApi()(`/api/admin/teams/${teamId}?confirm=true`, { method: 'DELETE' })
    teams.value = teams.value.filter((t) => t.id !== teamId)
    teamsTotal.value = Math.max(0, teamsTotal.value - 1)
  }

  async function regenerateTeamCode(teamId: string) {
    return await getApi()<{ invite_code: string }>(`/api/admin/teams/${teamId}/regenerate-code`, {
      method: 'POST',
    })
  }

  async function addUserToTeam(teamId: string, email: string) {
    return await getApi()(`/api/admin/teams/${teamId}/add-user`, {
      method: 'POST',
      body: { email },
    })
  }

  // ── System Health ───────────────────────────────────────────────────────
  async function fetchSystemHealth() {
    loading.value = true
    try {
      const [health, storage] = await Promise.all([
        getApi()<SystemHealth>('/api/admin/system'),
        getApi()<StorageBreakdown[]>('/api/admin/system/storage-breakdown').catch(() => []),
      ])
      systemHealth.value = health
      storageBreakdown.value = storage
    } catch {
      systemHealth.value = null
      storageBreakdown.value = []
    } finally {
      loading.value = false
    }
  }

  async function triggerAlertEngine() {
    return await getApi()('/api/admin/system/trigger-alert-engine', {
      method: 'POST',
    })
  }

  // ── Announcements ───────────────────────────────────────────────────────
  async function fetchAnnouncements() {
    try {
      const res = await getApi()<PaginatedResponse<Announcement>>('/api/admin/announcements')
      announcements.value = res.items
    } catch {
      announcements.value = []
    }
  }

  async function createAnnouncement(payload: AnnouncementCreatePayload) {
    const created = await getApi()<Announcement>('/api/admin/announcements', {
      method: 'POST',
      body: payload,
    })
    announcements.value.unshift(created)
    return created
  }

  async function updateAnnouncement(id: string, payload: Partial<AnnouncementCreatePayload>) {
    const updated = await getApi()<Announcement>(`/api/admin/announcements/${id}`, {
      method: 'PATCH',
      body: payload,
    })
    const idx = announcements.value.findIndex((a) => a.id === id)
    if (idx !== -1) announcements.value[idx] = updated
    return updated
  }

  async function deleteAnnouncement(id: string) {
    await getApi()(`/api/admin/announcements/${id}`, { method: 'DELETE' })
    announcements.value = announcements.value.filter((a) => a.id !== id)
  }

  // ── Audit Log ────────────────────────────────────────────────────────────
  async function fetchAuditLog(params?: Record<string, string>) {
    loading.value = true
    try {
      const query = new URLSearchParams(params || {}).toString()
      const res = await getApi()<PaginatedResponse<AuditLogEntry>>(`/api/admin/audit-log?${query}`)
      auditLog.value = res.items
      auditLogTotal.value = res.total
    } catch {
      auditLog.value = []
      auditLogTotal.value = 0
    } finally {
      loading.value = false
    }
  }

  return {
    stats,
    users,
    usersTotal,
    teams,
    teamsTotal,
    announcements,
    auditLog,
    auditLogTotal,
    systemHealth,
    storageBreakdown,
    loading,
    fetchStats,
    fetchUsers,
    updateUser,
    deleteUser,
    impersonateUser,
    forceLogout,
    fetchTeams,
    updateTeam,
    deleteTeam,
    regenerateTeamCode,
    addUserToTeam,
    fetchSystemHealth,
    triggerAlertEngine,
    fetchAnnouncements,
    createAnnouncement,
    updateAnnouncement,
    deleteAnnouncement,
    fetchAuditLog,
  }
})
