<script setup lang="ts">
import type { Animal } from '~/types'
import type { Mating, Litter, Cohort } from '~/stores/animals'

const { t, locale } = useI18n()
const store = useAnimalsStore()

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
  if (!d) return '—'
  return new Date(d).toLocaleDateString(locale.value === 'fr' ? 'fr-FR' : 'en-US')
}

function statusVariant(s: string) {
  const m: Record<string, string> = {
    'Vivant': 'green', 'Euthanasié': 'red', 'Décédé': 'grey',
    'Transféré': 'blue', 'Perdu': 'orange', 'Exclu': 'orange', 'Archivé': 'grey'
  }
  return m[s] || 'grey'
}

function trackingVariant(s: string) {
  if (['Disponible', 'Génotype confirmé'].includes(s)) return 'green'
  if (['En expérience', 'Réservé'].includes(s)) return 'blue'
  if (['À sevrer', 'À génotyper', 'Génotypage en cours'].includes(s)) return 'yellow'
  if (['Nouveau-né', 'ID à attribuer'].includes(s)) return 'orange'
  return 'grey'
}

function matingStatusVariant(s: string) {
  return s === 'Actif' ? 'green' : s === 'Portée obtenue' ? 'blue' : s === 'Terminé' ? 'grey' : 'orange'
}

function onRowClick(a: Animal) { detailAnimal.value = a; showDetailModal.value = true }
function onAddAnimal() { editAnimal.value = null; showAnimalModal.value = true }
function onEditAnimal(a: Animal) { editAnimal.value = a; showAnimalModal.value = true }

async function onDeleteAnimal(a: Animal) {
  if (!confirm(`Supprimer l'animal ${a.animal_id || a.tmp_id || a.id.slice(0, 8)} ?`)) return
  await store.deleteAnimal(a.id)
}

async function onWean(a: Animal) {
  if (!confirm(`Marquer comme sevré ?`)) return
  await store.weanAnimal(a.id)
}

function onAddMating() { editMating.value = null; showMatingModal.value = true }
function onEditMating(m: Mating) { editMating.value = m; showMatingModal.value = true }
async function onDeleteMating(m: Mating) {
  if (!confirm('Supprimer cet accouplement ?')) return
  await store.deleteMating(m.id)
}

function onAddLitter() { editLitter.value = null; showLitterModal.value = true }
async function onDeleteLitter(l: Litter) {
  if (!confirm('Supprimer cette portée ?')) return
  await store.deleteLitter(l.id)
}
async function onOpenLitter(l: Litter) {
  activeLitter.value = await store.fetchLitter(l.id); showLitterDetail.value = true
}

