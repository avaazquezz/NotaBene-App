import { defineStore } from 'pinia'
import type { Protocol, PaginatedResponse } from '~/types'

export interface ProtocolFilters {
  search: string
  category: string
  tags: string[]
  archived: boolean
}

export const useProtocolsStore = defineStore('protocols', () => {
  // ── State ────────────────────────────────────────────────────────────────
  const protocols = ref<Protocol[]>([])
  const total = ref(0); const page = ref(1); const pages = ref(1); const loading = ref(false)
  const filters = reactive<ProtocolFilters>({ search: '', category: '', tags: [], archived: false })

  const categories = ref<string[]>([])
  const availableTags = ref<string[]>([])
  const loadingMeta = ref(false)

  function getApi() { const { $api } = useNuxtApp(); return $api as ReturnType<typeof $fetch.create> }

  // ── Fetch ────────────────────────────────────────────────────────────────
  async function fetchProtocols(p = 1, limit = 20) {
    loading.value = true
    try {
      const q = new URLSearchParams({ page: String(p), limit: String(limit) })
      if (filters.search) q.set('search', filters.search)
      if (filters.category) q.set('category', filters.category)
      if (filters.tags.length) filters.tags.forEach(t => q.append('tags', t))
      if (filters.archived) q.set('archived', 'true')

      const res = await getApi()<PaginatedResponse<Protocol>>(`/api/protocols?${q}`)
      protocols.value = res.items; total.value = res.total
      page.value = res.page; pages.value = res.pages
    } finally { loading.value = false }
  }

  async function fetchMeta() {
    loadingMeta.value = true
    try {
      const [cats, tags] = await Promise.all([
        getApi()<string[]>('/api/protocols/categories'),
        getApi()<string[]>('/api/protocols/tags'),
      ])
      categories.value = cats; availableTags.value = tags
    } finally { loadingMeta.value = false }
  }

  async function fetchProtocol(id: string): Promise<Protocol> {
    return await getApi()<Protocol>(`/api/protocols/${id}`)
  }

  // ── CRUD ─────────────────────────────────────────────────────────────────
  async function createProtocol(data: Partial<Protocol>): Promise<Protocol> {
    const proto = await getApi()<Protocol>('/api/protocols', { method: 'POST', body: data })
    protocols.value = [proto, ...protocols.value]; total.value++
    return proto
  }

  async function updateProtocol(id: string, data: Partial<Protocol>): Promise<Protocol> {
    const updated = await getApi()<Protocol>(`/api/protocols/${id}`, { method: 'PATCH', body: data })
    const idx = protocols.value.findIndex(p => p.id === id)
    if (idx !== -1) protocols.value[idx] = updated
    return updated
  }

  async function deleteProtocol(id: string): Promise<void> {
    await getApi()(`/api/protocols/${id}`, { method: 'DELETE' })
    protocols.value = protocols.value.filter(p => p.id !== id); total.value--
  }

  // ── Actions ──────────────────────────────────────────────────────────────
  async function toggleArchive(id: string): Promise<Protocol> {
    const updated = await getApi()<Protocol>(`/api/protocols/${id}/archive`, { method: 'POST' })
    // Remove from current list since view will change (archived toggle)
    protocols.value = protocols.value.filter(p => p.id !== id); total.value--
    return updated
  }

  async function duplicateProtocol(id: string): Promise<Protocol> {
    const copy = await getApi()<Protocol>(`/api/protocols/${id}/duplicate`, { method: 'POST' })
    protocols.value = [copy, ...protocols.value]; total.value++
    return copy
  }

  async function linkToExperiment(protocolId: string, experimentId: string): Promise<Protocol> {
    return await getApi()<Protocol>(`/api/protocols/${protocolId}/link`, {
      method: 'POST', body: { experiment_id: experimentId }
    })
  }

  async function importProtocols(items: Partial<Protocol>[]): Promise<{ imported: number; skipped: number; errors: string[] }> {
    const result = await getApi()<{ imported: number; skipped: number; errors: string[] }>(
      '/api/protocols/import', { method: 'POST', body: items }
    )
    if (result.imported > 0) await fetchProtocols(1)
    return result
  }

  // ── Tag helpers ──────────────────────────────────────────────────────────
  function toggleTagFilter(tag: string) {
    const idx = filters.tags.indexOf(tag)
    if (idx === -1) filters.tags.push(tag)
    else filters.tags.splice(idx, 1)
  }

  return {
    protocols, total, page, pages, loading, filters,
    categories, availableTags, loadingMeta,
    fetchProtocols, fetchMeta, fetchProtocol,
    createProtocol, updateProtocol, deleteProtocol,
    toggleArchive, duplicateProtocol, linkToExperiment, importProtocols,
    toggleTagFilter
  }
})
