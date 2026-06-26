<!-- ─────────────────────────────────────────────────────────────────────────────
  NotaBene — Experiments List Page
  Ola 3 (7A) — Project grid Google Drive style + drag & drop
────────────────────────────────────────────────────────────────────────────── -->
<template>
  <div class="page">
    <!-- Project Grid header -->
    <div class="section-header">
      <h2 class="section-title">{{ t('exp_projects_title') }}</h2>
      <button class="btn btn-outline btn-sm" @click="showProjectModal = true">{{ t('exp_new_project_btn') }}</button>
    </div>

    <!-- Active project bar (replaces grid when a project is selected) -->
    <div v-if="activeProjectId !== null" class="active-project-bar">
      <button class="btn btn-outline btn-sm" @click="clearProjectFilter">
        {{ t('proj_back_btn') }}
      </button>
      <span class="active-project-name">
        {{ activeProjectId === 'unclassified' ? t('proj_unclassified') : store.projects.find(p => p.id === activeProjectId)?.name }}
      </span>
    </div>

    <!-- Project Grid — Google Drive style -->
    <div v-else class="project-grid">
      <!-- Sin clasificar — virtual card -->
      <div
        class="project-card project-card--unclassified"
        :class="{ active: activeProjectId === 'unclassified', 'drag-over': dragOverProject === 'unclassified' }"
        @click="filterByProject('unclassified')"
        @dragover.prevent="onProjectDragOver($event, 'unclassified')"
        @dragleave="onProjectDragLeave"
        @drop.prevent="onProjectDrop($event, null)"
      >
        <div class="pc-header">
          <span class="pc-name">{{ t('proj_unclassified') }}</span>
        </div>
        <div class="pc-meta">
          <span class="pc-count">{{ t('exp_exp_count', { count: unclassifiedCount }) }}</span>
        </div>
      </div>

      <!-- Real projects -->
      <div
        v-for="proj in store.projects"
        :key="proj.id"
        class="project-card"
        :class="[`project-card--${projectStatusClass(proj.status)}`, { active: activeProjectId === proj.id, 'drag-over': dragOverProject === proj.id }]"
        @click="filterByProject(proj.id)"
        @dragover.prevent="onProjectDragOver($event, proj.id)"
        @dragleave="onProjectDragLeave"
        @drop.prevent="onProjectDrop($event, proj.id)"
      >
        <div class="pc-header">
          <span class="pc-name">{{ proj.name }}</span>
          <button class="icon-btn pc-menu-btn" @click.stop="openProjectMenu(proj)" :title="t('general_edit')">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16">
              <circle cx="12" cy="5" r="1.5"/><circle cx="12" cy="12" r="1.5"/><circle cx="12" cy="19" r="1.5"/>
            </svg>
          </button>
        </div>
        <p v-if="proj.description" class="pc-desc">{{ proj.description }}</p>
        <div v-if="proj.tags?.length" class="pc-tags">
          <span v-for="tag in proj.tags.slice(0,3)" :key="tag" class="tag tag-sm">{{ tag }}</span>
        </div>
        <div class="pc-footer">
          <span class="badge" :class="projectStatusBadge(proj.status)">{{ projectStatusLabel(proj.status) }}</span>
          <span class="pc-count">{{ t('exp_exp_count', { count: proj.experiment_count ?? 0 }) }}</span>
        </div>
      </div>
    </div>

    <!-- Search & Filters -->
    <div class="table-top" style="margin-top:24px">
      <h3>{{ t('exp_experiments_section') }}</h3>
      <div style="display:flex; gap:8px;">
        <div class="search-box">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="11" cy="11" r="8"/><path d="M21 21l-4.35-4.35"/>
          </svg>
          <input v-model="search" :placeholder="t('exp_search_ph')" @input="debouncedSearch" />
        </div>
        <select v-model="statusFilter" class="filter-select" @change="doFilter">
          <option value="">{{ t('exp_all_statuses') }}</option>
          <option v-for="s in STATUS_OPTIONS" :key="s.value" :value="s.value">{{ s.label }}</option>
        </select>
        <button v-if="activeProjectId" class="btn btn-outline btn-sm" @click="clearProjectFilter">
          {{ t('exp_clear_project_filter') }}
        </button>
      </div>
      <button class="btn btn-blue" @click="showCreateModal = true">
        {{ t('exp_new_exp_btn') }}
      </button>
    </div>

    <!-- Experiment Table -->
    <div class="table-card">
      <!-- Desktop: tabla estándar -->
      <div class="desktop-table">
        <table>
          <thead>
            <tr>
              <th>{{ t('exp_col_title') }}</th>
              <th>{{ t('exp_col_type') }}</th>
              <th>{{ t('exp_projects_title') }}</th>
              <th>{{ t('exp_col_status') }}</th>
              <th>{{ t('exp_col_progress') }}</th>
              <th>{{ t('exp_col_created') }}</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="filteredExperiments.length === 0 && !store.loading">
              <td colspan="7">
                <div class="empty">
                  <h3>{{ t('exp_empty_title') }}</h3>
                  <p>{{ t('exp_empty_desc') }}</p>
                </div>
              </td>
            </tr>
            <tr v-if="store.loading">
              <td colspan="7" style="text-align:center;padding:32px;color:var(--muted)">
                {{ t('general_loading') }}
              </td>
            </tr>
            <tr
              v-for="exp in filteredExperiments"
              :key="exp.id"
              @click="goToDetail(exp.id)"
              style="cursor:pointer"
              draggable="true"
              @dragstart="onExpDragStart($event, exp)"
              @dragend="onExpDragEnd"
            >
              <td>
                <div class="exp-title">
                  {{ exp.title }}
                  <span v-if="hasUnreadComments(exp)" class="unread-comments-badge" :title="t('exp_new_comment_badge')">💬</span>
                </div>
                <div v-if="exp.tags?.length" class="exp-tags">
                  <span v-for="tag in exp.tags" :key="tag" class="tag">{{ tag }}</span>
                </div>
              </td>
              <td><span class="badge badge-grey">{{ exp.type || '—' }}</span></td>
              <td>{{ exp.project_name || '—' }}</td>
              <td>
                <button class="badge status-clickable" :class="statusBadgeClass(exp.status)" @click.stop="cycleStatus(exp)">
                  {{ statusLabel(exp.status) }}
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
                <button class="icon-btn" @click.stop="confirmDelete(exp)" :title="t('general_delete')">
                  <svg viewBox="0 0 24 24" fill="none" stroke="var(--red)" stroke-width="2">
                    <path d="M3 6h18M19 6v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6m3 0V4a2 2 0 012-2h4a2 2 0 012 2v2"/>
                  </svg>
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Mobile: cards -->
      <div class="mobile-cards">
        <div v-if="store.loading" class="mobile-state">{{ t('general_loading') }}</div>
        <div v-else-if="filteredExperiments.length === 0" class="mobile-state">
          <div style="font-size:20px;margin-bottom:8px">🧪</div>
          <strong>{{ t('exp_empty_title') }}</strong>
          <p>{{ t('exp_empty_desc') }}</p>
        </div>
        <div
          v-for="exp in filteredExperiments"
          :key="exp.id"
          class="exp-mcard"
          @click="goToDetail(exp.id)"
          @touchstart="onExpTouchStart($event, exp)"
          @touchend="onExpTouchEnd"
          @touchmove="onExpTouchMove"
        >
          <div class="emc-top">
            <div class="emc-title-wrap">
              <span class="emc-title">{{ exp.title }}</span>
              <div v-if="exp.tags?.length" class="emc-tags">
                <span v-for="tag in exp.tags" :key="tag" class="tag">{{ tag }}</span>
              </div>
            </div>
            <button class="badge status-clickable" :class="statusBadgeClass(exp.status)" @click.stop="cycleStatus(exp)">
              {{ statusLabel(exp.status) }}
            </button>
          </div>
          <div class="emc-meta">
            <span class="badge badge-grey">{{ exp.type || '—' }}</span>
            <span v-if="exp.project_name" class="emc-project">{{ exp.project_name }}</span>
            <span class="emc-date">{{ formatDate(exp.created_at) }}</span>
          </div>
          <div class="emc-footer">
            <div class="progress-mini emc-progress">
              <span>{{ completedSteps(exp) }}/{{ totalSteps(exp) }}</span>
              <div class="progress-bar">
                <div class="progress-fill" :style="{ width: stepPercent(exp) + '%' }"></div>
              </div>
            </div>
            <button class="icon-btn" @click.stop="confirmDelete(exp)" :title="t('general_delete')">
              <svg viewBox="0 0 24 24" fill="none" stroke="var(--red)" stroke-width="2">
                <path d="M3 6h18M19 6v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6m3 0V4a2 2 0 012-2h4a2 2 0 012 2v2"/>
              </svg>
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- Pagination -->
    <div v-if="store.pages > 1" class="pagination">
      <button class="btn btn-outline btn-sm" :disabled="store.page <= 1" @click="goPage(store.page - 1)">{{ t('exp_prev_btn') }}</button>
      <span style="color:var(--muted);font-size:12px">{{ t('exp_page_info', { page: store.page, pages: store.pages }) }}</span>
      <button class="btn btn-outline btn-sm" :disabled="store.page >= store.pages" @click="goPage(store.page + 1)">{{ t('exp_next_btn') }}</button>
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
        <h2>{{ t('proj_modal_title') }}</h2>
        <div class="form-group">
          <label>{{ t('proj_name_label') }}</label>
          <input v-model="newProject.name" :placeholder="t('proj_name_ph')" />
        </div>
        <div class="form-group">
          <label>{{ t('exp_form_desc_label') }}</label>
          <textarea v-model="newProject.description" rows="3" :placeholder="t('proj_desc_ph')"></textarea>
        </div>
        <div class="form-group">
          <label>{{ t('exp_form_status_label') }}</label>
          <select v-model="newProject.status">
            <option value="Actif">{{ t('proj_status_active') }}</option>
            <option value="En pause">{{ t('proj_status_paused') }}</option>
            <option value="Terminé">{{ t('proj_status_done') }}</option>
            <option value="Archivé">{{ t('proj_status_archived') }}</option>
          </select>
        </div>
        <div class="modal-footer">
          <button class="btn btn-outline" :disabled="creatingProject" @click="showProjectModal = false">{{ t('general_cancel') }}</button>
          <button class="btn btn-blue" :disabled="creatingProject" @click="doCreateProject">
            <span v-if="creatingProject" class="btn-spinner" style="display:inline-block;width:11px;height:11px;border:2px solid currentColor;border-top-color:transparent;border-radius:50%;animation:btn-spin .6s linear infinite;margin-right:5px;vertical-align:middle" />
            {{ creatingProject ? t('proj_creating') : t('general_create') }}
          </button>
        </div>
      </div>
    </div>

    <!-- Project context menu (rename/archive/delete) -->
    <div v-if="projectMenuTarget" class="modal-backdrop" @click.self="projectMenuTarget = null">
      <div class="modal" style="width:400px">
        <h2>{{ projectMenuTarget.name }}</h2>
        <div class="form-group">
          <label>{{ t('proj_rename_label') }}</label>
          <input v-model="projectRename" :placeholder="projectMenuTarget.name" />
        </div>
        <div class="modal-footer">
          <button class="btn btn-outline btn-sm" @click="doRenameProject">{{ t('proj_rename_btn') }}</button>
          <button class="btn btn-outline btn-sm" @click="doArchiveProject">
            {{ projectMenuTarget.status === 'Archivé' ? t('proj_unarchive_btn') : t('proj_archive_btn') }}
          </button>
          <button class="btn btn-red btn-sm" @click="doDeleteProject">{{ t('general_delete') }}</button>
          <button class="btn btn-outline btn-sm" @click="projectMenuTarget = null">{{ t('general_close') }}</button>
        </div>
      </div>
    </div>

    <!-- Mobile: Move to project menu -->
    <Teleport to="body">
      <div v-if="mobileMenuExp" class="mobile-ctx-overlay" @click.self="mobileMenuExp = null">
        <div class="mobile-ctx-menu">
          <div class="mobile-ctx-title">{{ t('proj_move_to') }}</div>
          <button class="mobile-ctx-item" @click="doMoveExperiment(mobileMenuExp, null)">
            {{ t('proj_unclassified') }}
          </button>
          <button
            v-for="proj in store.projects"
            :key="proj.id"
            class="mobile-ctx-item"
            @click="doMoveExperiment(mobileMenuExp, proj.id)"
          >
            {{ proj.name }}
          </button>
          <button class="mobile-ctx-item mobile-ctx-cancel" @click="mobileMenuExp = null">
            {{ t('general_cancel') }}
          </button>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<script setup lang="ts">
