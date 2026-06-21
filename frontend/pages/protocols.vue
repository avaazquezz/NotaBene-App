<script setup lang="ts">
import type { Protocol } from '~/types'
const { t, locale } = useI18n()
const store = useProtocolsStore()
const toast = useToast()
const { confirm: confirmDialog } = useConfirm()

// ── Modal state ──────────────────────────────────────────────────────────────
const showModal = ref(false); const editProtocol = ref<Protocol | null>(null)
const showPreview = ref(false); const previewProtocol = ref<Protocol | null>(null)
const showImport = ref(false)

// For linking protocol to experiment
const showLinkModal = ref(false); const linkProtocol = ref<Protocol | null>(null)
const experiments = ref<{ id: string; title: string }[]>([])
const selectedExpId = ref(''); const linkLoading = ref(false); const linkError = ref('')

// ── View ─────────────────────────────────────────────────────────────────────
type ViewMode = 'grid' | 'list'
const viewMode = ref<ViewMode>('grid')

// ── Search debounce ───────────────────────────────────────────────────────────
let searchTimer: ReturnType<typeof setTimeout> | null = null
watch(() => store.filters.search, () => {
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => store.fetchProtocols(1), 300)
})
watch(() => [store.filters.category, store.filters.archived, store.filters.tags.length], () => store.fetchProtocols(1))

// ── Actions ──────────────────────────────────────────────────────────────────
function onAdd() { editProtocol.value = null; showModal.value = true }
function onEdit(p: Protocol) { editProtocol.value = p; showModal.value = true }
function onOpen(p: Protocol) { previewProtocol.value = p; showPreview.value = true }

async function onArchive(p: Protocol) {
  const action = p.archived ? 'désarchiver' : 'archiver'
  const ok = await confirmDialog({
    title: action.charAt(0).toUpperCase() + action.slice(1),
    message: `${action.charAt(0).toUpperCase() + action.slice(1)} « ${p.name} » ?`,
    confirmLabel: action.charAt(0).toUpperCase() + action.slice(1),
    cancelLabel: 'Annuler',
  })
  if (!ok) return
  try {
    await store.toggleArchive(p.id)
    toast.success(p.archived ? 'Protocole désarchivé' : 'Protocole archivé')
  } catch (err: any) {
    toast.error(err?.data?.detail || 'Erreur lors de l\'archivage')
  }
}

async function onDuplicate(p: Protocol) {
  try {
    await store.duplicateProtocol(p.id)
    toast.success(`« ${p.name} » dupliqué`)
  } catch (err: any) {
    toast.error(err?.data?.detail || 'Erreur lors de la duplication')
  }
}

async function onDelete(p: Protocol) {
  const ok = await confirmDialog({
    title: 'Supprimer le protocole',
    message: `Supprimer définitivement « ${p.name} » ? Cette action est irréversible.`,
    confirmLabel: 'Supprimer',
    cancelLabel: 'Annuler',
    variant: 'danger',
  })
  if (!ok) return
  try {
    await store.deleteProtocol(p.id)
    toast.success('Protocole supprimé')
  } catch (err: any) {
    toast.error(err?.data?.detail || 'Erreur lors de la suppression')
  }
}

async function openLink(p: Protocol) {
  linkProtocol.value = p; selectedExpId.value = ''; linkError.value = ''
  // Load experiments
  const { $api } = useNuxtApp()
  const res = await ($api as any)('/api/experiments?limit=50')
  experiments.value = res.items.map((e: any) => ({ id: e.id, title: e.title }))
  showLinkModal.value = true
}

async function confirmLink() {
  if (!selectedExpId.value || !linkProtocol.value) return
  linkLoading.value = true; linkError.value = ''
  try {
    await store.linkToExperiment(linkProtocol.value.id, selectedExpId.value)
    showLinkModal.value = false; showPreview.value = false
    toast.success('Protocole lié à l\'expérience')
  } catch (e: any) {
    linkError.value = e?.data?.detail || 'Erreur lors de la liaison.'
  } finally { linkLoading.value = false }
}

