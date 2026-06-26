import { defineStore } from 'pinia'
import type { Animal, PaginatedResponse } from '~/types'

export interface Mating {
  id: string; team_id: string; male: string; female: string
  male_animal_id: string | null; female_animal_id: string | null
  cage: string | null; start_date: string | null; status: string
  notes: string | null; history: any[]; created_by: string | null; created_at: string; updated_at: string
}

export interface Litter {
  id: string; team_id: string; mating_id: string | null
  dob: string | null; dob_approx: boolean; count: number; cage: string | null
  species: string | null; lineage: string | null; colony: string | null; generation: string | null
  notes: string | null; created_by: string | null; created_at: string
  animals?: Animal[]
}

export interface Cohort {
  id: string; team_id: string; name: string; project: string | null; type: string | null
  goal: string | null; sex_criteria: string | null; geno_criteria: string | null
  status: string; history: any[]; created_by: string | null; created_at: string; updated_at: string
  animals?: Animal[]; animal_count?: number
}

export interface AnimalStats {
  total: number; vivants: number; euthanasies: number; decedes: number; transferes: number
  en_experience: number; a_sevrer: number; a_genotyper: number; notes_critiques_actives: number
  active_matings: number; active_cohorts: number
  by_status: Record<string, number>; by_tracking: Record<string, number>
  by_lineage: Record<string, number>; by_usage: Record<string, number>; by_species: Record<string, number>
}

