<script setup lang="ts">
import type { Animal } from '~/types'
import type { Mating, Litter, Cohort } from '~/stores/animals'

const { t } = useI18n()
const { fmtDate } = useI18nDate()
const store = useAnimalsStore()
const toast = useToast()
const { confirm: confirmDialog } = useConfirm()

useHead({ title: () => `${t('nav_animals')} — NotaBene` })

type SubView = 'registre' | 'accouplements' | 'portees' | 'cohortes' | 'stats' | 'archives'
const activeView = ref<SubView>('registre')

const showAnimalModal = ref(false); const editAnimal = ref<Animal | null>(null)
const showDetailModal = ref(false); const detailAnimal = ref<Animal | null>(null)
const showMatingModal = ref(false); const editMating = ref<Mating | null>(null)
const showLitterModal = ref(false); const editLitter = ref<Litter | null>(null)
const showCohortModal = ref(false); const editCohort = ref<Cohort | null>(null)
const showLitterDetail = ref(false); const activeLitter = ref<Litter | null>(null)
const showCohortDetail = ref(false); const activeCohort = ref<Cohort | null>(null)
const showPickerForCohort = ref<string | null>(null)

let searchTimer: ReturnType<typeof setTimeout> | null = null
watch(() => store.filters.search, () => {
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => store.fetchAnimals(1), 300)
})
watch(() => [store.filters.species, store.filters.status, store.filters.tracking_status], () => store.fetchAnimals(1))

function formatDate(d: string | null | undefined) {
  return fmtDate(d, { day: '2-digit', month: 'short', year: 'numeric' })
}

function cohortStatusLabel(s: string) {
  const m: Record<string, string> = {
    'En cours': t('cohort_st_ongoing'),
    'Planifié': t('cohort_st_planned'),
    'Terminé': t('cohort_st_done'),
    'Terminée': t('cohort_st_done'),
  }
  return m[s] || s
}

function statusVariant(s: string) {
  const m: Record<string, string> = {
    'Vivant': 'green', 'Euthanasié': 'red', 'Décédé': 'grey',
    'Transféré': 'blue', 'Perdu': 'orange', 'Exclu': 'orange', 'Archivé': 'grey'
  }
  return m[s] || 'grey'
}

function trackingVariant(s: string) {
  if (['Disponible', 'Genotype confirme'].includes(s)) return 'green'
  if (['En experience', 'Reserve'].includes(s)) return 'blue'
  if (['A sevrer', 'A genotyper', 'Genotypage en cours'].includes(s)) return 'yellow'
  if (['Nouveau-ne', 'ID a attribuer'].includes(s)) return 'orange'
  return 'grey'
}

function matingStatusVariant(s: string) {
  return s === 'Actif' ? 'green' : s === 'Portée obtenue' ? 'blue' : s === 'Terminé' ? 'grey' : 'orange'
}

const SPECIES_MAP = computed(() => ({
  'Souris': t('anim_sp_souris'),
  'Rat': t('anim_sp_rat'),
  'Zebrafish': t('anim_sp_zebrafish'),
  'Lapin': t('anim_sp_lapin'),
} as Record<string, string>))

const STATUS_MAP = computed<Record<string, string>>(() => ({
  'Vivant':     t('anim_st_alive'),
  'Euthanasié': t('anim_st_euthanised'),
  'Décédé':     t('anim_st_dead'),
  'Transféré':  t('anim_st_transferred'),
  'Perdu':      t('anim_st_lost'),
  'Exclu':      t('anim_st_excluded'),
  'Actif':      t('anim_st_active'),
  'Archivé':    t('anim_st_archived'),
}))

const MATING_MAP = computed<Record<string, string>>(() => ({
  'Actif':           t('mating_st_active'),
  'Portée obtenue':  t('mating_st_litter'),
  'Sans succès':     t('mating_st_failed'),
  'Terminé':         t('mating_st_done'),
}))

const TRACKING_MAP = computed(() => ({
  'Nouveau-ne': t('anim_ts_newborn'),
  'A sevrer': t('anim_ts_wean'),
  'ID a attribuer': t('anim_ts_id_needed'),
  'Sevre': t('anim_ts_weaned'),
  'A genotyper': t('anim_ts_geno_needed'),
  'Genotypage en cours': t('anim_ts_geno_progress'),
  'Genotype confirme': t('anim_ts_geno_confirmed'),
  'Disponible': t('anim_ts_available'),
  'Reserve': t('anim_ts_reserved'),
  'En experience': t('anim_ts_experiment'),
  'Suivi termine': t('anim_ts_done'),
} as Record<string, string>))

