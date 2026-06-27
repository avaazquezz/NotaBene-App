<script setup lang="ts">
import type { Animal } from '~/types'
const { t } = useI18n()
const props = defineProps<{ open: boolean; title?: string; addLabel?: string }>()
const emit = defineEmits<{ close: []; selected: [animals: Animal[]] }>()

const { $api } = useNuxtApp()
const api = $api as ReturnType<typeof $fetch.create>

const search = ref(''); const results = ref<Animal[]>([]); const loading = ref(false)
const selected = ref<Set<string>>(new Set())

let timer: ReturnType<typeof setTimeout> | null = null
watch(search, () => {
  if (timer) clearTimeout(timer)
  timer = setTimeout(doSearch, 300)
})

async function doSearch() {
  if (!search.value.trim()) { results.value = []; return }
  loading.value = true
  try {
    const res = await api<{ items: Animal[] }>(`/api/animals?search=${encodeURIComponent(search.value)}&limit=20`)
    results.value = res.items
  } finally { loading.value = false }
}

function toggle(id: string) {
  if (selected.value.has(id)) selected.value.delete(id)
  else selected.value.add(id)
}

function confirm() {
  if (selected.value.size === 0) return
  const animals = results.value.filter(a => selected.value.has(a.id))
  emit('selected', animals)
  selected.value = new Set(); search.value = ''; results.value = []
}

function onClose() {
  selected.value = new Set(); search.value = ''; results.value = []
  emit('close')
}

function trackingVariant(s: string) {
  if (['Disponible', 'Genotype confirme'].includes(s)) return 'green'
  if (['En experience', 'Reserve'].includes(s)) return 'blue'
  return 'grey'
}

const SPECIES_MAP = computed<Record<string, string>>(() => ({
  'Souris':    t('anim_sp_souris'),
  'Rat':       t('anim_sp_rat'),
  'Zebrafish': t('anim_sp_zebrafish'),
  'Lapin':     t('anim_sp_lapin'),
  'Cobaye':    t('anim_sp_cobaye'),
  'Autre':     t('anim_sp_other'),
}))

const SEX_MAP = computed<Record<string, string>>(() => ({
  'Mâle':    t('anim_sex_male'),
  'Femelle': t('anim_sex_female'),
  'Inconnu': t('anim_sex_unknown'),
}))

const TRACKING_MAP = computed<Record<string, string>>(() => ({
  'Nouveau-ne':          t('anim_ts_newborn'),
  'A sevrer':            t('anim_ts_wean'),
  'ID a attribuer':      t('anim_ts_id_needed'),
  'Sevre':               t('anim_ts_weaned'),
  'A genotyper':         t('anim_ts_geno_needed'),
  'Genotypage en cours': t('anim_ts_geno_progress'),
  'Genotype confirme':   t('anim_ts_geno_confirmed'),
  'Disponible':          t('anim_ts_available'),
  'Reserve':             t('anim_ts_reserved'),
  'En experience':       t('anim_ts_experiment'),
  'Suivi termine':       t('anim_ts_done'),
}))
</script>

<template>
<AppModal :open="open" :title="props.title ?? t('picker_title')" width="580px" @close="onClose">
  <div class="picker-search">
    <input v-model="search" class="input" :placeholder="t('anim_search_ph')" autofocus />
  </div>
  <div v-if="loading" class="loading-state">{{ t('picker_searching') }}</div>
  <div v-else-if="search && !results.length" class="empty-inline">{{ t('general_no_results') }}</div>
  <div v-else-if="!search" class="empty-inline">{{ t('picker_hint') }}</div>
  <div v-else class="results-list">
    <div v-for="a in results" :key="a.id"
      :class="['result-item', { selected: selected.has(a.id) }]"
      @click="toggle(a.id)">
      <div class="result-check">
        <span v-if="selected.has(a.id)" class="check-on">✓</span>
        <span v-else class="check-off"></span>
      </div>
      <div class="result-info">
        <div class="result-id">{{ a.animal_id || a.tmp_id || a.id.slice(0,8) }}</div>
        <div class="result-meta">
          <span>{{ SPECIES_MAP[a.species] ?? a.species }}</span>
          <span v-if="a.sex"> · {{ SEX_MAP[a.sex] ?? a.sex }}</span>
          <span v-if="a.genotype"> · <code>{{ a.genotype }}</code></span>
          <span v-if="a.cage"> · 🏠{{ a.cage }}</span>
        </div>
      </div>
      <AppBadge :variant="trackingVariant(a.tracking_status)">{{ TRACKING_MAP[a.tracking_status] ?? a.tracking_status }}</AppBadge>
    </div>
  </div>
  <div v-if="selected.size > 0" class="selection-footer">
    <span class="text-muted text-sm">{{ t('picker_selected', { n: selected.size }) }}</span>
    <button class="btn btn-blue btn-sm" @click="confirm">{{ props.addLabel ?? t('picker_add_btn') }}</button>
  </div>
  <template #footer>
    <button class="btn btn-ghost" @click="onClose">{{ t('general_close') }}</button>
  </template>
</AppModal>
</template>

<style scoped>
.picker-search { margin-bottom:12px }
.input { background:var(--surface2); border:1px solid var(--border); border-radius:6px; padding:8px 10px; color:var(--text); font-size:13px; font-family:inherit; width:100%; box-sizing:border-box }
.input:focus { outline:none; border-color:var(--cyan) }
.loading-state, .empty-inline { text-align:center; color:var(--muted); padding:32px; font-size:13px }
.results-list { display:flex; flex-direction:column; gap:4px; max-height:320px; overflow-y:auto }
.result-item { display:flex; align-items:center; gap:10px; padding:8px 10px; border-radius:8px; cursor:pointer; border:1px solid transparent; transition:.15s }
.result-item:hover { background:var(--surface2) }
.result-item.selected { background:var(--cyan-dim); border-color:var(--cyan) }
.result-check { width:20px; height:20px; border-radius:50%; border:2px solid var(--border); display:flex; align-items:center; justify-content:center; flex-shrink:0 }
.result-item.selected .result-check { background:var(--cyan); border-color:var(--cyan) }
.check-on { color:#000; font-size:12px; font-weight:700 }
.result-info { flex:1 }
.result-id { font-weight:600; font-size:13px }
.result-meta { font-size:12px; color:var(--text2) }
.result-meta code { font-family:monospace; font-size:11px; color:var(--cyan) }
.selection-footer { display:flex; justify-content:space-between; align-items:center; margin-top:12px; padding-top:12px; border-top:1px solid var(--border) }
.text-muted { color:var(--text2) }
.text-sm { font-size:12px }
</style>