import type { Experiment, Project } from '~/types'

definePageMeta({})

const { t } = useI18n()
const { fmtDate } = useI18nDate()
const store = useExperimentsStore()
const authStore = useAuthStore()

useHead({ title: () => `${t('nav_experiments')} — NotaBene` })

function hasUnreadComments(exp: Experiment): boolean {
  if (!exp.comments?.length) return false
  const uid = authStore.user?.id
  if (!uid) return false
  return exp.comments.some(c => c.uid !== uid && !c.read_by?.includes(uid))
}
const toast = useToast()
const { confirm: confirmDialog } = useConfirm()

const search = ref('')
const statusFilter = ref('')
const activeProjectId = ref<string | null>(null)
const showCreateModal = ref(false)
const showProjectModal = ref(false)

const newProject = ref({ name: '', description: '', status: 'Actif' })
const creatingProject = ref(false)

const projectMenuTarget = ref<Project | null>(null)
const projectRename = ref('')

// ─── DnD + Mobile menu state ───────────────────────────────────────────────
const draggedExpId = ref<string | null>(null)
const dragOverProject = ref<string | null>(null)
const mobileMenuExp = ref<any>(null)
let mobileLongPressTimer: ReturnType<typeof setTimeout> | null = null

// API values stay in French; labels are translated
const STATUS_OPTIONS = computed(() => [
  { value: 'Planifiée', label: t('status_planned') },
  { value: 'En cours',  label: t('status_in_progress') },
  { value: 'Terminée',  label: t('status_completed') },
  { value: 'Suspendue', label: t('status_suspended') },
])