const speciesOptions = computed(() => [
  { value: 'Souris', label: t('anim_sp_souris') },
  { value: 'Rat', label: t('anim_sp_rat') },
  { value: 'Zebrafish', label: t('anim_sp_zebrafish') },
  { value: 'Lapin', label: t('anim_sp_lapin') },
])

const trackingOptions = computed(() => [
  { value: 'Nouveau-ne',           label: t('anim_ts_newborn') },
  { value: 'A sevrer',             label: t('anim_ts_wean') },
  { value: 'ID a attribuer',       label: t('anim_ts_id_needed') },
  { value: 'Sevre',                label: t('anim_ts_weaned') },
  { value: 'A genotyper',          label: t('anim_ts_geno_needed') },
  { value: 'Genotypage en cours',  label: t('anim_ts_geno_progress') },
  { value: 'Genotype confirme',    label: t('anim_ts_geno_confirmed') },
  { value: 'Disponible',           label: t('anim_ts_available') },
  { value: 'Reserve',              label: t('anim_ts_reserved') },
  { value: 'En experience',        label: t('anim_ts_experiment') },
  { value: 'Suivi termine',        label: t('anim_ts_done') },
])

function onRowClick(a: Animal) { detailAnimal.value = a; showDetailModal.value = true }
function onAddAnimal() { editAnimal.value = null; showAnimalModal.value = true }
function onEditAnimal(a: Animal) { editAnimal.value = a; showAnimalModal.value = true }

async function onDeleteAnimal(a: Animal) {
  const label = a.animal_id || a.tmp_id || a.id.slice(0, 8)
  const ok = await confirmDialog({
    title: t('anim_delete_title'),
    message: t('anim_delete_msg', { label }),
    confirmLabel: t('general_delete'),
    cancelLabel: t('general_cancel'),
    variant: 'danger',
  })
  if (!ok) return
  try {
    await store.deleteAnimal(a.id)
    toast.success(t('general_deleted'))
  } catch (err: any) {
    toast.error(err?.data?.detail || t('general_delete_error'))
  }
}

const showImportWizard = ref(false)

async function onImportDone(count: number) {
  showImportWizard.value = false
  if (count > 0) await store.fetchAnimals(1)
}

// Estado para el modal de destete (10C)
const showWeanModal = ref(false)
const weanAnimal = ref<Animal | null>(null)

function onWean(a: Animal) {
  weanAnimal.value = a
  showWeanModal.value = true
}

function onAddMating() { editMating.value = null; showMatingModal.value = true }
function onDeclareLitter(mating: Mating) {
  showMatingModal.value = false
  editLitter.value = null
  showLitterModal.value = true
  // TODO: prerellenar mating_id cuando LitterModal lo soporte
}
function onEditMating(m: Mating) { editMating.value = m; showMatingModal.value = true }
async function onDeleteMating(m: Mating) {
  const ok = await confirmDialog({
    title: t('anim_mating_delete_title'),
    message: t('anim_mating_delete_msg'),
    confirmLabel: t('general_delete'),
    cancelLabel: t('general_cancel'),
    variant: 'danger',
  })
  if (!ok) return
  await store.deleteMating(m.id)
}

function onAddLitter() { editLitter.value = null; showLitterModal.value = true }
function onEditLitter(l: Litter) { editLitter.value = l; showLitterModal.value = true; showLitterDetail.value = false }
async function onDeleteLitter(l: Litter) {
  const ok = await confirmDialog({
    title: t('anim_litter_delete_title'),
    message: t('anim_litter_delete_msg'),
    confirmLabel: t('general_delete'),
    cancelLabel: t('general_cancel'),
    variant: 'danger',
  })
  if (!ok) return
  await store.deleteLitter(l.id)
}
async function onOpenLitter(l: Litter) {
  activeLitter.value = await store.fetchLitter(l.id); showLitterDetail.value = true
}

function onAddCohort() { editCohort.value = null; showCohortModal.value = true }
async function onDeleteCohort(c: Cohort) {
  const ok = await confirmDialog({
    title: t('anim_cohort_delete_title'),
    message: t('anim_cohort_delete_msg', { name: c.name }),
    confirmLabel: t('general_delete'),
    cancelLabel: t('general_cancel'),
    variant: 'danger',
  })
  if (!ok) return
  await store.deleteCohort(c.id)
}
async function onOpenCohort(c: Cohort) {
  activeCohort.value = await store.fetchCohort(c.id); showCohortDetail.value = true
}

