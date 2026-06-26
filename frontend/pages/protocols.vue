<script setup lang="ts">
import type { Protocol } from '~/types'
const { t } = useI18n()
const { fmtDate } = useI18nDate()
const store = useProtocolsStore()
const expStore = useExperimentsStore()
const toast = useToast()
const { confirm: confirmDialog } = useConfirm()

useHead({ title: () => `${t('nav_protocols')} — NotaBene` })

// ── Modal state ──────────────────────────────────────────────────────────────
const showModal = ref(false); const editProtocol = ref<Protocol | null>(null)
const showPreview = ref(false); const previewProtocol = ref<Protocol | null>(null)
const showImport = ref(false)

// For linking protocol to experiment
const showLinkModal = ref(false); const linkProtocol = ref<Protocol | null>(null)
const experiments = ref<{ id: string; title: string }[]>([])
const selectedExpId = ref(''); const linkLoading = ref(false); const linkError = ref('')

// ── Advanced filters (OLA-1 Tarea 3.4) ───────────────────────────────────────
const advFilters = reactive({
  project_id: '',
  author: '',
  date_from: '',
  date_to: '',
  tag_search: '',
})
const showAdvanced = ref(false)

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
  const label = p.archived ? t('prot_unarchive_action') : t('prot_archive_action')
  const ok = await confirmDialog({
    title: label,
    message: `${label} « ${p.name} » ?`,
    confirmLabel: label,
    cancelLabel: t('general_cancel'),
  })
  if (!ok) return
  try {
    await store.toggleArchive(p.id)
    toast.success(p.archived ? t('prot_unarchive_msg') : t('prot_archive_msg'))
  } catch (err: any) {
    toast.error(err?.data?.detail || t('prot_archive_error'))
  }
}

async function onDuplicate(p: Protocol) {
  try {
    await store.duplicateProtocol(p.id)
    toast.success(t('prot_dup_msg'))
  } catch (err: any) {
    toast.error(err?.data?.detail || t('prot_dup_error'))
  }
}

async function onDelete(p: Protocol) {
  const ok = await confirmDialog({
    title: t('prot_delete_title'),
    message: t('prot_delete_msg', { name: p.name }),
    confirmLabel: t('general_delete'),
    cancelLabel: t('general_cancel'),
    variant: 'danger',
  })
  if (!ok) return
  try {
    await store.deleteProtocol(p.id)
    toast.success(t('prot_deleted_msg'))
  } catch (err: any) {
    toast.error(err?.data?.detail || t('prot_delete_error'))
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
    toast.success(t('prot_linked'))
  } catch (e: any) {
    linkError.value = e?.data?.detail || t('prot_link_error')
  } finally { linkLoading.value = false }
}

// ── Saved callback ────────────────────────────────────────────────────────────
function onSaved() {
  showModal.value = false
  toast.success(editProtocol.value ? t('prot_saved') : t('prot_created'))
  store.fetchMeta()
}

// ── Advanced filters client-side post-filter ─────────────────────────────────
const displayedProtocols = computed(() => {
  let list = store.protocols
  if (advFilters.date_from) {
    const from = new Date(advFilters.date_from).getTime()
    list = list.filter(p => new Date(p.created_at).getTime() >= from)
  }
  if (advFilters.date_to) {
    const to = new Date(advFilters.date_to + 'T23:59:59').getTime()
    list = list.filter(p => new Date(p.created_at).getTime() <= to)
  }
  if (advFilters.tag_search.trim()) {
    const q = advFilters.tag_search.trim().toLowerCase()
    list = list.filter(p => (p.tags ?? []).some(tag => tag.toLowerCase().includes(q)))
  }
  return list
})

onMounted(async () => {
  await Promise.all([
    store.fetchProtocols(1),
    store.fetchMeta(),
    expStore.fetchProjects(),
  ])
})
</script>

