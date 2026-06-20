<!-- ─────────────────────────────────────────────────────────────────────────────
  NotaBene — Experiments List Page
  Branch 6 — Project grid + experiment table with search, filters, status cycle
────────────────────────────────────────────────────────────────────────────── -->
<template>
  <div class="page">
    <!-- Project Grid -->
    <div class="section-header">
      <h2 class="section-title">Projets</h2>
      <button class="btn btn-outline btn-sm" @click="showProjectModal = true">+ Nouveau projet</button>
    </div>
    <div class="project-scroll">
      <div
        v-for="proj in store.projects"
        :key="proj.id"
        class="project-card"
        :class="{ active: activeProjectId === proj.id }"
        @click="filterByProject(proj.id)"
      >
        <div class="project-card-top">
          <span class="project-name">{{ proj.name }}</span>
          <span class="badge" :class="projectStatusBadge(proj.status)">{{ proj.status }}</span>
        </div>
        <div class="project-card-meta">
          <span>{{ proj.experiment_count }} expérience(s)</span>
          <button class="icon-btn" @click.stop="openProjectMenu(proj)" title="Menu">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <circle cx="12" cy="5" r="1.5"/><circle cx="12" cy="12" r="1.5"/><circle cx="12" cy="19" r="1.5"/>
            </svg>
          </button>
        </div>
      </div>
    </div>

    <!-- Search & Filters -->
    <div class="table-top" style="margin-top:24px">
      <h3>Expériences</h3>
      <div style="display:flex; gap:8px;">
        <div class="search-box">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="11" cy="11" r="8"/><path d="M21 21l-4.35-4.35"/>
          </svg>
          <input v-model="search" placeholder="Rechercher…" @input="debouncedSearch" />
        </div>
        <select v-model="statusFilter" class="filter-select" @change="doFilter">
          <option value="">Tous statuts</option>
          <option v-for="s in STATUSES" :key="s" :value="s">{{ s }}</option>
        </select>
        <button v-if="activeProjectId" class="btn btn-outline btn-sm" @click="clearProjectFilter">
          ✕ Projet
        </button>
      </div>
      <button class="btn btn-blue" @click="showCreateModal = true">
        + Nouvelle expérience
      </button>
    </div>

    <!-- Experiment Table -->
    <div class="table-card">
      <table>
        <thead>
          <tr>
            <th>Titre</th>
            <th>Type</th>
            <th>Projet</th>
            <th>Statut</th>
            <th>Progression</th>
            <th>Créé</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="store.experiments.length === 0 && !store.loading">
            <td colspan="7">
              <div class="empty">
                <h3>Aucune expérience</h3>
                <p>Créez votre première expérience avec le bouton ci-dessus.</p>
              </div>
            </td>
          </tr>
          <tr v-if="store.loading">
            <td colspan="7" style="text-align:center;padding:32px;color:var(--muted)">
              Chargement…
            </td>
          </tr>
          <tr
            v-for="exp in store.experiments"
            :key="exp.id"
            @click="goToDetail(exp.id)"
            style="cursor:pointer"
          >
            <td>
              <div class="exp-title">{{ exp.title }}</div>
              <div v-if="exp.tags?.length" class="exp-tags">
                <span v-for="tag in exp.tags" :key="tag" class="tag">{{ tag }}</span>
              </div>
            </td>
            <td><span class="badge badge-grey">{{ exp.type || '—' }}</span></td>
            <td>{{ exp.project_name || '—' }}</td>
            <td>
              <button
                class="badge status-clickable"
                :class="statusBadgeClass(exp.status)"
                @click.stop="cycleStatus(exp)"
              >
                {{ exp.status }}
              </button>
            </td>
            <td>
              <div class="progress-mini">
                <span>{{ completedSteps(exp) }}/{{ totalSteps(exp) }}</span>
                <div class="progress-bar">
                  <div class="progress-fill" :style="{ width: stepPercent(exp) + '%' }"></div>
                </div>
              </div>
            </td>
            <td>{{ formatDate(exp.created_at) }}</td>
            <td>
              <button class="icon-btn" @click.stop="confirmDelete(exp)" title="Supprimer">
                <svg viewBox="0 0 24 24" fill="none" stroke="var(--red)" stroke-width="2">
                  <path d="M3 6h18M19 6v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6m3 0V4a2 2 0 012-2h4a2 2 0 012 2v2"/>
                </svg>
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Pagination -->
    <div class="pagination" v-if="store.pages > 1">
      <button class="btn btn-outline btn-sm" :disabled="store.page <= 1" @click="goPage(store.page - 1)">← Précédent</button>
      <span style="color:var(--muted);font-size:12px">Page {{ store.page }} / {{ store.pages }}</span>
      <button class="btn btn-outline btn-sm" :disabled="store.page >= store.pages" @click="goPage(store.page + 1)">Suivant →</button>
    </div>

    <!-- Create Experiment Modal -->
    <ExpModal
      v-if="showCreateModal"
      @close="showCreateModal = false"
      @saved="onExperimentCreated"
    />

    <!-- Project Modal -->
    <div v-if="showProjectModal" class="modal-backdrop" @click.self="showProjectModal = false">
      <div class="modal">
        <h2>Nouveau projet</h2>
        <div class="form-group">
          <label>Nom</label>
          <input v-model="newProject.name" placeholder="Nom du projet" />
        </div>
        <div class="form-group">
          <label>Description</label>
          <textarea v-model="newProject.description" rows="3" placeholder="Description…"></textarea>
        </div>
        <div class="form-group">
          <label>Statut</label>
          <select v-model="newProject.status">
            <option value="Actif">Actif</option>
            <option value="En pause">En pause</option>
            <option value="Terminé">Terminé</option>
            <option value="Archivé">Archivé</option>
          </select>
        </div>
        <div class="modal-footer">
          <button class="btn btn-outline" @click="showProjectModal = false">Annuler</button>
          <button class="btn btn-blue" @click="doCreateProject">Créer</button>
        </div>
      </div>
    </div>

    <!-- Project context menu (rename/archive/delete) -->
    <div v-if="projectMenuTarget" class="modal-backdrop" @click.self="projectMenuTarget = null">
      <div class="modal" style="width:400px">
        <h2>{{ projectMenuTarget.name }}</h2>
        <div class="form-group">
          <label>Renommer</label>
          <input v-model="projectRename" :placeholder="projectMenuTarget.name" />
        </div>
        <div class="modal-footer">
          <button class="btn btn-outline btn-sm" @click="doRenameProject">Renommer</button>
          <button class="btn btn-outline btn-sm" @click="doArchiveProject">
            {{ projectMenuTarget.status === 'Archivé' ? 'Désarchiver' : 'Archiver' }}
          </button>
          <button class="btn btn-red btn-sm" @click="doDeleteProject">Supprimer</button>
          <button class="btn btn-outline btn-sm" @click="projectMenuTarget = null">Fermer</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { Experiment, Project } from '~/types'