const STATUS_CYCLE: Record<string, string> = {
  'Planifiée': 'En cours',
  'En cours': 'Terminée',
  'Terminée': 'Suspendue',
  'Suspendue': 'Planifiée',
}

// Computed: experiments sin proyecto asignado
const unclassifiedCount = computed(() =>
  store.experiments.filter(e => !e.project_id).length
)

// Computed: filtered list (client-side for 'unclassified')
const filteredExperiments = computed(() => {
  if (activeProjectId.value === 'unclassified') {
    return store.experiments.filter(e => !e.project_id)
  }
  return store.experiments
})

// Returns project_id suitable for API (undefined when 'unclassified')
function apiProjectId(): string | undefined {
  if (!activeProjectId.value || activeProjectId.value === 'unclassified') return undefined
  return activeProjectId.value
}

onMounted(async () => {
  await store.fetchProjects()
  await store.fetchExperiments()
})

let searchTimeout: ReturnType<typeof setTimeout> | null = null
function debouncedSearch() {
  if (searchTimeout) clearTimeout(searchTimeout)
  searchTimeout = setTimeout(doFilter, 300)
}

async function doFilter() {
  await store.fetchExperiments({
    search: search.value || undefined,
    status: statusFilter.value || undefined,
    project_id: apiProjectId(),
  })
}