async function loadView(v: SubView) {
  activeView.value = v
  if (v === 'registre') { store.filters.showArchived = false; store.filters.status = ''; await store.fetchAnimals(1) }
  else if (v === 'archives') { store.filters.showArchived = true; store.filters.status = 'Archivé'; await store.fetchAnimals(1) }
  else if (v === 'accouplements') await store.fetchMatings(1)
  else if (v === 'portees') await store.fetchLitters(1)
  else if (v === 'cohortes') await store.fetchCohorts(1)
  else if (v === 'stats') await store.fetchStats()
}

const subViewsWithCounts = computed(() => [
  { key: 'registre' as SubView,      icon: '🐭', label: t('anim_view_registre'),      count: store.total },
  { key: 'accouplements' as SubView, icon: '💑', label: t('anim_view_matings'),       count: store.matingTotal },
  { key: 'portees' as SubView,       icon: '🪺', label: t('anim_view_litters'),       count: store.litterTotal },
  { key: 'cohortes' as SubView,      icon: '🔬', label: t('anim_view_cohorts'),       count: store.cohortTotal },
  { key: 'stats' as SubView,         icon: '📊', label: t('anim_view_stats'),         count: null },
  { key: 'archives' as SubView,      icon: '📁', label: t('anim_view_archives'),      count: null },
])

onMounted(() => loadView('registre'))
</script>

