import { defineStore } from 'pinia'

export interface RecentExperiment {
  id: string
  title: string
  type: string | null
  status: string
  created_at: string
}

export interface RecentAlert {
  id: string
  title: string | null
  message: string
  level: string
  category: string | null
  created_at: string
}

export interface DashboardStats {
  total_experiments: number
  active_experiments: number
  experiments_by_status: Record<string, number>
  recent_experiments: RecentExperiment[]
  total_inventory: number
  low_stock_items: number
  active_alerts: number
  total_alerts: number
  recent_alerts: RecentAlert[]
  live_animals: number
  animals_to_wean: number
  active_matings: number
  team_members: number
  team_name: string | null
}

const EMPTY: DashboardStats = {
  total_experiments: 0, active_experiments: 0,
  experiments_by_status: {}, recent_experiments: [],
  total_inventory: 0, low_stock_items: 0,
  active_alerts: 0, total_alerts: 0, recent_alerts: [],
  live_animals: 0, animals_to_wean: 0, active_matings: 0,
  team_members: 0, team_name: null,
}

export const useDashboardStore = defineStore('dashboard', () => {
  const stats = ref<DashboardStats>({ ...EMPTY })
  const loading = ref(false)
  const lastFetched = ref<number | null>(null)

  function getApi() {
    const { $api } = useNuxtApp()
    return $api as ReturnType<typeof $fetch.create>
  }

  async function fetchStats(force = false) {
    // Client-side cache: don't re-fetch if loaded less than 60s ago
    if (!force && lastFetched.value && Date.now() - lastFetched.value < 60_000) return

    loading.value = true
    try {
      stats.value = await getApi()('/api/dashboard/stats') as DashboardStats
      lastFetched.value = Date.now()
    } catch {
      stats.value = { ...EMPTY }
    } finally {
      loading.value = false
    }
  }

  return { stats, loading, fetchStats }
})