function filterByProject(projectId: string) {
  if (projectId === activeProjectId.value) {
    activeProjectId.value = null
  } else {
    activeProjectId.value = projectId
  }
  doFilter()
}

function clearProjectFilter() {
  activeProjectId.value = null
  doFilter()
}

// ─── DnD ──────────────────────────────────────────────────────────────────
function onExpDragStart(e: DragEvent, exp: any) {
  draggedExpId.value = exp.id
  if (e.dataTransfer) {
    e.dataTransfer.effectAllowed = 'move'
    e.dataTransfer.setData('text/plain', exp.id)
  }
}

function onExpDragEnd() {
  draggedExpId.value = null
  dragOverProject.value = null
}

function onProjectDragOver(e: DragEvent, projectId: string) {
  dragOverProject.value = projectId
}

function onProjectDragLeave() {
  dragOverProject.value = null
}

async function onProjectDrop(e: DragEvent, projectId: string | null) {
  dragOverProject.value = null
  const expId = draggedExpId.value || e.dataTransfer?.getData('text/plain')
  if (!expId) return
  draggedExpId.value = null
  await doMoveExperiment(expId, projectId)
}

async function doMoveExperiment(expIdOrExp: string | any, projectId: string | null) {
  const expId = typeof expIdOrExp === 'string' ? expIdOrExp : expIdOrExp.id
  mobileMenuExp.value = null
  try {
    await store.moveExperiment(expId, projectId)
    toast.success(t('proj_moved'))
    await doFilter()
  } catch (err: any) {
    toast.error(err?.data?.detail || t('general_error'))
  }
}

