// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — Auth Store (Pinia setup store)
// State: user, accessToken, refreshToken, isAuthenticated
// Persist tokens in memory with refresh token rotation
// ─────────────────────────────────────────────────────────────────────────────
import { defineStore } from 'pinia'
import type { User, LoginPayload, RegisterPayload, AuthResponse, UpdateProfilePayload } from '~/types'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const accessToken = ref<string | null>(null)
  const refreshToken = ref<string | null>(null)

  const isAuthenticated = computed(() => !!accessToken.value)

  // Helper to get $api from NuxtApp
  function getApi() {
    const { $api } = useNuxtApp()
    return $api as ReturnType<typeof $fetch.create>
  }

  function setTokens(tokens: AuthResponse) {
    accessToken.value = tokens.access_token
    refreshToken.value = tokens.refresh_token
    if (import.meta.client) {
      localStorage.setItem('nb_rt', tokens.refresh_token)
    }
  }

  function clearState() {
    user.value = null
    accessToken.value = null
    refreshToken.value = null
    if (import.meta.client) {
      localStorage.removeItem('nb_rt')
    }
  }

  async function login(payload: LoginPayload) {
    const api = getApi()
    const tokens = await api<AuthResponse>('/api/auth/login', {
      method: 'POST',
      body: payload,
    })
    setTokens(tokens)
    await fetchMe()
  }

  async function register(payload: RegisterPayload) {
    const api = getApi()
    const tokens = await api<AuthResponse>('/api/auth/register', {
      method: 'POST',
      body: payload,
    })
    setTokens(tokens)
    await fetchMe()
  }

  async function logout() {
    try {
      const api = getApi()
      await api('/api/auth/logout', {
        method: 'POST',
        body: { refresh_token: refreshToken.value }
      })
    } catch {
      // still clear local state even if request fails
    } finally {
      user.value = null
      accessToken.value = null
      refreshToken.value = null
      await navigateTo('/auth')
    }
  }

  async function refreshAccessToken(): Promise<boolean> {
    if (!refreshToken.value) return false
    try {
      const api = getApi()
      const tokens = await api<AuthResponse>('/api/auth/refresh', {
        method: 'POST',
        body: { refresh_token: refreshToken.value },
      })
      setTokens(tokens)
      return true
    } catch {
      clearState()
      return false
    }
  }

  async function fetchMe() {
    const api = getApi()
    user.value = await api<User>('/api/auth/me')
  }

  async function updateProfile(data: UpdateProfilePayload) {
    const api = getApi()
    user.value = await api<User>('/api/auth/me', {
      method: 'PATCH',
      body: data,
    })
  }

  async function changePassword(currentPassword: string, newPassword: string) {
    const api = getApi()
    await api('/api/auth/change-password', {
      method: 'POST',
      body: { current_password: currentPassword, new_password: newPassword },
    })
  }

  return {
    user,
    accessToken,
    refreshToken,
    isAuthenticated,
    login,
    register,
    logout,
    refreshAccessToken,
    fetchMe,
    updateProfile,
    changePassword,
    setTokens,
    clearState,
  }
})