<template>
<div class="page">
  <div class="page-header">
    <div>
      <div class="page-title">{{ t('nav_animals') }}</div>
      <div class="page-subtitle">{{ t('anim_subtitle') }}</div>
    </div>
    <div class="header-actions">
      <button v-if="activeView==='registre'" class="btn btn-ghost" @click="showImportWizard = true">
        📥 {{ t('anim_import_btn') }}
      </button>
      <button v-if="activeView==='registre'||activeView==='archives'" class="btn btn-blue" @click="onAddAnimal">{{ t('anim_add_animal') }}</button>
      <button v-if="activeView==='accouplements'" class="btn btn-blue" @click="onAddMating">{{ t('anim_add_mating') }}</button>
      <button v-if="activeView==='portees'" class="btn btn-blue" @click="onAddLitter">{{ t('anim_add_litter') }}</button>
      <button v-if="activeView==='cohortes'" class="btn btn-blue" @click="onAddCohort">{{ t('anim_add_cohort') }}</button>
    </div>
  </div>

  <!-- 10A — Section folder cards -->
  <div class="anim-section-cards">
    <button
      v-for="sv in subViewsWithCounts"
      :key="sv.key"
      :class="['anim-section-card', { 'anim-section-card--active': activeView === sv.key }]"
      @click="loadView(sv.key)"
    >
      <span class="asc-icon">{{ sv.icon }}</span>
      <span class="asc-label">{{ sv.label }}</span>
      <span v-if="sv.count !== null" class="asc-count">{{ sv.count }}</span>
    </button>
  </div>

  <!-- Register / Archives -->
  <div v-if="activeView==='registre'||activeView==='archives'">
    <div class="filters-row">
      <div class="search-box">
        <input v-model="store.filters.search" class="search-input" :placeholder="t('anim_search_ph')" />
      </div>
      <select v-model="store.filters.species" class="filter-select">
        <option value="">{{ t('anim_all_species') }}</option>
        <option v-for="sp in speciesOptions" :key="sp.value" :value="sp.value">{{ sp.label }}</option>
      </select>
      <select v-model="store.filters.tracking_status" class="filter-select">
        <option value="">{{ t('anim_all_tracking') }}</option>
        <option v-for="ts in trackingOptions" :key="ts.value" :value="ts.value">{{ ts.label }}</option>
      </select>
    </div>
    <div v-if="store.loading" class="loading-state">{{ t('general_loading') }}</div>
    <AppEmptyState v-else-if="store.animals.length===0" icon="animals"
      :message="t('anim_empty_title')" :description="t('anim_empty_desc')" />
    <template v-else>
      <!-- Desktop: tabla -->
      <div class="table-card desktop-table">
        <table class="table">
          <thead><tr>
            <th>ID</th>
            <th>{{ t('anim_col_species') }}</th>
            <th>{{ t('anim_col_sex') }}</th>
            <th>{{ t('anim_col_genotype') }}</th>
            <th>{{ t('anim_col_line') }}</th>
            <th>{{ t('anim_col_colony') }}</th>
            <th>{{ t('anim_col_birth') }}</th>
            <th>{{ t('anim_col_status') }}</th>
            <th>{{ t('anim_col_tracking') }}</th>
            <th>{{ t('anim_col_cage') }}</th>
            <th></th>
          </tr></thead>
          <tbody>
            <tr v-for="a in store.animals" :key="a.id" class="clickable-row" @click="onRowClick(a)">
              <td>
                <div class="cell-id">{{ a.animal_id || a.tmp_id || '—' }}</div>
                <div v-if="a.animal_id && a.tmp_id" class="cell-sub text-muted">tmp: {{ a.tmp_id }}</div>
              </td>
              <td><AppBadge variant="blue">{{ SPECIES_MAP[a.species] ?? a.species }}</AppBadge></td>
              <td class="text-muted">{{ a.sex || '—' }}</td>
              <td><code v-if="a.genotype" class="geno-code">{{ a.genotype }}</code><span v-else class="text-muted">—</span></td>
              <td class="text-muted">{{ a.lineage || '—' }}</td>
              <td class="text-muted">{{ a.colony || '—' }}</td>
              <td>
                <span class="text-sm">{{ formatDate(a.birth_date) }}</span>
                <span v-if="a.dob_approx" class="approx">~</span>
              </td>
              <td><AppBadge :variant="statusVariant(a.status)">{{ STATUS_MAP[a.status] ?? a.status }}</AppBadge></td>
              <td>
                <AppBadge :variant="trackingVariant(a.tracking_status)">{{ TRACKING_MAP[a.tracking_status] ?? a.tracking_status }}</AppBadge>
                <div v-if="store.isWeaningOverdue(a)" class="wean-alert">
                  ⚠️ {{ t('anim_to_wean') }}
                  <button class="btn-micro" @click.stop="onWean(a)">{{ t('anim_wean_btn') }}</button>
                </div>
              </td>
              <td><code class="cage-code">{{ a.cage || '—' }}</code></td>
              <td>
                <div class="cell-actions" @click.stop>
                  <button class="action-btn" @click="onEditAnimal(a)" :title="t('general_edit')">✏️</button>
                  <button class="action-btn action-danger" @click="onDeleteAnimal(a)" :title="t('general_delete')">🗑</button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Mobile: cards -->
      <div class="anim-mobile-cards">
        <div
          v-for="a in store.animals"
          :key="a.id"
          class="anim-mcard"
          @click="onRowClick(a)"
        >
          <div class="amc-top">
            <div class="amc-id">{{ a.animal_id || a.tmp_id || '—' }}</div>
            <div class="amc-badges">
              <AppBadge variant="blue">{{ SPECIES_MAP[a.species] ?? a.species }}</AppBadge>
              <AppBadge :variant="statusVariant(a.status)">{{ STATUS_MAP[a.status] ?? a.status }}</AppBadge>
            </div>
          </div>
          <div class="amc-meta">
            <span v-if="a.genotype" class="amc-geno"><code class="geno-code">{{ a.genotype }}</code></span>
            <span class="amc-info">{{ a.sex || '—' }} · {{ t('anim_col_cage') }}: <code class="cage-code">{{ a.cage || '—' }}</code></span>
          </div>
          <div class="amc-footer">
            <AppBadge :variant="trackingVariant(a.tracking_status)">{{ TRACKING_MAP[a.tracking_status] ?? a.tracking_status }}</AppBadge>
            <span class="amc-date">{{ formatDate(a.birth_date) }}</span>
            <div class="cell-actions amc-actions" @click.stop>
              <button class="action-btn" @click="onEditAnimal(a)">✏️</button>
              <button class="action-btn action-danger" @click="onDeleteAnimal(a)">🗑</button>
            </div>
          </div>
          <div v-if="store.isWeaningOverdue(a)" class="wean-alert" style="margin-top:6px">
            ⚠️ {{ t('anim_to_wean') }}
            <button class="btn-micro" @click.stop="onWean(a)">{{ t('anim_wean_btn') }}</button>
          </div>
        </div>
      </div>
    </template>
    <div v-if="store.pages>1" class="pagination">
      <button class="page-btn" :disabled="store.page<=1" @click="store.fetchAnimals(store.page-1)">←</button>
      <span class="text-muted text-sm">{{ store.page }}/{{ store.pages }}</span>
      <button class="page-btn" :disabled="store.page>=store.pages" @click="store.fetchAnimals(store.page+1)">→</button>
    </div>
  </div>

  <!-- Matings -->
  <div v-if="activeView==='accouplements'">
    <div v-if="store.loadingMatings" class="loading-state">{{ t('general_loading') }}</div>
    <AppEmptyState v-else-if="store.matings.length===0" icon="animals"
      :message="t('anim_empty_matings')" :description="t('anim_empty_matings_desc')" />
    <div v-else class="cards-grid">
      <div v-for="m in store.matings" :key="m.id" class="animal-card">
        <div class="card-head">
          <span class="mating-pair">♂ <strong>{{ m.male }}</strong> × ♀ <strong>{{ m.female }}</strong></span>
          <AppBadge :variant="matingStatusVariant(m.status)">{{ MATING_MAP[m.status] ?? m.status }}</AppBadge>
        </div>
        <div class="card-meta">
          <span v-if="m.cage">🏠 {{ m.cage }}</span>
          <span v-if="m.start_date">📅 {{ formatDate(m.start_date) }}</span>
        </div>
        <p v-if="m.notes" class="card-notes">{{ m.notes }}</p>
        <div class="card-actions">
          <button class="action-btn" @click="onEditMating(m)">✏️</button>
          <button class="action-btn action-danger" @click="onDeleteMating(m)">🗑</button>
        </div>
      </div>
    </div>
  </div>

  <!-- Litters -->
  <div v-if="activeView==='portees'">
    <div v-if="store.loadingLitters" class="loading-state">{{ t('general_loading') }}</div>
    <AppEmptyState v-else-if="store.litters.length===0" icon="animals"
      :message="t('anim_empty_litters')" :description="t('anim_empty_litters_desc')" />
    <div v-else class="cards-grid">
      <div v-for="l in store.litters" :key="l.id" class="animal-card clickable" @click="onOpenLitter(l)">
        <div class="card-head">
          <span>🍼 <strong>{{ formatDate(l.dob) }}</strong><span v-if="l.dob_approx" class="approx"> ~</span></span>
          <AppBadge variant="blue">{{ l.count }} {{ t('nav_animals').toLowerCase() }}</AppBadge>
        </div>
        <div class="card-meta">
          <span v-if="l.species">{{ SPECIES_MAP[l.species] ?? l.species }}</span>
          <span v-if="l.colony"> · {{ l.colony }}</span>
          <span v-if="l.cage"> · <code>{{ l.cage }}</code></span>
        </div>
        <div class="card-actions" @click.stop>
          <button class="action-btn" @click="onEditLitter(l)">✏️</button>
          <button class="action-btn action-danger" @click="onDeleteLitter(l)">🗑</button>
        </div>
      </div>
    </div>
  </div>

  <!-- Cohorts -->
  <div v-if="activeView==='cohortes'">
    <div v-if="store.loadingCohorts" class="loading-state">{{ t('general_loading') }}</div>
    <AppEmptyState v-else-if="store.cohorts.length===0" icon="animals"
      :message="t('anim_empty_cohorts')" :description="t('anim_empty_cohorts_desc')" />
    <div v-else class="cards-grid">
      <div v-for="c in store.cohorts" :key="c.id" class="animal-card clickable" @click="onOpenCohort(c)">
        <div class="card-head">
          <strong>{{ c.name }}</strong>
          <AppBadge :variant="c.status==='En cours'?'green':c.status==='Terminée'?'grey':'orange'">{{ cohortStatusLabel(c.status) }}</AppBadge>
        </div>
        <div class="card-meta">
          <span v-if="c.project">📁 {{ c.project }}</span>
          <span v-if="c.type"> · {{ c.type }}</span>
          <span v-if="c.animal_count"> · {{ c.animal_count }} {{ t('nav_animals').toLowerCase() }}</span>
        </div>
        <p v-if="c.goal" class="card-notes">{{ c.goal }}</p>
        <div class="card-actions" @click.stop>
          <button class="action-btn" @click.stop="editCohort=c; showCohortModal=true">✏️</button>
          <button class="action-btn action-danger" @click.stop="onDeleteCohort(c)">🗑</button>
        </div>
      </div>
    </div>
  </div>

  <!-- Statistics -->
  <AnimalStatsView
    v-if="activeView==='stats'"
    :stats="store.stats"
    :loading="store.loadingStats"
    @refresh="store.fetchStats()"
  />

  <!-- Modals -->
  <AnimalModal :open="showAnimalModal" :edit-animal="editAnimal"
    @close="showAnimalModal=false"
    @saved="showAnimalModal=false; store.fetchAnimals(1)" />

  <AnimalDetailModal :open="showDetailModal" :animal="detailAnimal"
    @close="showDetailModal=false"
    @edit="a => { showDetailModal=false; editAnimal=a; showAnimalModal=true }"
    @updated="a => { const i=store.animals.findIndex(x=>x.id===a.id); if(i!==-1) store.animals[i]=a; detailAnimal=a }" />

  <MatingModal :open="showMatingModal" :edit-mating="editMating"
    @close="showMatingModal=false"
    @saved="showMatingModal=false; store.fetchMatings(1)"
    @declare-litter="onDeclareLitter" />

  <LitterModal :open="showLitterModal" :edit-litter="editLitter"
    @close="showLitterModal=false"
    @saved="showLitterModal=false; store.fetchLitters(1)" />

  <CohortModal :open="showCohortModal" :edit-cohort="editCohort"
    @close="showCohortModal=false"
    @saved="showCohortModal=false; store.fetchCohorts(1)" />

  <!-- Litter detail -->
  <AppModal :open="showLitterDetail" :title="`${t('anim_view_litters').replace(/^.*\s/,'')} — ${formatDate(activeLitter?.dob)}`" width="700px" @close="showLitterDetail=false">
    <div v-if="activeLitter">
      <div class="meta-grid">
        <div><label>{{ t('anim_col_species') }}</label><span>{{ activeLitter.species || '—' }}</span></div>
        <div><label>{{ t('anim_col_cage') }}</label><code>{{ activeLitter.cage || '—' }}</code></div>
        <div><label>{{ t('anim_col_count') }}</label><span>{{ activeLitter.count }}</span></div>
        <div><label>{{ t('anim_col_colony') }}</label><span>{{ activeLitter.colony || '—' }}</span></div>
      </div>
      <div class="section-label">{{ t('anim_litter_animals_label') }}</div>
      <div v-if="!activeLitter.animals?.length" class="empty-inline">{{ t('anim_no_animals') }}</div>
      <table v-else class="table table-sm">
        <thead><tr>
          <th>{{ t('anim_col_tmp_id') }}</th>
          <th>{{ t('anim_col_def_id') }}</th>
          <th>{{ t('anim_col_sex') }}</th>
          <th>{{ t('anim_col_genotype') }}</th>
          <th>{{ t('anim_col_tracking') }}</th>
        </tr></thead>
        <tbody>
          <tr v-for="a in activeLitter.animals" :key="a.id">
            <td><code>{{ a.tmp_id || '—' }}</code></td>
            <td>{{ a.animal_id || '—' }}</td>
            <td>{{ a.sex || '—' }}</td>
            <td><code v-if="a.genotype" class="geno-code">{{ a.genotype }}</code><span v-else>—</span></td>
            <td><AppBadge :variant="trackingVariant(a.tracking_status)">{{ TRACKING_MAP[a.tracking_status] ?? a.tracking_status }}</AppBadge></td>
          </tr>
        </tbody>
      </table>
    </div>
  </AppModal>

  <!-- Cohort detail -->
  <AppModal :open="showCohortDetail" :title="activeCohort?.name ?? t('anim_view_cohorts')" width="780px" @close="showCohortDetail=false">
    <div v-if="activeCohort">
      <div class="meta-grid">
        <div><label>{{ t('exp_projects_title') }}</label><span>{{ activeCohort.project || '—' }}</span></div>
        <div><label>{{ t('exp_form_type_label') }}</label><span>{{ activeCohort.type || '—' }}</span></div>
        <div><label>{{ t('exp_col_status') }}</label><AppBadge :variant="activeCohort.status==='En cours'?'green':'grey'">{{ cohortStatusLabel(activeCohort.status) }}</AppBadge></div>
        <div v-if="activeCohort.sex_criteria"><label>{{ t('anim_sex_criteria') }}</label><span>{{ activeCohort.sex_criteria }}</span></div>
        <div v-if="activeCohort.geno_criteria"><label>{{ t('anim_geno_criteria') }}</label><code>{{ activeCohort.geno_criteria }}</code></div>
      </div>
      <div v-if="activeCohort.goal" class="goal-block">{{ activeCohort.goal }}</div>
      <div class="row-between">
        <div class="section-label">{{ t('nav_animals') }} ({{ activeCohort.animals?.length ?? 0 }})</div>
        <div style="display:flex;gap:8px">
          <button class="btn btn-sm btn-outline" @click="showPickerForCohort=activeCohort!.id">{{ t('anim_add_animal') }}</button>
          <button class="btn btn-sm btn-ghost" @click="store.exportCohortCsv(activeCohort!.id, activeCohort!.name)">📥 CSV</button>
        </div>
      </div>
      <div v-if="!activeCohort.animals?.length" class="empty-inline">{{ t('anim_no_animals') }}</div>
      <table v-else class="table table-sm">
        <thead><tr>
          <th>ID</th>
          <th>{{ t('anim_col_species') }}</th>
          <th>{{ t('anim_col_sex') }}</th>
          <th>{{ t('anim_col_genotype') }}</th>
          <th>{{ t('exp_col_status') }}</th>
          <th></th>
        </tr></thead>
        <tbody>
          <tr v-for="a in activeCohort.animals" :key="a.id">
            <td>{{ a.animal_id || a.tmp_id || '—' }}</td>
            <td><AppBadge variant="blue">{{ SPECIES_MAP[a.species] ?? a.species }}</AppBadge></td>
            <td>{{ a.sex || '—' }}</td>
            <td><code v-if="a.genotype" class="geno-code">{{ a.genotype }}</code><span v-else>—</span></td>
            <td><AppBadge :variant="statusVariant(a.status)">{{ STATUS_MAP[a.status] ?? a.status }}</AppBadge></td>
            <td>
              <button class="action-btn action-danger"
                @click="store.removeAnimalFromCohort(activeCohort!.id, a.id).then(()=>{ activeCohort!.animals=activeCohort!.animals?.filter(x=>x.id!==a.id) })">✕</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </AppModal>

  <AnimalPickerModal
    v-if="showPickerForCohort"
    :open="!!showPickerForCohort"
    @close="showPickerForCohort=null"
    @selected="async (animals) => {
      if(showPickerForCohort) {
        await store.addAnimalsToCohort(showPickerForCohort, animals.map(a => a.id))
        activeCohort = await store.fetchCohort(showPickerForCohort)
        showPickerForCohort = null
      }
    }" />

  <!-- Modal destete 10C -->
  <AnimalWeanModal
    v-if="showWeanModal && weanAnimal"
    :animal="weanAnimal"
    @close="showWeanModal = false; weanAnimal = null"
    @saved="showWeanModal = false; weanAnimal = null; store.fetchAnimals(1)"
  />

  <!-- Import Wizard -->
  <AnimalImportWizard
    v-if="showImportWizard"
    @close="showImportWizard = false"
    @imported="onImportDone"
  />