// ─── Mobile long press ─────────────────────────────────────────────────────
function onExpTouchStart(e: TouchEvent, exp: any) {
  mobileLongPressTimer = setTimeout(() => {
    mobileMenuExp.value = exp
  }, 500)
}

function onExpTouchEnd() {
  if (mobileLongPressTimer) {
    clearTimeout(mobileLongPressTimer)
    mobileLongPressTimer = null
  }
}

function onExpTouchMove() {
  if (mobileLongPressTimer) {
    clearTimeout(mobileLongPressTimer)
    mobileLongPressTimer = null
  }
}

async function doCreateProject() {
  if (!newProject.value.name.trim()) return
  creatingProject.value = true
  try {
    await store.createProject({
      name: newProject.value.name,
      description: newProject.value.description,
      status: newProject.value.status,
      tags: [],
    })
    showProjectModal.value = false
    newProject.value = { name: '', description: '', status: 'Actif' }
    toast.success(t('proj_created'))
  } catch (err: any) {
    toast.error(err?.data?.detail || t('proj_create_error'))
  } finally {
    creatingProject.value = false
  }
}

function openProjectMenu(proj: Project) {
  projectMenuTarget.value = proj
  projectRename.value = proj.name
}

async function doRenameProject() {
  if (!projectMenuTarget.value || !projectRename.value) return
  try {
    await store.updateProject(projectMenuTarget.value.id, { name: projectRename.value })
    toast.success(t('proj_renamed'))
    projectMenuTarget.value = null
  } catch (err: any) {
    toast.error(err?.data?.detail || t('proj_rename_error'))
  }
}

async function doArchiveProject() {
  if (!projectMenuTarget.value) return
  const newStatus = projectMenuTarget.value.status === 'Archivé' ? 'Actif' : 'Archivé'
  try {
    await store.updateProject(projectMenuTarget.value.id, { status: newStatus })
    toast.success(newStatus === 'Archivé' ? t('proj_archived') : t('proj_unarchived'))
    projectMenuTarget.value = null
  } catch (err: any) {
    toast.error(err?.data?.detail || t('proj_archive_error'))
  }
}

async function doDeleteProject() {
  if (!projectMenuTarget.value) return
  const ok = await confirmDialog({
    title: t('proj_delete_title'),
    message: t('proj_delete_msg', { name: projectMenuTarget.value.name }),
    confirmLabel: t('general_delete'),
    cancelLabel: t('general_cancel'),
    variant: 'danger',
  })
  if (!ok) return
  try {
    await store.deleteProject(projectMenuTarget.value.id)
    toast.success(t('proj_deleted'))
    projectMenuTarget.value = null
    await doFilter()
  } catch (err: any) {
    toast.error(err?.data?.detail || t('proj_delete_error'))
  }
}

function goToDetail(id: string) {
  navigateTo(`/experiments/${id}`)
}

async function onExperimentCreated() {
  showCreateModal.value = false
  toast.success(t('exp_created'))
  await store.fetchExperiments({
    search: search.value || undefined,
    status: statusFilter.value || undefined,
    project_id: apiProjectId(),
  })
}

async function cycleStatus(exp: Experiment) {
  const next = STATUS_CYCLE[exp.status] || 'Planifiée'
  try {
    await store.changeStatus(exp.id, next)
  } catch {
    toast.error(t('exp_status_change_error'))
  }
}

