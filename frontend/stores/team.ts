// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — Team Store (Pinia setup store)
// State: team, members, loading
// Actions: fetchMyTeam, createTeam, joinTeam, leaveTeam, kickMember,
//          updatePermissions, updateAccessGrants
// Getters: isCreator, memberCount
// ─────────────────────────────────────────────────────────────────────────────
import { defineStore } from 'pinia'
import type { Team, TeamMember, MemberPermissions } from '~/types'
import { useAuthStore } from '~/stores/auth'

export const useTeamStore = defineStore('team', () => {
  const team = ref<Team | null>(null)
  const members = ref<TeamMember[]>([])
  const loading = ref(false)

  const isCreator = computed(() => {
    const auth = useAuthStore()
    return !!(team.value && auth.user && team.value.created_by === auth.user.id)
  })

  const memberCount = computed(() => members.value.length)

  function getApi() {
    const { $api } = useNuxtApp()
    return $api as ReturnType<typeof $fetch.create>
  }

  async function fetchMyTeam() {
    const api = getApi()
    loading.value = true
    try {
      const data = await api<{ team: Team; members: TeamMember[] }>('/api/teams/me')
      team.value = data.team
      members.value = data.members
    } catch {
      team.value = null
      members.value = []
    } finally {
      loading.value = false
    }
  }

  async function createTeam(name: string) {
    const api = getApi()
    const auth = useAuthStore()
    loading.value = true
    try {
      const data = await api<{ team: Team }>('/api/teams', {
        method: 'POST',
        body: { name },
      })
      team.value = data.team
      // Refresh the user to get updated team_id
      await auth.fetchMe()
      // Now fetch full team details
      await fetchMyTeam()
    } finally {
      loading.value = false
    }
  }

  async function joinTeam(inviteCode: string) {
    const api = getApi()
    const auth = useAuthStore()
    loading.value = true
    try {
      await api('/api/teams/join', {
        method: 'POST',
        body: { invite_code: inviteCode.toUpperCase() },
      })
      await auth.fetchMe()
      await fetchMyTeam()
    } finally {
      loading.value = false
    }
  }

  async function leaveTeam() {
    if (!team.value) return
    const api = getApi()
    const auth = useAuthStore()
    loading.value = true
    try {
      await api(`/api/teams/${team.value.id}/leave`, { method: 'POST' })
      team.value = null
      members.value = []
      await auth.fetchMe()
    } finally {
      loading.value = false
    }
  }

  async function kickMember(memberId: string) {
    if (!team.value) return
    const api = getApi()
    try {
      await api(`/api/teams/${team.value.id}/members/${memberId}`, {
        method: 'DELETE',
      })
      members.value = members.value.filter((m) => m.id !== memberId)
    } catch {
      // ignore
    }
  }

  async function updatePermissions(memberId: string, permissions: MemberPermissions) {
    if (!team.value) return
    const api = getApi()
    try {
      await api(`/api/teams/${team.value.id}/members/${memberId}/permissions`, {
        method: 'PATCH',
        body: { permissions },
      })
      const idx = members.value.findIndex((m) => m.id === memberId)
      if (idx !== -1) {
        members.value[idx] = { ...members.value[idx], permissions }
      }
    } catch {
      // ignore
    }
  }

  async function updateAccessGrants(viewerId: string, ownerId: string, granted: boolean) {
    if (!team.value) return
    const api = getApi()
    try {
      const data = await api<{ access_grants: Record<string, string[]> }>(
        `/api/teams/${team.value.id}/access-grants`,
        {
          method: 'PATCH',
          body: { viewer_id: viewerId, owner_id: ownerId, granted },
        },
      )
      team.value.access_grants = data.access_grants
    } catch {
      // ignore
    }
  }

  async function disbandTeam() {
    if (!team.value) return
    const api = getApi()
    const auth = useAuthStore()
    loading.value = true
    try {
      await api(`/api/teams/${team.value.id}`, { method: 'DELETE' })
      team.value = null
      members.value = []
      await auth.fetchMe()
    } finally {
      loading.value = false
    }
  }

  async function fetchAccessGrants() {
    if (!team.value) return
    const api = getApi()
    try {
      const data = await api<{ access_grants: Record<string, string[]> }>(
        `/api/teams/${team.value.id}/access-grants`,
      )
      team.value.access_grants = data.access_grants
    } catch {
      // ignore
    }
  }

  async function fetchMemberNotebook(memberId: string) {
    const api = getApi()
    return await api<{ experiments: any[]; animals: any[] }>(
      `/api/teams/members/${memberId}/notebook`,
    )
  }

  return {
    team,
    members,
    loading,
    isCreator,
    memberCount,
    fetchMyTeam,
    createTeam,
    joinTeam,
    leaveTeam,
    kickMember,
    updatePermissions,
    updateAccessGrants,
    disbandTeam,
    fetchAccessGrants,
    fetchMemberNotebook,
  }
})