function onAddCohort() { editCohort.value = null; showCohortModal.value = true }
async function onDeleteCohort(c: Cohort) {
  if (!confirm(`Supprimer la cohorte "${c.name}" ?`)) return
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

const subViews: { key: SubView; label: string }[] = [
  { key: 'registre', label: '🐭 Registre' },
  { key: 'accouplements', label: '💕 Accouplements' },
  { key: 'portees', label: '🍼 Portées' },
  { key: 'cohortes', label: '🧪 Cohortes' },
  { key: 'stats', label: '📊 Statistiques' },
  { key: 'archives', label: '🗄 Archivés' },
]

onMounted(() => loadView('registre'))
</script>

<template>
<div class="page">
  <div class="page-header">
    <div>
      <div class="page-title">{{ t('nav_animals') }}</div>
      <div class="page-subtitle">Registre, accouplements, portées et cohortes</div>
    </div>
    <div class="header-actions">
      <button v-if="activeView==='registre'||activeView==='archives'" class="btn btn-blue" @click="onAddAnimal">+ Ajouter</button>
      <button v-if="activeView==='accouplements'" class="btn btn-blue" @click="onAddMating">+ Accouplement</button>
      <button v-if="activeView==='portees'" class="btn btn-blue" @click="onAddLitter">+ Portée</button>
      <button v-if="activeView==='cohortes'" class="btn btn-blue" @click="onAddCohort">+ Cohorte</button>
    </div>
  </div>

  <div class="sub-nav">
    <button v-for="sv in subViews" :key="sv.key"
      :class="['sub-nav-btn', { active: activeView === sv.key }]"
      @click="loadView(sv.key)">{{ sv.label }}</button>
  </div>

  <!-- Registre / Archives -->
  <div v-if="activeView==='registre'||activeView==='archives'">
    <div class="filters-row">
      <div class="search-box">
        <input v-model="store.filters.search" class="search-input" placeholder="Rechercher ID, génotype, cage…" />
      </div>
      <select v-model="store.filters.species" class="filter-select">
        <option value="">Toutes espèces</option>
        <option>Souris</option><option>Rat</option><option>Zebrafish</option><option>Lapin</option>
      </select>
      <select v-model="store.filters.tracking_status" class="filter-select">
        <option value="">Tous les suivis</option>
        <option v-for="s in ['Nouveau-né','À sevrer','ID à attribuer','Sevré','À génotyper',
          'Génotypage en cours','Génotype confirmé','Disponible','Réservé','En expérience','Suivi terminé']" :key="s">{{ s }}</option>
      </select>
    </div>
    <div v-if="store.loading" class="loading-state">Chargement…</div>
    <AppEmptyState v-else-if="store.animals.length===0" icon="animals"
      message="Aucun animal enregistré." description="Ajoutez le premier animal de votre registre." />
    <div v-else class="table-card">
      <table class="table">
        <thead><tr>
          <th>ID</th><th>Espèce</th><th>Sexe</th><th>Génotype</th><th>Lignée</th>
          <th>Colonie</th><th>Naissance</th><th>Statut</th><th>Suivi</th><th>Cage</th><th></th>
        </tr></thead>
        <tbody>
          <tr v-for="a in store.animals" :key="a.id" class="clickable-row" @click="onRowClick(a)">
            <td>
              <div class="cell-id">{{ a.animal_id || a.tmp_id || '—' }}</div>
              <div v-if="a.animal_id && a.tmp_id" class="cell-sub text-muted">tmp: {{ a.tmp_id }}</div>
            </td>
            <td><AppBadge variant="blue">{{ a.species }}</AppBadge></td>
            <td class="text-muted">{{ a.sex || '—' }}</td>
            <td><code v-if="a.genotype" class="geno-code">{{ a.genotype }}</code><span v-else class="text-muted">—</span></td>
            <td class="text-muted">{{ a.lineage || '—' }}</td>
            <td class="text-muted">{{ a.colony || '—' }}</td>
            <td>
              <span class="text-sm">{{ formatDate(a.birth_date) }}</span>
              <span v-if="a.dob_approx" class="approx">~</span>
            </td>
            <td><AppBadge :variant="statusVariant(a.status)">{{ a.status }}</AppBadge></td>
            <td>
              <AppBadge :variant="trackingVariant(a.tracking_status)">{{ a.tracking_status }}</AppBadge>
              <div v-if="store.isWeaningOverdue(a)" class="wean-alert">
                ⚠️ À sevrer
                <button class="btn-micro" @click.stop="onWean(a)">Sevrer</button>
              </div>
            </td>
            <td><code class="cage-code">{{ a.cage || '—' }}</code></td>
            <td>
              <div class="cell-actions" @click.stop>
                <button class="action-btn" @click="onEditAnimal(a)" title="Modifier">✏️</button>
                <button class="action-btn action-danger" @click="onDeleteAnimal(a)" title="Supprimer">🗑</button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <div v-if="store.pages>1" class="pagination">
      <button class="page-btn" :disabled="store.page<=1" @click="store.fetchAnimals(store.page-1)">←</button>
      <span class="text-muted text-sm">{{ store.page }}/{{ store.pages }}</span>
      <button class="page-btn" :disabled="store.page>=store.pages" @click="store.fetchAnimals(store.page+1)">→</button>
    </div>
  </div>

  <!-- Accouplements -->
  <div v-if="activeView==='accouplements'">
    <div v-if="store.loadingMatings" class="loading-state">Chargement…</div>
    <AppEmptyState v-else-if="store.matings.length===0" icon="animals"
      message="Aucun accouplement." description="Créez le premier accouplement." />
    <div v-else class="cards-grid">
      <div v-for="m in store.matings" :key="m.id" class="animal-card">
        <div class="card-head">
          <span class="mating-pair">♂ <strong>{{ m.male }}</strong> × ♀ <strong>{{ m.female }}</strong></span>
          <AppBadge :variant="matingStatusVariant(m.status)">{{ m.status }}</AppBadge>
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

  <!-- Portées -->
  <div v-if="activeView==='portees'">
    <div v-if="store.loadingLitters" class="loading-state">Chargement…</div>
    <AppEmptyState v-else-if="store.litters.length===0" icon="animals"
      message="Aucune portée." description="Enregistrez la première portée." />
    <div v-else class="cards-grid">
      <div v-for="l in store.litters" :key="l.id" class="animal-card clickable" @click="onOpenLitter(l)">
        <div class="card-head">
          <span>🍼 <strong>{{ formatDate(l.dob) }}</strong><span v-if="l.dob_approx" class="approx"> ~</span></span>
          <AppBadge variant="blue">{{ l.count }} animaux</AppBadge>
        </div>
        <div class="card-meta">
          <span v-if="l.species">{{ l.species }}</span>
          <span v-if="l.colony"> · {{ l.colony }}</span>
          <span v-if="l.cage"> · <code>{{ l.cage }}</code></span>
        </div>
        <div class="card-actions" @click.stop>
          <button class="action-btn action-danger" @click="onDeleteLitter(l)">🗑</button>
        </div>
      </div>
    </div>
  </div>

  <!-- Cohortes -->
  <div v-if="activeView==='cohortes'">
    <div v-if="store.loadingCohorts" class="loading-state">Chargement…</div>
    <AppEmptyState v-else-if="store.cohorts.length===0" icon="animals"
      message="Aucune cohorte." description="Créez la première cohorte expérimentale." />
    <div v-else class="cards-grid">
      <div v-for="c in store.cohorts" :key="c.id" class="animal-card clickable" @click="onOpenCohort(c)">
        <div class="card-head">
          <strong>{{ c.name }}</strong>
          <AppBadge :variant="c.status==='En cours'?'green':c.status==='Terminée'?'grey':'orange'">{{ c.status }}</AppBadge>
        </div>
        <div class="card-meta">
          <span v-if="c.project">📁 {{ c.project }}</span>
          <span v-if="c.type"> · {{ c.type }}</span>
          <span v-if="c.animal_count"> · {{ c.animal_count }} animaux</span>
        </div>
        <p v-if="c.goal" class="card-notes">{{ c.goal }}</p>
        <div class="card-actions" @click.stop>
          <button class="action-btn" @click.stop="editCohort=c; showCohortModal=true">✏️</button>
          <button class="action-btn action-danger" @click.stop="onDeleteCohort(c)">🗑</button>
        </div>
      </div>
    </div>
  </div>

  <!-- Statistiques -->
  <AnimalStatsView v-if="activeView==='stats'" :stats="store.stats" :loading="store.loadingStats" />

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
    @saved="showMatingModal=false; store.fetchMatings(1)" />

  <LitterModal :open="showLitterModal" :edit-litter="editLitter"
    @close="showLitterModal=false"
    @saved="showLitterModal=false; store.fetchLitters(1)" />

  <CohortModal :open="showCohortModal" :edit-cohort="editCohort"
    @close="showCohortModal=false"
    @saved="showCohortModal=false; store.fetchCohorts(1)" />

  <!-- Litter detail -->
  <AppModal :open="showLitterDetail" :title="`Portée — ${formatDate(activeLitter?.dob)}`" width="700px" @close="showLitterDetail=false">
    <div v-if="activeLitter">
      <div class="meta-grid">
        <div><label>Espèce</label><span>{{ activeLitter.species || '—' }}</span></div>
        <div><label>Cage</label><code>{{ activeLitter.cage || '—' }}</code></div>
        <div><label>Effectif</label><span>{{ activeLitter.count }}</span></div>
        <div><label>Colonie</label><span>{{ activeLitter.colony || '—' }}</span></div>
      </div>
      <div class="section-label">Animaux de la portée</div>
      <div v-if="!activeLitter.animals?.length" class="empty-inline">Aucun animal associé.</div>
      <table v-else class="table table-sm">
        <thead><tr><th>ID tmp</th><th>ID déf.</th><th>Sexe</th><th>Génotype</th><th>Suivi</th></tr></thead>
        <tbody>
          <tr v-for="a in activeLitter.animals" :key="a.id">
            <td><code>{{ a.tmp_id || '—' }}</code></td>
            <td>{{ a.animal_id || '—' }}</td>
            <td>{{ a.sex || '—' }}</td>
            <td><code v-if="a.genotype" class="geno-code">{{ a.genotype }}</code><span v-else>—</span></td>
            <td><AppBadge :variant="trackingVariant(a.tracking_status)">{{ a.tracking_status }}</AppBadge></td>
          </tr>
        </tbody>
      </table>
    </div>
  </AppModal>

  <!-- Cohort detail -->
  <AppModal :open="showCohortDetail" :title="activeCohort?.name ?? 'Cohorte'" width="780px" @close="showCohortDetail=false">
    <div v-if="activeCohort">
      <div class="meta-grid">
        <div><label>Projet</label><span>{{ activeCohort.project || '—' }}</span></div>
        <div><label>Type</label><span>{{ activeCohort.type || '—' }}</span></div>
        <div><label>Statut</label><AppBadge :variant="activeCohort.status==='En cours'?'green':'grey'">{{ activeCohort.status }}</AppBadge></div>
        <div v-if="activeCohort.sex_criteria"><label>Sexe critère</label><span>{{ activeCohort.sex_criteria }}</span></div>
        <div v-if="activeCohort.geno_criteria"><label>Génotype critère</label><code>{{ activeCohort.geno_criteria }}</code></div>
      </div>
      <div v-if="activeCohort.goal" class="goal-block">{{ activeCohort.goal }}</div>
      <div class="row-between">
        <div class="section-label">Animaux ({{ activeCohort.animals?.length ?? 0 }})</div>
        <div style="display:flex;gap:8px">
          <button class="btn btn-sm btn-outline" @click="showPickerForCohort=activeCohort!.id">+ Ajouter</button>
          <button class="btn btn-sm btn-ghost" @click="store.exportCohortCsv(activeCohort!.id, activeCohort!.name)">📥 CSV</button>
        </div>
      </div>
      <div v-if="!activeCohort.animals?.length" class="empty-inline">Aucun animal dans cette cohorte.</div>
      <table v-else class="table table-sm">
        <thead><tr><th>ID</th><th>Espèce</th><th>Sexe</th><th>Génotype</th><th>Statut</th><th></th></tr></thead>
        <tbody>
          <tr v-for="a in activeCohort.animals" :key="a.id">
            <td>{{ a.animal_id || a.tmp_id || '—' }}</td>
            <td><AppBadge variant="blue">{{ a.species }}</AppBadge></td>
            <td>{{ a.sex || '—' }}</td>
            <td><code v-if="a.genotype" class="geno-code">{{ a.genotype }}</code><span v-else>—</span></td>
            <td><AppBadge :variant="statusVariant(a.status)">{{ a.status }}</AppBadge></td>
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
    @selected="async (ids) => {
      if(showPickerForCohort) {
        await store.addAnimalsToCohort(showPickerForCohort, ids)
        activeCohort = await store.fetchCohort(showPickerForCohort)
        showPickerForCohort = null
      }
    }" />
</div>
</template>

<style scoped>
.sub-nav { display:flex; gap:4px; margin-bottom:20px; background:var(--surface); border-radius:8px; padding:4px; flex-wrap:wrap }
.sub-nav-btn { flex:1; min-width:90px; background:transparent; border:none; color:var(--text2); padding:10px 12px; border-radius:6px; font-size:13px; font-weight:600; cursor:pointer; transition:all .15s; font-family:inherit; white-space:nowrap }
.sub-nav-btn:hover { color:var(--text) }
.sub-nav-btn.active { background:var(--surface3); color:var(--cyan) }
.filters-row { display:flex; gap:10px; align-items:center; margin-bottom:16px; flex-wrap:wrap }
.search-box { flex:1; min-width:200px; background:var(--surface); border:1px solid var(--border); border-radius:8px; padding:8px 12px }
.search-input { background:transparent; border:none; color:var(--text); width:100%; outline:none; font-size:13px; font-family:inherit }
.search-input::placeholder { color:var(--muted) }
.filter-select { background:var(--surface); border:1px solid var(--border); border-radius:8px; padding:8px 12px; color:var(--text); font-size:13px; cursor:pointer }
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
</style>