// ── Saved callback ────────────────────────────────────────────────────────────
function onSaved() {
  showModal.value = false
  toast.success(editProtocol.value ? 'Protocole mis à jour' : 'Protocole créé')
  store.fetchMeta()
}

onMounted(async () => {
  await Promise.all([store.fetchProtocols(1), store.fetchMeta()])
})
</script>

<template>
<div class="page">
  <div class="page-header">
    <div>
      <div class="page-title">{{ t('nav_protocols') }}</div>
      <div class="page-subtitle">{{ store.total }} protocole{{ store.total !== 1 ? 's' : '' }}</div>
    </div>
    <div class="header-actions">
      <button class="btn btn-ghost" @click="showImport = true">📥 Importer</button>
      <button class="btn btn-blue" @click="onAdd">+ Nouveau protocole</button>
    </div>
  </div>

  <!-- Filters bar -->
  <div class="filters-bar">
    <div class="search-wrap">
      <span class="search-icon">🔍</span>
      <input v-model="store.filters.search" class="search-input" placeholder="Rechercher nom, description, étapes…" />
      <button v-if="store.filters.search" class="clear-btn" @click="store.filters.search = ''">×</button>
    </div>

    <select v-model="store.filters.category" class="filter-select">
      <option value="">Toutes les catégories</option>
      <option v-for="cat in store.categories" :key="cat">{{ cat }}</option>
    </select>

    <div class="archive-toggle">
      <label class="toggle-label">
        <input v-model="store.filters.archived" type="checkbox" class="toggle-input" />
        <span class="toggle-text">Archivés</span>
      </label>
    </div>

    <div class="view-btns">
      <button :class="['view-btn', { active: viewMode==='grid' }]" title="Vue grille" @click="viewMode='grid'">⊞</button>
      <button :class="['view-btn', { active: viewMode==='list' }]" title="Vue liste" @click="viewMode='list'">☰</button>
    </div>
  </div>

  <!-- Tag filters -->
  <div v-if="store.availableTags.length" class="tags-filter-bar">
    <span class="tags-label">Tags :</span>
    <button v-for="tag in store.availableTags" :key="tag"
      :class="['tag-filter', { active: store.filters.tags.includes(tag) }]"
      @click="store.toggleTagFilter(tag); store.fetchProtocols(1)">
      {{ tag }}
    </button>
    <button v-if="store.filters.tags.length" class="tag-clear" @click="store.filters.tags = []; store.fetchProtocols(1)">
      ✕ Effacer
    </button>
  </div>

  <!-- Loading / empty -->
  <div v-if="store.loading" class="loading-state">Chargement…</div>

  <AppEmptyState v-else-if="!store.protocols.length && !store.loading"
    icon="protocols"
    :message="store.filters.search || store.filters.category ? 'Aucun résultat.' : 'Aucun protocole pour le moment.'"
    :description="store.filters.archived ? '' : 'Créez votre premier protocole ou importez depuis JSON.'" />

  <!-- Grid view -->
  <div v-else-if="viewMode === 'grid'" class="protocols-grid">
    <ProtocolCard v-for="p in store.protocols" :key="p.id" :protocol="p"
      @open="onOpen" @edit="onEdit" @archive="onArchive" @duplicate="onDuplicate" @delete="onDelete" />
  </div>

  <!-- List view -->
  <div v-else class="table-card">
    <table class="table">
      <thead>
        <tr>
          <th>Nom</th><th>Catégorie</th><th>Étapes</th><th>Utilisations</th><th>Tags</th><th>Modifié</th><th></th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="p in store.protocols" :key="p.id" class="clickable-row" @click="onOpen(p)">
          <td>
            <div class="list-name">{{ p.name }}</div>
            <div v-if="p.description" class="list-desc">{{ p.description.slice(0, 80) }}{{ p.description.length > 80 ? '…' : '' }}</div>
          </td>
          <td>
            <AppBadge v-if="p.category" variant="blue">{{ p.category }}</AppBadge>
            <span v-else class="text-muted">—</span>
          </td>
          <td class="text-muted text-sm text-center">{{ (p as any).step_count ?? '—' }}</td>
          <td class="text-center">
            <span v-if="p.usage_count" class="usage-chip">{{ p.usage_count }}</span>
            <span v-else class="text-muted">0</span>
          </td>
          <td>
            <div class="list-tags">
              <span v-for="t in (p.tags || []).slice(0, 3)" :key="t" class="tag-sm">{{ t }}</span>
              <span v-if="(p.tags?.length ?? 0) > 3" class="tag-sm tag-more">+{{ (p.tags?.length ?? 0) - 3 }}</span>
            </div>
          </td>
          <td class="text-muted text-sm text-nowrap">
            {{ new Date(p.updated_at).toLocaleDateString(locale === 'fr' ? 'fr-FR' : 'en-US') }}
          </td>
          <td>
            <div class="cell-actions" @click.stop>
              <button class="action-btn" @click="onEdit(p)" title="Modifier">✏️</button>
              <button class="action-btn" @click="onDuplicate(p)" title="Dupliquer">📋</button>
              <button class="action-btn action-danger" @click="onDelete(p)" title="Supprimer">🗑</button>
            </div>
          </td>
        </tr>
      </tbody>
    </table>
  </div>

  <!-- Pagination -->
  <div v-if="store.pages > 1" class="pagination">
    <button class="page-btn" :disabled="store.page <= 1" @click="store.fetchProtocols(store.page - 1)">←</button>
    <span class="text-muted text-sm">{{ store.page }} / {{ store.pages }}</span>
    <button class="page-btn" :disabled="store.page >= store.pages" @click="store.fetchProtocols(store.page + 1)">→</button>
  </div>

  <!-- Modals -->
  <ProtocolModal :open="showModal" :edit-protocol="editProtocol"
    @close="showModal = false"
    @saved="onSaved" />

  <ProtocolPreview :open="showPreview" :protocol="previewProtocol"
    @close="showPreview = false"
    @edit="p => { showPreview = false; editProtocol = p; showModal = true }"
    @link="p => { openLink(p) }" />

  <ProtocolImportModal :open="showImport"
    @close="showImport = false"
    @imported="() => { showImport = false; store.fetchProtocols(1); store.fetchMeta() }" />

  <!-- Link to experiment modal -->
  <AppModal :open="showLinkModal" title="Lier à une expérience" width="480px" @close="showLinkModal = false">
    <div v-if="linkProtocol">
      <p class="link-hint">
        Sélectionnez l'expérience à lier au protocole <strong>« {{ linkProtocol.name }} »</strong>.
        Le compteur d'utilisation sera incrémenté.
      </p>
      <select v-model="selectedExpId" class="input" style="margin-top:8px">
        <option value="">— Choisir une expérience —</option>
        <option v-for="e in experiments" :key="e.id" :value="e.id">{{ e.title }}</option>
      </select>
      <div v-if="linkError" class="form-error" style="margin-top:10px">{{ linkError }}</div>
      <div class="form-footer" style="margin-top:16px">
        <button class="btn btn-ghost" @click="showLinkModal = false">Annuler</button>
        <button class="btn btn-blue" :disabled="!selectedExpId || linkLoading" @click="confirmLink">
          {{ linkLoading ? '…' : 'Lier' }}
        </button>
      </div>
    </div>
  </AppModal>