</div>
</template>

<style scoped>
/* 10A — Section cards (remplace .sub-nav) */
.anim-section-cards {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 20px;
}

.anim-section-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 12px 18px;
  border-radius: 12px;
  border: 2px solid var(--border);
  background: var(--surface);
  cursor: pointer;
  transition: all 0.15s;
  min-width: 90px;
  color: var(--text);
  font-size: 13px;
  font-family: inherit;
}

.anim-section-card:hover {
  border-color: var(--border2);
  background: var(--surface2);
}

.anim-section-card--active {
  border-color: var(--cyan);
  background: rgba(6, 182, 212, 0.07);
  color: var(--cyan);
}

.asc-icon { font-size: 22px; line-height: 1; }
.asc-label { font-weight: 600; font-size: 11px; text-align: center; }
.asc-count {
  font-size: 11px;
  color: var(--text2);
  font-weight: 400;
}
.anim-section-card--active .asc-count { color: var(--cyan); }
.filters-row { display:flex; gap:10px; align-items:center; margin-bottom:18px; flex-wrap:wrap }
.search-box { flex:1; min-width:220px; background:var(--surface2); border:1.5px solid var(--border2); border-radius:8px; padding:8px 14px; transition:border-color .15s, box-shadow .15s }
.search-box:focus-within { border-color:var(--cyan); box-shadow:0 0 0 3px var(--cyan-soft) }
.search-input { background:transparent; border:none; color:var(--text); width:100%; outline:none; font-size:13px; font-family:inherit }
.search-input::placeholder { color:var(--muted) }
.filter-select { background:var(--surface2); border:1.5px solid var(--border2); border-radius:8px; padding:7px 12px; color:var(--text); font-size:13px; cursor:pointer; font-family:inherit; transition:border-color .15s }
.filter-select:hover { border-color:var(--border3) }
.table-card { background:var(--surface); border:1px solid var(--border); border-radius:12px; overflow:hidden }
.clickable-row { cursor:pointer }
.clickable-row:hover td { background:var(--surface2) }
.cell-id { font-weight:600; font-size:13px }
.cell-sub { font-size:11px }
.text-muted { color:var(--text2) }
.text-sm { font-size:12px }
.geno-code { font-family:monospace; font-size:12px; color:var(--cyan); background:var(--cyan-dim); padding:2px 6px; border-radius:4px }
.cage-code { font-family:monospace; font-size:12px; background:var(--surface2); padding:2px 6px; border-radius:4px }
.approx { font-size:10px; color:var(--orange); margin-left:2px }
.wean-alert { display:flex; align-items:center; gap:4px; margin-top:3px; font-size:11px; color:var(--orange) }
.btn-micro { background:transparent; border:1px solid var(--orange); color:var(--orange); padding:1px 6px; border-radius:3px; cursor:pointer; font-size:10px; font-family:inherit }
.cell-actions { display:flex; gap:4px }
.action-btn { background:transparent; border:1px solid var(--border); border-radius:6px; padding:4px 8px; cursor:pointer; font-size:13px; transition:.15s; line-height:1 }
.action-btn:hover { background:var(--surface3) }
.action-danger:hover { border-color:var(--red); background:rgba(255,59,59,.1) }
.cards-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(280px,1fr)); gap:14px }
.animal-card { background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:14px; transition:.15s }
.animal-card.clickable { cursor:pointer }
.animal-card.clickable:hover { border-color:var(--border2); background:var(--surface2) }
.card-head { display:flex; justify-content:space-between; align-items:center; margin-bottom:6px; gap:8px }
.mating-pair { font-size:14px }
.card-meta { font-size:12px; color:var(--text2); display:flex; gap:10px; flex-wrap:wrap; margin-bottom:4px }
.card-notes { font-size:12px; color:var(--muted); font-style:italic; margin:4px 0 0 }
.card-actions { display:flex; gap:6px; justify-content:flex-end; margin-top:10px }
.loading-state { text-align:center; color:var(--muted); padding:48px; font-size:14px }
.pagination { display:flex; align-items:center; justify-content:center; gap:12px; margin-top:16px }
.page-btn { background:var(--surface); border:1px solid var(--border); color:var(--text); padding:6px 14px; border-radius:6px; cursor:pointer }
.page-btn:disabled { opacity:.4; cursor:not-allowed }
.meta-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(140px,1fr)); gap:10px; margin-bottom:16px }
.meta-grid > div { display:flex; flex-direction:column; gap:3px }
.meta-grid label { font-size:11px; color:var(--muted); text-transform:uppercase; letter-spacing:.4px }
.section-label { font-size:12px; font-weight:700; color:var(--text2); text-transform:uppercase; letter-spacing:.5px; margin:16px 0 8px }
.empty-inline { color:var(--muted); font-size:13px; text-align:center; padding:24px }
.goal-block { background:var(--surface2); border-left:3px solid var(--cyan); padding:10px 14px; border-radius:4px; font-size:13px; color:var(--text2); margin-bottom:16px }
.row-between { display:flex; justify-content:space-between; align-items:center; margin-bottom:8px }
.table-sm { font-size:12px }