definePageMeta({ middleware: 'auth' })

const store = useExperimentsStore()

const search = ref('')
const statusFilter = ref('')
const activeProjectId = ref<string | null>(null)
const showCreateModal = ref(false)
const showProjectModal = ref(false)

// Project modal state
const newProject = ref({ name: '', description: '', status: 'Actif' })

// Context menu
const projectMenuTarget = ref<Project | null>(null)
const projectRename = ref('')

// Status constants
const STATUSES = ['Planifiée', 'En cours', 'Terminée', 'Suspendue']
const STATUS_CYCLE: Record<string, string> = {
  'Planifiée': 'En cours',
  'En cours': 'Terminée',
  'Terminée': 'Suspendue',
  'Suspendue': 'Planifiée',
}

// ── Lifecycle ────────────────────────────────────────────────────────────────
onMounted(async () => {
  await store.fetchProjects()
  await store.fetchExperiments()
})

// ── Search ───────────────────────────────────────────────────────────────────
let searchTimeout: ReturnType<typeof setTimeout> | null = null
function debouncedSearch() {
  if (searchTimeout) clearTimeout(searchTimeout)
  searchTimeout = setTimeout(doFilter, 300)
}

async function doFilter() {
  await store.fetchExperiments({
    search: search.value || undefined,
    status: statusFilter.value || undefined,
    project_id: activeProjectId.value || undefined,
  })
}

// ── Project filter ───────────────────────────────────────────────────────────
function filterByProject(projectId: string) {
  activeProjectId.value = projectId === activeProjectId.value ? null : projectId
  doFilter()
}

function clearProjectFilter() {
  activeProjectId.value = null
  doFilter()
}

// ── Project actions ──────────────────────────────────────────────────────────
async function doCreateProject() {
  await store.createProject({
    name: newProject.value.name,
    description: newProject.value.description,
    status: newProject.value.status,
    tags: [],
  })
  showProjectModal.value = false
  newProject.value = { name: '', description: '', status: 'Actif' }
}