export const useAnimalsStore = defineStore('animals', () => {
  const animals = ref<Animal[]>([])
  const total = ref(0); const page = ref(1); const pages = ref(1); const loading = ref(false)
  const filters = reactive({ search: '', species: '', status: '', tracking_status: '', showArchived: false })

  const matings = ref<Mating[]>([])
  const matingTotal = ref(0); const matingPage = ref(1); const matingPages = ref(1); const loadingMatings = ref(false)

  const litters = ref<Litter[]>([])
  const litterTotal = ref(0); const litterPage = ref(1); const litterPages = ref(1); const loadingLitters = ref(false)

  const cohorts = ref<Cohort[]>([])
  const cohortTotal = ref(0); const cohortPage = ref(1); const cohortPages = ref(1); const loadingCohorts = ref(false)

  const stats = ref<AnimalStats | null>(null); const loadingStats = ref(false)
  const activeAnimal = ref<Animal | null>(null)

  function getApi() { const { $api } = useNuxtApp(); return $api as ReturnType<typeof $fetch.create> }

  // ── Animals ────────────────────────────────────────────────────────────────
  async function fetchAnimals(p = 1, limit = 50) {
    loading.value = true
    try {
      const q = new URLSearchParams({ page: String(p), limit: String(limit) })
      if (filters.search) q.set('search', filters.search)
      if (filters.species) q.set('species', filters.species)
      if (filters.status) q.set('status', filters.status)
      if (filters.tracking_status) q.set('tracking_status', filters.tracking_status)
      if (filters.showArchived) q.set('show_archived', 'true')
      const res = await getApi()<PaginatedResponse<Animal>>(`/api/animals?${q}`)
      animals.value = res.items; total.value = res.total; page.value = res.page; pages.value = res.pages
    } finally { loading.value = false }
  }

  async function fetchAnimal(id: string) {
    activeAnimal.value = await getApi()<Animal>(`/api/animals/${id}`)
    return activeAnimal.value
  }

  async function createAnimal(data: Partial<Animal>) {
    const a = await getApi()<Animal>('/api/animals', { method: 'POST', body: data })
    animals.value = [a, ...animals.value]; total.value++; return a
  }

  async function updateAnimal(id: string, data: Partial<Animal>) {
    const updated = await getApi()<Animal>(`/api/animals/${id}`, { method: 'PATCH', body: data })
    const idx = animals.value.findIndex(a => a.id === id)
    if (idx !== -1) animals.value[idx] = updated
    if (activeAnimal.value?.id === id) activeAnimal.value = updated
    return updated
  }

  async function deleteAnimal(id: string) {
    await getApi()(`/api/animals/${id}`, { method: 'DELETE' })
    animals.value = animals.value.filter(a => a.id !== id); total.value--
  }

  async function weanAnimal(id: string) {
    const updated = await getApi()<Animal>(`/api/animals/${id}/weaning`, { method: 'POST' })
    const idx = animals.value.findIndex(a => a.id === id)
    if (idx !== -1) animals.value[idx] = updated
    if (activeAnimal.value?.id === id) activeAnimal.value = updated
    return updated
  }

  async function addAnimalNote(id: string, text: string, level: string) {
    const updated = await getApi()<Animal>(`/api/animals/${id}/notes`, { method: 'POST', body: { text, level } })
    if (activeAnimal.value?.id === id) activeAnimal.value = updated
    return updated
  }

  async function resolveAnimalNote(id: string, time: string) {
    const updated = await getApi()<Animal>(`/api/animals/${id}/notes/${encodeURIComponent(time)}/resolve`, { method: 'POST' })
    if (activeAnimal.value?.id === id) activeAnimal.value = updated
    return updated
  }

  async function importAnimals(rows: any[]) {
    return await getApi()<{ imported: number; errors: string[] }>('/api/animals/import', { method: 'POST', body: rows })
  }

  async function fetchStats() {
    loadingStats.value = true
    try { stats.value = await getApi()<AnimalStats>('/api/animals/stats') }
    finally { loadingStats.value = false }
  }

  // ── Matings ────────────────────────────────────────────────────────────────
  async function fetchMatings(p = 1, statusFilter?: string) {
    loadingMatings.value = true
    try {
      const q = new URLSearchParams({ page: String(p), limit: '20' })
      if (statusFilter) q.set('status', statusFilter)
      const res = await getApi()<PaginatedResponse<Mating>>(`/api/matings?${q}`)
      matings.value = res.items; matingTotal.value = res.total
      matingPage.value = res.page; matingPages.value = res.pages
    } finally { loadingMatings.value = false }
  }

  async function createMating(data: Partial<Mating>) {
    const m = await getApi()<Mating>('/api/matings', { method: 'POST', body: data })
    matings.value = [m, ...matings.value]; return m
  }

  async function updateMating(id: string, data: Partial<Mating>) {
    const updated = await getApi()<Mating>(`/api/matings/${id}`, { method: 'PATCH', body: data })
    const idx = matings.value.findIndex(m => m.id === id)
    if (idx !== -1) matings.value[idx] = updated; return updated
  }

  async function deleteMating(id: string) {
    await getApi()(`/api/matings/${id}`, { method: 'DELETE' })
    matings.value = matings.value.filter(m => m.id !== id)
  }

  // ── Litters ────────────────────────────────────────────────────────────────
  async function fetchLitters(p = 1) {
    loadingLitters.value = true
    try {
      const res = await getApi()<PaginatedResponse<Litter>>(`/api/litters?page=${p}&limit=20`)
      litters.value = res.items; litterTotal.value = res.total
      litterPage.value = res.page; litterPages.value = res.pages
    } finally { loadingLitters.value = false }
  }

  async function createLitter(data: Partial<Litter>) {
    const l = await getApi()<Litter>('/api/litters', { method: 'POST', body: data })
    litters.value = [l, ...litters.value]; return l
  }

  async function updateLitter(id: string, data: Partial<Litter>) {
    const updated = await getApi()<Litter>(`/api/litters/${id}`, { method: 'PATCH', body: data })
    const idx = litters.value.findIndex(l => l.id === id)
    if (idx !== -1) litters.value[idx] = updated; return updated
  }

  async function deleteLitter(id: string) {
    await getApi()(`/api/litters/${id}`, { method: 'DELETE' })
    litters.value = litters.value.filter(l => l.id !== id)
  }

  async function fetchLitter(id: string) {
    return await getApi()<Litter>(`/api/litters/${id}`)
  }

  // ── Cohorts ────────────────────────────────────────────────────────────────
  async function fetchCohorts(p = 1, statusFilter?: string) {
    loadingCohorts.value = true
    try {
      const q = new URLSearchParams({ page: String(p), limit: '20' })
      if (statusFilter) q.set('status', statusFilter)
      const res = await getApi()<PaginatedResponse<Cohort>>(`/api/cohorts?${q}`)
      cohorts.value = res.items; cohortTotal.value = res.total
      cohortPage.value = res.page; cohortPages.value = res.pages
    } finally { loadingCohorts.value = false }
  }

  async function createCohort(data: Partial<Cohort>) {
    const c = await getApi()<Cohort>('/api/cohorts', { method: 'POST', body: data })
    cohorts.value = [c, ...cohorts.value]; return c
  }

  async function updateCohort(id: string, data: Partial<Cohort>) {
    const updated = await getApi()<Cohort>(`/api/cohorts/${id}`, { method: 'PATCH', body: data })
    const idx = cohorts.value.findIndex(c => c.id === id)
    if (idx !== -1) cohorts.value[idx] = updated; return updated
  }

  async function deleteCohort(id: string) {
    await getApi()(`/api/cohorts/${id}`, { method: 'DELETE' })
    cohorts.value = cohorts.value.filter(c => c.id !== id)
  }

  async function fetchCohort(id: string) {
    return await getApi()<Cohort>(`/api/cohorts/${id}`)
  }

  async function addAnimalsToCohort(cohortId: string, animalIds: string[]) {
    return await getApi()<Cohort>(`/api/cohorts/${cohortId}/animals`, { method: 'POST', body: { animal_ids: animalIds } })
  }

  async function removeAnimalFromCohort(cohortId: string, animalId: string) {
    await getApi()(`/api/cohorts/${cohortId}/animals/${animalId}`, { method: 'DELETE' })
  }

  // ── Animal Comments ────────────────────────────────────────────────────────
  async function fetchAnimalComments(animalId: string) {
    return await getApi()<Array<{
      id: string; animal_id: string; text: string
      created_by: string | null; created_at: string; read_by: string[]
    }>>(`/api/animals/${animalId}/comments`)
  }

  async function addAnimalComment(animalId: string, text: string) {
    return await getApi()<{
      id: string; animal_id: string; text: string
      created_by: string | null; created_at: string; read_by: string[]
    }>(`/api/animals/${animalId}/comments`, { method: 'POST', body: { text } })
  }

  async function deleteAnimalComment(animalId: string, commentId: string) {
    await getApi()(`/api/animals/${animalId}/comments/${commentId}`, { method: 'DELETE' })
  }

  function isWeaningOverdue(a: Animal): boolean {
    if (!a.birth_date || a.status !== 'Vivant') return false
    if (['Sevre', 'Disponible', 'Suivi termine'].includes(a.tracking_status)) return false
    const days = Math.floor((Date.now() - new Date(a.birth_date).getTime()) / 86400000)
    return days >= 21
  }

  return {
    animals, total, page, pages, loading, filters, activeAnimal,
    matings, matingTotal, matingPage, matingPages, loadingMatings,
    litters, litterTotal, litterPage, litterPages, loadingLitters,
    cohorts, cohortTotal, cohortPage, cohortPages, loadingCohorts,
    stats, loadingStats,
    fetchAnimals, fetchAnimal, createAnimal, updateAnimal, deleteAnimal,
    weanAnimal, addAnimalNote, resolveAnimalNote, importAnimals, fetchStats,
    fetchMatings, createMating, updateMating, deleteMating,
    fetchLitters, createLitter, updateLitter, deleteLitter, fetchLitter,
    fetchCohorts, createCohort, updateCohort, deleteCohort, fetchCohort,
    addAnimalsToCohort, removeAnimalFromCohort, isWeaningOverdue,
    fetchAnimalComments, addAnimalComment, deleteAnimalComment,
  }
})