async function confirmDelete(exp: Experiment) {
  const ok = await confirmDialog({
    title: t('exp_delete_title'),
    message: t('exp_delete_msg', { title: exp.title }),
    confirmLabel: t('general_delete'),
    cancelLabel: t('general_cancel'),
    variant: 'danger',
  })
  if (!ok) return
  try {
    await store.deleteExperiment(exp.id)
    toast.success(t('exp_deleted'))
  } catch (err: any) {
    toast.error(err?.data?.detail || t('exp_delete_error'))
  }
}

function goPage(p: number) {
  store.fetchExperiments({
    page: p,
    search: search.value || undefined,
    status: statusFilter.value || undefined,
    project_id: apiProjectId(),
  })
}

function projectStatusBadge(status: string) {
  const m: Record<string, string> = {
    'Actif': 'badge-green', 'En pause': 'badge-orange',
    'Terminé': 'badge-blue', 'Archivé': 'badge-grey',
  }
  return m[status] || 'badge-grey'
}

function projectStatusLabel(status: string): string {
  const m: Record<string, string> = {
    'Actif': t('proj_status_active'),
    'En pause': t('proj_status_paused'),
    'Terminé': t('proj_status_done'),
    'Archivé': t('proj_status_archived'),
  }
  return m[status] || status
}

function projectStatusClass(status: string): string {
  const m: Record<string, string> = {
    'Actif': 'actif',
    'En pause': 'pause',
    'Terminé': 'done',
    'Archivé': 'archived',
  }
  return m[status] ?? 'actif'
}

function statusBadgeClass(status: string) {
  const m: Record<string, string> = {
    'Planifiée': 'badge-grey', 'En cours': 'badge-blue',
    'Terminée': 'badge-green', 'Suspendue': 'badge-orange',
  }
  return m[status] || 'badge-grey'
}

function statusLabel(status: string): string {
  const m: Record<string, string> = {
    'Planifiée': t('status_planned'),
    'En cours': t('status_in_progress'),
    'Terminée': t('status_completed'),
    'Suspendue': t('status_suspended'),
  }
  return m[status] || status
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
  return fmtDate(dateStr, { day: '2-digit', month: 'short', year: 'numeric' })
}
</script>

<style scoped>
.section-header {
  display: flex; align-items: center; justify-content: space-between;
  margin-bottom: 12px;
}
.section-title {
  font-size: 16px; font-weight: 700; color: var(--white);
}

/* ── Project Grid ─────────────────────────────────────────────────── */
.project-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 12px;
  margin-bottom: 24px;
}

.project-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md, 8px);
  padding: 14px 16px;
  cursor: pointer;
  transition: box-shadow 0.15s, border-color 0.15s, transform 0.1s;
  display: flex;
  flex-direction: column;
  gap: 8px;
  border-left: 3px solid transparent;
}

.project-card:hover {
  box-shadow: 0 4px 12px rgba(0,0,0,0.12);
  transform: translateY(-1px);
}

.project-card.active {
  border-left-color: var(--cyan);
  background: var(--surface2, rgba(6,182,212,0.06));
}

.project-card.drag-over {
  border-color: var(--cyan);
  box-shadow: 0 0 0 2px var(--cyan);
  background: rgba(6,182,212,0.08);
}

.project-card--unclassified {
  border-style: dashed;
  opacity: 0.85;
}

