<!-- ─────────────────────────────────────────────────────────────────────────────
  NotaBene — Experiments List Page
  Branch 6 — Project grid + experiment table with search, filters, status cycle
────────────────────────────────────────────────────────────────────────────── -->
<template>
  <div class="page">
    <!-- Project Grid -->
    <div class="section-header">
      <h2 class="section-title">{{ t('exp_projects_title') }}</h2>
      <button class="btn btn-outline btn-sm" @click="showProjectModal = true">{{ t('exp_new_project_btn') }}</button>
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
          <span class="badge" :class="projectStatusBadge(proj.status)">{{ projectStatusLabel(proj.status) }}</span>
        </div>
        <div class="project-card-meta">
          <span>{{ t('exp_exp_count', { count: proj.experiment_count }) }}</span>
          <button class="icon-btn" @click.stop="openProjectMenu(proj)" :title="t('general_edit')">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <circle cx="12" cy="5" r="1.5"/><circle cx="12" cy="12" r="1.5"/><circle cx="12" cy="19" r="1.5"/>
            </svg>
          </button>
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
            <tr v-if="store.experiments.length === 0 && !store.loading">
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
        <div v-else-if="store.experiments.length === 0" class="mobile-state">
          <div style="font-size:20px;margin-bottom:8px">🧪</div>
          <strong>{{ t('exp_empty_title') }}</strong>
          <p>{{ t('exp_empty_desc') }}</p>
        </div>
        <div
          v-for="exp in store.experiments"
          :key="exp.id"
          class="exp-mcard"
          @click="goToDetail(exp.id)"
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
  </div>
</template>

<script setup lang="ts">
import type { Experiment, Project } from '~/types'

definePageMeta({})

const { t } = useI18n()
const { fmtDate } = useI18nDate()
const store = useExperimentsStore()

useHead({ title: () => `${t('nav_experiments')} — NotaBene` })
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
    project_id: activeProjectId.value || undefined,
  })
}

function filterByProject(projectId: string) {
  activeProjectId.value = projectId === activeProjectId.value ? null : projectId
  doFilter()
}

function clearProjectFilter() {
  activeProjectId.value = null
  doFilter()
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
    project_id: activeProjectId.value || undefined,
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
    project_id: activeProjectId.value || undefined,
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
.project-scroll {
  display: flex; gap: 12px; overflow-x: auto; padding: 6px 2px;
  -webkit-overflow-scrolling: touch;
  scrollbar-width: none;
}
.project-scroll::-webkit-scrollbar { display: none; }
.project-card {
  min-width: 200px; max-width: 240px; padding: 14px 16px;
  background: linear-gradient(135deg, var(--surface) 0%, var(--surface2) 100%);
  border: 1px solid var(--border2);
  border-radius: 12px; cursor: pointer; transition: all .2s;
  flex-shrink: 0; position: relative; overflow: hidden;
  box-shadow: 0 2px 10px rgba(0,0,0,.3);
}
.project-card::before {
  content: '';
  position: absolute; left: 0; top: 0; bottom: 0; width: 3px;
  background: var(--cyan); opacity: 0.35;
  transition: opacity .2s;
}
.project-card:hover { border-color: var(--border3); box-shadow: 0 4px 20px rgba(0,212,255,.12); transform: translateY(-2px); }
.project-card:hover::before { opacity: 0.8; }
.project-card.active { border-color: var(--cyan); background: linear-gradient(135deg, rgba(0,212,255,.1) 0%, var(--surface2) 100%); }
.project-card.active::before { opacity: 1; }
.project-card-top { display: flex; flex-direction: column; gap: 6px; margin-bottom: 10px; }
.project-name { font-weight: 700; font-size: 13.5px; color: #fff; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; line-height: 1.3; width: 100%; }
.project-card-top .badge { align-self: flex-start; }
.project-card-meta { display: flex; justify-content: space-between; align-items: center; font-size: 12px; color: var(--text2); gap: 6px; }
.project-card-meta > span:first-child { color: var(--muted); }
.exp-title { font-weight: 600; color: #fff; }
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
}
</style>