</div>
</template>

<style scoped>
.filters-bar { display:flex; gap:10px; align-items:center; margin-bottom:12px; flex-wrap:wrap }
.search-wrap { flex:1; min-width:220px; display:flex; align-items:center; gap:8px; background:var(--surface); border:1px solid var(--border); border-radius:8px; padding:8px 12px }
.search-wrap:focus-within { border-color:var(--cyan) }
.search-icon { color:var(--muted); font-size:14px }
.search-input { background:transparent; border:none; color:var(--text); width:100%; outline:none; font-size:13px; font-family:inherit }
.search-input::placeholder { color:var(--muted) }
.clear-btn { background:transparent; border:none; color:var(--muted); cursor:pointer; font-size:16px; line-height:1; padding:0 }
.filter-select { background:var(--surface); border:1px solid var(--border); border-radius:8px; padding:8px 12px; color:var(--text); font-size:13px; cursor:pointer }
.archive-toggle { display:flex; align-items:center }
.toggle-label { display:flex; align-items:center; gap:6px; cursor:pointer; font-size:13px; color:var(--text2) }
.toggle-input { accent-color:var(--cyan) }
.view-btns { display:flex; gap:4px }
.view-btn { background:var(--surface); border:1px solid var(--border); border-radius:6px; padding:7px 10px; cursor:pointer; font-size:16px; color:var(--text2); transition:.15s }
.view-btn.active { background:var(--cyan-dim); border-color:var(--cyan); color:var(--cyan) }
.tags-filter-bar { display:flex; gap:6px; align-items:center; flex-wrap:wrap; margin-bottom:16px }
.tags-label { font-size:12px; color:var(--muted); font-weight:600 }
.tag-filter { background:var(--surface); border:1px solid var(--border); border-radius:20px; padding:4px 12px; font-size:12px; color:var(--text2); cursor:pointer; transition:.15s; font-family:inherit }
.tag-filter:hover { border-color:var(--cyan); color:var(--cyan) }
.tag-filter.active { background:var(--cyan-dim); border-color:var(--cyan); color:var(--cyan) }
.tag-clear { background:transparent; border:1px solid var(--border); border-radius:20px; padding:4px 10px; font-size:11px; color:var(--muted); cursor:pointer; font-family:inherit }
.protocols-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(280px,1fr)); gap:14px }
.table-card { background:var(--surface); border:1px solid var(--border); border-radius:12px; overflow:hidden }
.clickable-row { cursor:pointer }
.clickable-row:hover td { background:var(--surface2) }
.list-name { font-weight:600; font-size:13px }
.list-desc { font-size:11px; color:var(--muted); margin-top:2px }
.text-muted { color:var(--text2) }
.text-sm { font-size:12px }
.text-center { text-align:center }
.text-nowrap { white-space:nowrap }
.usage-chip { background:var(--cyan-dim); color:var(--cyan); font-size:12px; padding:2px 8px; border-radius:12px; font-weight:600 }
.list-tags { display:flex; gap:4px; flex-wrap:wrap }
.tag-sm { font-size:10px; background:var(--surface2); color:var(--text2); padding:2px 7px; border-radius:10px }
.tag-more { border:1px solid var(--border) }
.cell-actions { display:flex; gap:4px }
.action-btn { background:transparent; border:1px solid var(--border); border-radius:6px; padding:4px 8px; cursor:pointer; font-size:13px; transition:.15s }
.action-btn:hover { background:var(--surface2) }
.action-danger:hover { border-color:var(--red); background:rgba(255,59,59,.1) }
.loading-state { text-align:center; color:var(--muted); padding:48px; font-size:14px }
.pagination { display:flex; align-items:center; justify-content:center; gap:12px; margin-top:16px }
.page-btn { background:var(--surface); border:1px solid var(--border); color:var(--text); padding:6px 14px; border-radius:6px; cursor:pointer }
.page-btn:disabled { opacity:.4; cursor:not-allowed }
.input { background:var(--surface2); border:1px solid var(--border); border-radius:8px; padding:9px 12px; color:var(--text); font-size:13px; font-family:inherit; width:100%; box-sizing:border-box }
.input:focus { outline:none; border-color:var(--cyan) }
.link-hint { font-size:13px; color:var(--text2); line-height:1.5; margin:0 }
.form-error { background:rgba(255,59,59,.1); border:1px solid var(--red); border-radius:6px; padding:8px 12px; color:var(--red); font-size:13px }
.form-footer { display:flex; justify-content:flex-end; gap:8px }
</style>