/* Desktop/Mobile table toggle */
.desktop-table { display: block; }
.anim-mobile-cards { display: none; }

@media (max-width: 768px) {
  .desktop-table { display: none; }
  .anim-mobile-cards {
    display: flex; flex-direction: column; gap: 8px; padding-bottom: 4px;
  }
  .anim-mcard {
    background: var(--surface2);
    border: 1px solid var(--border2);
    border-radius: 12px;
    padding: 14px;
    cursor: pointer;
    display: flex; flex-direction: column; gap: 8px;
    transition: border-color .15s, background .15s;
    -webkit-tap-highlight-color: transparent;
  }
  .anim-mcard:active { background: var(--surface3); border-color: var(--cyan); }
  .amc-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; }
  .amc-id { font-weight: 700; font-size: 15px; color: var(--white); }
  .amc-badges { display: flex; gap: 6px; flex-wrap: wrap; }
  .amc-meta { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; font-size: 12px; color: var(--text2); }
  .amc-geno code { font-size: 12px; }
  .amc-info { font-size: 12px; color: var(--text2); }
  .amc-footer { display: flex; align-items: center; gap: 8px; padding-top: 8px; border-top: 1px solid var(--border); flex-wrap: wrap; }
  .amc-date { font-size: 12px; color: var(--muted); margin-left: auto; }
  .amc-actions { margin-left: auto; }

  .filters-row { flex-direction: column; align-items: stretch; }
  .search-box { min-width: 0; }
}
</style>