.project-card--actif    { border-left-color: var(--cyan); }
.project-card--pause    { border-left-color: var(--orange, #f59e0b); }
.project-card--done     { border-left-color: var(--green, #10b981); }
.project-card--archived { border-left-color: var(--muted); opacity: 0.7; }

.pc-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 8px;
}

.pc-name {
  font-size: 14px;
  font-weight: 600;
  color: var(--text);
  line-height: 1.3;
}

.pc-desc {
  font-size: 12px;
  color: var(--text2, var(--muted));
  margin: 0;
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}

.pc-tags {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
}

.tag-sm {
  font-size: 10px;
  padding: 1px 6px;
}

.pc-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: auto;
}

.pc-count {
  font-size: 11px;
  color: var(--muted);
}

.pc-meta {
  display: flex;
  align-items: center;
  gap: 8px;
}

.pc-menu-btn {
  flex-shrink: 0;
  opacity: 0;
  transition: opacity 0.1s;
}

.project-card:hover .pc-menu-btn { opacity: 1; }

/* Active project bar */
.active-project-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
  padding: 8px 0;
}

.active-project-name {
  font-weight: 600;
  color: var(--cyan);
  font-size: 14px;
}

/* ── Experiment table ───────────────────────────────────────────────── */
.exp-title { font-weight: 600; color: #fff; }
.unread-comments-badge {
  font-size: 12px;
  margin-left: 6px;
}
.exp-tags { display: flex; gap: 4px; margin-top: 4px; flex-wrap: wrap; }
.progress-mini { display: flex; align-items: center; gap: 8px; font-size: 11px; color: var(--muted); }
.status-clickable { cursor: pointer; border: none; font-family: inherit; }
.filter-select {
  background: var(--surface2); border: 1.5px solid var(--border2); border-radius: 8px;
  color: var(--text); padding: 7px 12px; font-size: 13px; cursor: pointer;
  transition: border-color .15s;
}
.filter-select:hover { border-color: var(--border3); }
.filter-select:focus { outline: none; border-color: var(--cyan); }
.pagination {
  display: flex; align-items: center; justify-content: center; gap: 16px;
  padding: 20px 0;
}

/* Desktop/Mobile table toggle */
.desktop-table { display: block; }
.mobile-cards  { display: none; }

/* ── Mobile context menu ────────────────────────────────────────────── */
.mobile-ctx-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.5);
  z-index: 1000;
  display: flex;
  align-items: flex-end;
  justify-content: center;
}

.mobile-ctx-menu {
  background: var(--surface);
  border-radius: 16px 16px 0 0;
  padding: 8px 0 24px;
  width: 100%;
  max-width: 480px;
  max-height: 70vh;
  overflow-y: auto;
}

.mobile-ctx-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--muted);
  text-align: center;
  padding: 12px 16px 8px;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.mobile-ctx-item {
  display: block;
  width: 100%;
  text-align: left;
  background: none;
  border: none;
  padding: 14px 20px;
  font-size: 15px;
  color: var(--text);
  cursor: pointer;
  font-family: inherit;
  border-bottom: 1px solid var(--border);
}

.mobile-ctx-item:last-child { border-bottom: none; }
.mobile-ctx-item:hover { background: var(--surface2); }
.mobile-ctx-cancel { color: var(--red, #ef4444); font-weight: 600; }

/* ── Responsive ─────────────────────────────────────────────────────── */
@media (max-width: 768px) {
  .desktop-table { display: none; }
  .mobile-cards  { display: flex; flex-direction: column; gap: 8px; padding: 10px; }

  .mobile-state {
    text-align: center; padding: 32px 16px; color: var(--muted);
    font-size: 13px; line-height: 1.6;
  }
  .mobile-state strong { display: block; color: var(--text2); font-size: 15px; margin-bottom: 4px; }

  .exp-mcard {
    background: var(--surface2);
    border: 1px solid var(--border2);
    border-radius: 12px;
    padding: 14px;
    cursor: pointer;
    display: flex; flex-direction: column; gap: 10px;
    transition: border-color .15s, background .15s;
    -webkit-tap-highlight-color: transparent;
  }
  .exp-mcard:active { background: var(--surface3); border-color: var(--cyan); }

  .emc-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; }
  .emc-title-wrap { flex: 1; min-width: 0; }
  .emc-title { font-weight: 700; font-size: 14px; color: var(--white); display: block; line-height: 1.3; }
  .emc-tags { display: flex; gap: 4px; flex-wrap: wrap; margin-top: 5px; }

  .emc-meta { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .emc-project { font-size: 12px; color: var(--text2); }
  .emc-date { font-size: 12px; color: var(--muted); margin-left: auto; }

  .emc-footer { display: flex; align-items: center; gap: 10px; padding-top: 6px; border-top: 1px solid var(--border); }
  .emc-progress { flex: 1; }
  .emc-progress .progress-bar { flex: 1; max-width: 80px; }

  .project-grid { grid-template-columns: 1fr 1fr; gap: 8px; }
}

@media (max-width: 400px) {
  .project-grid { grid-template-columns: 1fr; }
}
</style>