<template>
<div class="page">
  <div class="page-header">
    <div>
      <div class="page-title">{{ t('nav_protocols') }}</div>
      <div class="page-subtitle">{{ t('prot_subtitle', { n: store.total, s: store.total !== 1 ? 's' : '' }) }}</div>
    </div>
    <div class="header-actions">
      <button class="btn btn-ghost" @click="showImport = true">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" width="14" height="14"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
        {{ t('prot_import') }}
      </button>
      <button class="btn btn-blue" @click="onAdd">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" width="13" height="13"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
        {{ t('prot_new') }}
      </button>
    </div>
  </div>

  <!-- Filters bar -->
  <div class="filters-bar">
    <div class="search-wrap">
      <span class="search-icon">🔍</span>
      <input v-model="store.filters.search" class="search-input" :placeholder="t('prot_search_ph')" />
      <button v-if="store.filters.search" class="clear-btn" @click="store.filters.search = ''">×</button>
    </div>

    <select v-model="store.filters.category" class="filter-select">
      <option value="">{{ t('prot_all_cats') }}</option>
      <option v-for="cat in store.categories" :key="cat">{{ cat }}</option>
    </select>

    <div class="archive-toggle">
      <label class="toggle-label">
        <input v-model="store.filters.archived" type="checkbox" class="toggle-input" />
        <span class="toggle-text">{{ t('prot_archived_lbl') }}</span>
      </label>
    </div>

    <div class="view-btns">
      <button :class="['view-btn', { active: viewMode==='grid' }]" :title="t('prot_view_grid')" @click="viewMode='grid'">⊞</button>
      <button :class="['view-btn', { active: viewMode==='list' }]" :title="t('prot_view_list')" @click="viewMode='list'">☰</button>
    </div>
  </div>

  <!-- Advanced filters (OLA-1 Tarea 3.4) -->
  <div class="adv-toggle-row">
    <button class="adv-toggle-btn" @click="showAdvanced = !showAdvanced">
      {{ showAdvanced ? '▾' : '▸' }} {{ t('prot_adv_filters') }}
    </button>
    <span v-if="advFilters.project_id || advFilters.date_from || advFilters.date_to" class="adv-active-label">
      • Filtres actifs
    </span>
  </div>
  <div v-if="showAdvanced" class="adv-filters-bar">
    <!-- Project filter -->
    <div class="adv-field">
      <label>{{ t('prot_filter_project') }}</label>
      <select v-model="advFilters.project_id" class="filter-select">
        <option value="">{{ t('prot_all_projects') }}</option>
        <option v-for="p in expStore.projects" :key="p.id" :value="p.id">{{ p.name }}</option>
      </select>
    </div>
    <!-- Date from -->
    <div class="adv-field">
      <label>{{ t('prot_filter_date_from') }}</label>
      <input v-model="advFilters.date_from" type="date" class="filter-select" />
    </div>
    <!-- Date to -->
    <div class="adv-field">
      <label>{{ t('prot_filter_date_to') }}</label>
      <input v-model="advFilters.date_to" type="date" class="filter-select" />
    </div>
    <!-- Tag search -->
    <div class="adv-field">
      <label>Tags</label>
      <input v-model="advFilters.tag_search" class="filter-select" :placeholder="t('prot_filter_tags_ph')" />
    </div>
  </div>

  <!-- Tag filters -->
  <div v-if="store.availableTags.length" class="tags-filter-bar">
    <span class="tags-label">{{ t('prot_tags_label') }}</span>
    <button v-for="tag in store.availableTags" :key="tag"
      :class="['tag-filter', { active: store.filters.tags.includes(tag) }]"
      @click="store.toggleTagFilter(tag); store.fetchProtocols(1)">
      {{ tag }}
    </button>
    <button v-if="store.filters.tags.length" class="tag-clear" @click="store.filters.tags = []; store.fetchProtocols(1)">
      {{ t('prot_tags_clear') }}
    </button>
  </div>

  <!-- Loading / empty -->
  <div v-if="store.loading" class="loading-state">{{ t('prot_loading') }}</div>

  <AppEmptyState v-else-if="!displayedProtocols.length && !store.loading"
    icon="protocols"
    :message="store.filters.search || store.filters.category ? t('prot_no_results') : t('prot_empty')"
    :description="store.filters.archived ? '' : t('prot_empty_desc')" />

  <!-- Grid view -->
  <div v-else-if="viewMode === 'grid'" class="protocols-grid">
    <ProtocolCard v-for="p in displayedProtocols" :key="p.id" :protocol="p"
      @open="onOpen" @edit="onEdit" @archive="onArchive" @duplicate="onDuplicate" @delete="onDelete" />
  </div>

  <!-- List view -->
  <div v-else class="table-card">
    <table class="table">
      <thead>
        <tr>
          <th>{{ t('prot_col_name') }}</th><th>{{ t('prot_col_cat') }}</th><th>{{ t('prot_col_steps') }}</th><th>{{ t('prot_col_uses') }}</th><th>{{ t('prot_col_tags') }}</th><th>{{ t('prot_col_modified') }}</th><th></th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="p in displayedProtocols" :key="p.id" class="clickable-row" @click="onOpen(p)">
          <td :data-label="t('prot_col_name')">
            <div class="list-name">{{ p.name }}</div>
            <div v-if="p.description" class="list-desc">{{ p.description.slice(0, 80) }}{{ p.description.length > 80 ? '…' : '' }}</div>
          </td>
          <td :data-label="t('prot_col_cat')">
            <AppBadge v-if="p.category" variant="blue">{{ p.category }}</AppBadge>
            <span v-else class="text-muted">—</span>
          </td>
          <td :data-label="t('prot_col_steps')" class="text-muted text-sm text-center">{{ (p as any).step_count ?? '—' }}</td>
          <td :data-label="t('prot_col_uses')" class="text-center">
            <span v-if="p.usage_count" class="usage-chip">{{ p.usage_count }}</span>
            <span v-else class="text-muted">0</span>
          </td>
          <td :data-label="t('prot_col_tags')">
            <div class="list-tags">
              <span v-for="tag in (p.tags || []).slice(0, 3)" :key="tag" class="tag-sm">{{ tag }}</span>
              <span v-if="(p.tags?.length ?? 0) > 3" class="tag-sm tag-more">+{{ (p.tags?.length ?? 0) - 3 }}</span>
            </div>
          </td>
          <td :data-label="t('prot_col_modified')" class="text-muted text-sm text-nowrap">
            {{ fmtDate(p.updated_at) }}
          </td>
          <td :data-label="t('general_actions')">
            <div class="cell-actions" @click.stop>
              <button class="action-btn" @click="onEdit(p)" :title="t('general_edit')">✏️</button>
              <button class="action-btn" @click="onDuplicate(p)" :title="t('prot_dup_action')">📋</button>
              <button class="action-btn action-danger" @click="onDelete(p)" :title="t('general_delete')">🗑</button>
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
  <AppModal :open="showLinkModal" :title="t('prot_link_exp')" width="480px" @close="showLinkModal = false">
    <div v-if="linkProtocol">
      <p class="link-hint">{{ t('prot_link_hint', { name: linkProtocol.name }) }}</p>
      <select v-model="selectedExpId" class="input" style="margin-top:8px">
        <option value="">{{ t('prot_link_choose') }}</option>
        <option v-for="e in experiments" :key="e.id" :value="e.id">{{ e.title }}</option>
      </select>
      <div v-if="linkError" class="form-error" style="margin-top:10px">{{ linkError }}</div>
      <div class="form-footer" style="margin-top:16px">
        <button class="btn btn-ghost" @click="showLinkModal = false">{{ t('general_cancel') }}</button>
        <button class="btn btn-blue" :disabled="!selectedExpId || linkLoading" @click="confirmLink">
          {{ linkLoading ? '…' : t('prot_link_btn') }}
        </button>
      </div>
    </div>
  </AppModal>
