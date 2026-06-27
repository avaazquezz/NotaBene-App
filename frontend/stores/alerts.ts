import { defineStore } from 'pinia'
import type { Alert, AlertStats, PaginatedResponse } from '~/types'

export type AlertTab = 'all' | 'auto' | 'manual' | 'mentions' | 'resolved'

export const useAlertsStore = defineStore('alerts', () => {
  // ── State ─────────────────────────────────────────────────────────────────
  const alerts = ref<Alert[]>([])
  const stats = ref<AlertStats>({
    total: 0, unresolved: 0, critical: 0, warning: 0, info: 0,
    auto: 0, manual: 0, mentions: 0,
  })
  const loading = ref(false)
  const loadingStats = ref(false)
  const total = ref(0)
  const page = ref(1)
  const pages = ref(1)
  const limit = ref(30)

  const activeTab = ref<AlertTab>('all')
  const levelFilter = ref<string | null>(null)
  const categoryFilter = ref<string | null>(null)

  // ── Internal ──────────────────────────────────────────────────────────────
  function getApi() {
    const { $api } = useNuxtApp()
    return $api as ReturnType<typeof $fetch.create>
  }

  // ── Actions ───────────────────────────────────────────────────────────────

  async function fetchAlerts(p = 1) {
    loading.value = true
    try {
      const params: Record<string, string | number> = {
        page: p,
        limit: limit.value,
        tab: activeTab.value,
      }
      if (levelFilter.value) params.level = levelFilter.value
      if (categoryFilter.value) params.category = categoryFilter.value

      const data = await getApi()('/api/alerts', { params }) as PaginatedResponse<Alert>
      alerts.value = data.items
      total.value = data.total
      page.value = data.page
      pages.value = data.pages
    } finally {
      loading.value = false
    }
  }

  async function fetchStats() {
    loadingStats.value = true
    try {
      stats.value = await getApi()('/api/alerts/stats') as AlertStats
    } finally {
      loadingStats.value = false
    }
  }

  async function createManualAlert(payload: {
    title: string
    message: string
    level: string
    priority: string
    category?: string | null
    destinations?: string[]
    mentions?: string[]
    deadline?: string | null
  }): Promise<Alert> {
    const alert = await getApi()('/api/alerts', {
      method: 'POST',
      body: payload,
    }) as Alert
    // Prepend to list if the current tab shows it
    if (activeTab.value === 'all' || activeTab.value === 'manual') {
      alerts.value.unshift(alert)
      total.value++
    }
    await fetchStats()
    return alert
  }

  async function resolveAlert(id: string): Promise<Alert> {
    const updated = await getApi()(`/api/alerts/${id}/resolve`, {
      method: 'POST',
    }) as Alert
    // Remove from current list (active tabs don't show resolved)
    if (activeTab.value !== 'resolved') {
      alerts.value = alerts.value.filter(a => a.id !== id)
      total.value = Math.max(0, total.value - 1)
    } else {
      const idx = alerts.value.findIndex(a => a.id === id)
      if (idx !== -1) alerts.value[idx] = updated
    }
    await fetchStats()
    return updated
  }

  async function deleteAlert(id: string): Promise<void> {
    await getApi()(`/api/alerts/${id}`, { method: 'DELETE' })
    alerts.value = alerts.value.filter(a => a.id !== id)
    total.value = Math.max(0, total.value - 1)
    await fetchStats()
  }

  function setTab(tab: AlertTab) {
    activeTab.value = tab
    page.value = 1
    fetchAlerts(1)
  }

  function setLevelFilter(level: string | null) {
    levelFilter.value = level
    fetchAlerts(1)
  }

  // ── Inbound WS push ───────────────────────────────────────────────────────
  let _wsDisconnect: (() => void) | null = null

  function connectWs() {
    if (_wsDisconnect) return // already connected — don't create a duplicate
    Promise.all([
      import('~/composables/useWebSocket'),
      import('~/composables/useWsBase'),
    ]).then(([{ useWebSocket }, { useWsBase }]) => {
      const wsBase = useWsBase()
      const { connect, disconnect } = useWebSocket({
        url: () => `${wsBase}/api/alerts/ws`,
        onMessage: (data) => handleWsEvent(data),
        roomKey: 'alerts',
      })
      _wsDisconnect = disconnect
      connect()
    })
  }

  function disconnectWs() {
    _wsDisconnect?.()
    _wsDisconnect = null
    _wsDisconnect = null
  }

  function handleWsEvent(event: { event: string; alert?: Alert; alert_id?: string }) {
    if (event.event === 'new_alert' && event.alert) {
      if (activeTab.value === 'all' || activeTab.value === event.alert.type) {
        alerts.value.unshift(event.alert)
        total.value++
      }
      fetchStats()
    } else if (event.event === 'alert_resolved' && event.alert_id) {
      if (activeTab.value !== 'resolved') {
        alerts.value = alerts.value.filter(a => a.id !== event.alert_id)
        total.value = Math.max(0, total.value - 1)
      }
      fetchStats()
    }
  }

  return {
    alerts, stats, loading, loadingStats, total, page, pages, limit,
    activeTab, levelFilter, categoryFilter,
    fetchAlerts, fetchStats, createManualAlert, resolveAlert, deleteAlert,
    setTab, setLevelFilter, connectWs, disconnectWs, handleWsEvent,
  }
})