function openProjectMenu(proj: Project) {
  projectMenuTarget.value = proj
  projectRename.value = proj.name
}

async function doRenameProject() {
  if (!projectMenuTarget.value || !projectRename.value) return
  await store.updateProject(projectMenuTarget.value.id, { name: projectRename.value })
  projectMenuTarget.value = null
}

async function doArchiveProject() {
  if (!projectMenuTarget.value) return
  const newStatus = projectMenuTarget.value.status === 'Archivé' ? 'Actif' : 'Archivé'
  await store.updateProject(projectMenuTarget.value.id, { status: newStatus })
  projectMenuTarget.value = null
}

async function doDeleteProject() {
  if (!projectMenuTarget.value) return
  if (!confirm(`Supprimer le projet "${projectMenuTarget.value.name}" ?`)) return
  await store.deleteProject(projectMenuTarget.value.id)
  projectMenuTarget.value = null
  await doFilter()
}

// ── Experiment list actions ──────────────────────────────────────────────────
function goToDetail(id: string) {
  navigateTo(`/experiments/${id}`)
}

async function onExperimentCreated() {
  showCreateModal.value = false
  await store.fetchExperiments({
    search: search.value || undefined,
    status: statusFilter.value || undefined,
    project_id: activeProjectId.value || undefined,
  })
}

async function cycleStatus(exp: Experiment) {
  const next = STATUS_CYCLE[exp.status] || 'Planifiée'
  await store.changeStatus(exp.id, next)
}

async function confirmDelete(exp: Experiment) {
  if (!confirm(`Supprimer "${exp.title}" ?`)) return
  await store.deleteExperiment(exp.id)
}

function goPage(p: number) {
  store.fetchExperiments({
    page: p,
    search: search.value || undefined,
    status: statusFilter.value || undefined,
    project_id: activeProjectId.value || undefined,
  })
}

// ── Display helpers ──────────────────────────────────────────────────────────
function projectStatusBadge(status: string) {
  const m: Record<string, string> = {
    'Actif': 'badge-green', 'En pause': 'badge-orange',
    'Terminé': 'badge-blue', 'Archivé': 'badge-grey',
  }
  return m[status] || 'badge-grey'
}

function statusBadgeClass(status: string) {
  const m: Record<string, string> = {
    'Planifiée': 'badge-grey', 'En cours': 'badge-blue',
    'Terminée': 'badge-green', 'Suspendue': 'badge-orange',
  }
  return m[status] || 'badge-grey'
}

function completedSteps(exp: Experiment) {
  return exp.steps?.filter(s => s.completed).length || 0
}

function totalSteps(exp: Experiment) {
  return exp.steps?.length || 0
}

function stepPercent(exp: Experiment) {
  if (!exp.steps?.length) return 0
  return Math.round((completedSteps(exp) / exp.steps.length) * 100)
}

function formatDate(dateStr: string | undefined) {
  if (!dateStr) return '—'
  return new Date(dateStr).toLocaleDateString('fr-FR')
}
</script>

<style scoped>
.section-header {
  display: flex; align-items: center; justify-content: space-between;
  margin-bottom: 12px;
}
.section-title {
  font-size: 16px; font-weight: 700; color: var(--cyan);
}
.project-scroll {
  display: flex; gap: 12px; overflow-x: auto; padding: 4px 0;
}
.project-card {
  min-width: 180px; padding: 14px;
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 12px; cursor: pointer; transition: .15s;
  flex-shrink: 0;
}
.project-card:hover { border-color: var(--border2); box-shadow: 0 0 12px rgba(0,212,255,.08); }
.project-card.active { border-color: var(--cyan); background: var(--cyan-dim); }
.project-card-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
.project-name { font-weight: 700; font-size: 13px; color: #fff; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 120px; }
.project-card-meta { display: flex; justify-content: space-between; align-items: center; font-size: 11px; color: var(--muted); }
.exp-title { font-weight: 600; color: #fff; }
.exp-tags { display: flex; gap: 4px; margin-top: 4px; flex-wrap: wrap; }
.progress-mini { display: flex; align-items: center; gap: 8px; font-size: 11px; color: var(--muted); }
.status-clickable { cursor: pointer; border: none; font-family: inherit; }
.filter-select {
  background: rgba(0,0,0,.3); border: 1.5px solid var(--border); border-radius: 8px;
  color: var(--text); padding: 6px 10px; font-size: 12px;
}
.pagination {
  display: flex; align-items: center; justify-content: center; gap: 16px;
  padding: 20px 0;
}
</style>