</div>
</template>

<style scoped>
@media (max-width: 768px) {
  .table { display: block; }
  .table thead { display: none; }
  .table tbody tr {
    display: block;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 12px 16px;
    margin-bottom: 10px;
    cursor: pointer;
  }
  .table tbody tr:hover { border-color: var(--border2); }
  .table tbody td {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 5px 0;
    border: none !important;
    gap: 8px;
  }
  .table tbody td:not(:last-child) {
    border-bottom: 1px solid rgba(0,212,255,0.06) !important;
    padding-bottom: 8px;
    margin-bottom: 2px;
  }
  .table tbody td::before {
    content: attr(data-label);
    font-size: 10px;
    color: var(--muted);
    text-transform: uppercase;
    font-weight: 700;
    letter-spacing: 0.05em;
    flex-shrink: 0;
    min-width: 80px;
  }
  .list-desc { display: none; }
  .cell-actions { justify-content: flex-end; }
}
</style>

<style scoped>
.filters-bar { display:flex; gap:10px; align-items:center; margin-bottom:16px; flex-wrap:wrap }
.search-wrap { flex:1; min-width:240px; display:flex; align-items:center; gap:8px; background:var(--surface2); border:1.5px solid var(--border2); border-radius:8px; padding:8px 14px; transition:border-color .15s, box-shadow .15s }
.search-wrap:focus-within { border-color:var(--cyan); box-shadow:0 0 0 3px var(--cyan-soft) }
.search-icon { color:var(--muted); font-size:14px; flex-shrink:0 }
.search-input { background:transparent; border:none; color:var(--text); width:100%; outline:none; font-size:13px; font-family:inherit }
.search-input::placeholder { color:var(--muted) }
.clear-btn { background:transparent; border:none; color:var(--muted); cursor:pointer; font-size:16px; line-height:1; padding:0 }
.filter-select { background:var(--surface2); border:1.5px solid var(--border2); border-radius:8px; padding:7px 12px; color:var(--text); font-size:13px; cursor:pointer; transition:border-color .15s }
.filter-select:hover { border-color:var(--border3) }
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
.adv-toggle-row { display:flex; align-items:center; gap:8px; margin-bottom:8px }
.adv-toggle-btn { background:transparent; border:none; color:var(--text2); font-size:12px; font-family:inherit; cursor:pointer; padding:4px 0 }
.adv-toggle-btn:hover { color:var(--cyan) }
.adv-active-label { font-size:11px; color:var(--cyan); font-weight:600 }
.adv-filters-bar { display:flex; gap:10px; flex-wrap:wrap; margin-bottom:14px; padding:12px 14px; background:var(--surface); border:1px solid var(--border); border-radius:8px }
.adv-field { display:flex; flex-direction:column; gap:4px }
.adv-field label { font-size:11px; color:var(--muted); font-weight:600; text-transform:uppercase; letter-spacing:.3px }
</style>
