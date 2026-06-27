// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — Inventory Store (Pinia setup store)
// Manages inventory items + orders state
// ─────────────────────────────────────────────────────────────────────────────
import { defineStore } from 'pinia'
import type { InventoryItem, Order, InventoryBatch, PaginatedResponse } from '~/types'

export interface InventoryFilters {
  category: string | null
  status: string | null
  search: string
  showExhausted: boolean
}

export interface OrderFilters {
  status: string | null
  search: string
}

export interface ImportResult {
  imported: number
  skipped_duplicates: number
  errors: string[]
}

export const useInventoryStore = defineStore('inventory', () => {
  // ── State ────────────────────────────────────────────────────────────────
  const items = ref<InventoryItem[]>([])
  const orders = ref<Order[]>([])
  const alerts = ref<InventoryItem[]>([])
  const loading = ref(false)
  const loadingOrders = ref(false)
  const loadingAlerts = ref(false)
  const total = ref(0)
  const totalOrders = ref(0)
  const page = ref(1)
  const ordersPage = ref(1)
  const limit = ref(20)

  const invFilters = ref<InventoryFilters>({
    category: null,
    status: null,
    search: '',
    showExhausted: false,
  })
  const orderFilters = ref<OrderFilters>({
    status: null,
    search: '',
  })

  const pages = computed(() => Math.max(1, Math.ceil(total.value / limit.value)))
  const orderPages = computed(() => Math.max(1, Math.ceil(totalOrders.value / limit.value)))

  // ── Helpers ───────────────────────────────────────────────────────────────
  function getApi() {
    const { $api } = useNuxtApp()
    return $api as ReturnType<typeof $fetch.create>
  }

  function buildInvParams(overridePage?: number) {
    const p: Record<string, string | number | boolean> = {
      page: overridePage ?? page.value,
      limit: limit.value,
      show_exhausted: invFilters.value.showExhausted,
    }
    if (invFilters.value.search) p.search = invFilters.value.search
    if (invFilters.value.category) p.category = invFilters.value.category
    if (invFilters.value.status) p.status = invFilters.value.status
    return p
  }

  function buildOrderParams(overridePage?: number) {
    const p: Record<string, string | number> = {
      page: overridePage ?? ordersPage.value,
      limit: limit.value,
    }
    if (orderFilters.value.status) p.status = orderFilters.value.status
    if (orderFilters.value.search) p.search = orderFilters.value.search
    return p
  }

  // ── Inventory Actions ────────────────────────────────────────────────────

  async function fetchItems(p?: number) {
    loading.value = true
    try {
      const api = getApi()
      const res = await api<PaginatedResponse<InventoryItem>>('/api/inventory', {
        params: buildInvParams(p),
      })
      items.value = res.items
      total.value = res.total
      if (p) page.value = p
    } finally {
      loading.value = false
    }
  }

  async function createItem(data: Record<string, unknown>) {
    const api = getApi()
    const item = await api<InventoryItem>('/api/inventory', {
      method: 'POST',
      body: data,
    })
    await fetchItems()
    return item
  }

  async function updateItem(id: string, data: Record<string, unknown>) {
    const api = getApi()
    const item = await api<InventoryItem>(`/api/inventory/${id}`, {
      method: 'PATCH',
      body: data,
    })
    await fetchItems()
    return item
  }

  async function deleteItem(id: string) {
    const api = getApi()
    await api(`/api/inventory/${id}`, { method: 'DELETE' })
    await fetchItems()
  }

  async function addLot(id: string, data: Record<string, unknown>) {
    const api = getApi()
    const item = await api<InventoryItem>(`/api/inventory/${id}/add-lot`, {
      method: 'PATCH',
      body: data,
    })
    await fetchItems()
    return item
  }

  async function importItems(items: Record<string, unknown>[]) {
    const api = getApi()
    const result = await api<ImportResult>('/api/inventory/import', {
      method: 'POST',
      body: items,
    })
    await fetchItems()
    return result
  }

  // ── Alerts Actions ───────────────────────────────────────────────────────

  async function fetchAlerts() {
    loadingAlerts.value = true
    try {
      const api = getApi()
      alerts.value = await api<InventoryItem[]>('/api/inventory/alerts')
    } finally {
      loadingAlerts.value = false
    }
  }

  // ── Order Actions ────────────────────────────────────────────────────────

  async function fetchOrders(p?: number) {
    loadingOrders.value = true
    try {
      const api = getApi()
      const res = await api<PaginatedResponse<Order>>('/api/orders', {
        params: buildOrderParams(p),
      })
      orders.value = res.items
      totalOrders.value = res.total
      if (p) ordersPage.value = p
    } finally {
      loadingOrders.value = false
    }
  }

  async function createOrder(data: Record<string, unknown>) {
    const api = getApi()
    const order = await api<Order>('/api/orders', {
      method: 'POST',
      body: data,
    })
    await fetchOrders()
    return order
  }

  async function updateOrder(id: string, data: Record<string, unknown>) {
    const api = getApi()
    const order = await api<Order>(`/api/orders/${id}`, {
      method: 'PATCH',
      body: data,
    })
    await fetchOrders()
    return order
  }

  async function deleteOrder(id: string) {
    const api = getApi()
    await api(`/api/orders/${id}`, { method: 'DELETE' })
    await fetchOrders()
  }

  async function receiveOrder(id: string, data: Record<string, unknown>) {
    const api = getApi()
    const order = await api<Order>(`/api/orders/${id}/receive`, {
      method: 'POST',
      body: data,
    })
    await fetchOrders()
    await fetchItems()
    return order
  }

  // ── Batch Actions ─────────────────────────────────────────────────────────

  async function fetchBatches(itemId: string, showExhausted = false): Promise<InventoryBatch[]> {
    const api = getApi()
    return await api<InventoryBatch[]>(`/api/inventory/${itemId}/batches`, {
      params: { show_exhausted: showExhausted },
    })
  }

  async function createBatch(itemId: string, data: Record<string, unknown>): Promise<InventoryBatch> {
    const api = getApi()
    const batch = await api<InventoryBatch>(`/api/inventory/${itemId}/batches`, {
      method: 'POST',
      body: data,
    })
    await fetchItems()
    return batch
  }

  async function updateBatch(batchId: string, data: Record<string, unknown>): Promise<InventoryBatch> {
    const api = getApi()
    const batch = await api<InventoryBatch>(`/api/inventory/batches/${batchId}`, {
      method: 'PATCH',
      body: data,
    })
    await fetchItems()
    return batch
  }

  async function deleteBatch(batchId: string): Promise<void> {
    const api = getApi()
    await api(`/api/inventory/batches/${batchId}`, { method: 'DELETE' })
    await fetchItems()
  }

  async function fetchLinkedExperiments(itemId: string): Promise<Array<{id: string; title: string; status: string; created_at: string; created_by: string | null}>> {
    const api = getApi()
    return await api(`/api/inventory/${itemId}/experiments`)
  }

  return {
    // State (readonly to enforce actions-only mutation)
    items: readonly(items),
    orders: readonly(orders),
    alerts: readonly(alerts),
    loading: readonly(loading),
    loadingOrders: readonly(loadingOrders),
    loadingAlerts: readonly(loadingAlerts),
    total: readonly(total),
    totalOrders: readonly(totalOrders),
    page: readonly(page),
    ordersPage: readonly(ordersPage),
    limit: readonly(limit),
    invFilters,
    orderFilters,
    pages,
    orderPages,

    // Actions
    fetchItems,
    createItem,
    updateItem,
    deleteItem,
    addLot,
    importItems,
    fetchAlerts,
    fetchOrders,
    createOrder,
    updateOrder,
    deleteOrder,
    receiveOrder,
    fetchBatches,
    createBatch,
    updateBatch,
    deleteBatch,
    fetchLinkedExperiments,
  }
})
