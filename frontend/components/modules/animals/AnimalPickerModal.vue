<script setup lang="ts">
import type { Animal } from '~/types'
const { t } = useI18n()
const props = defineProps<{ open: boolean; title?: string; addLabel?: string }>()
const emit = defineEmits<{ close: []; selected: [animals: Animal[]] }>()

const store = useAnimalsStore()

const filter = ref('')
const selected = ref<Set<string>>(new Set())

// Reset state when modal opens
watch(() => props.open, (v) => {
  if (!v) return
  selected.value = new Set()
  filter.value = ''
  // Ensure animals are loaded
  if (!store.animals.length) store.fetchAnimals()
})

const allAnimals = computed(() => store.animals)

// Client-side filtering — instant, no debounce needed
const filtered = computed(() => {
  const q = filter.value.trim().toLowerCase()
  if (!q) return allAnimals.value
  return allAnimals.value.filter(a =>
    [a.animal_id, a.tmp_id, a.species, a.genotype, a.cage, a.colony]
      .some(v => v?.toLowerCase().includes(q))
  )
})

function toggle(id: string) {
  const next = new Set(selected.value)
  if (next.has(id)) next.delete(id)
  else next.add(id)
  selected.value = next
}

function confirm() {
  if (selected.value.size === 0) return
  const animals = allAnimals.value.filter(a => selected.value.has(a.id))
  emit('selected', animals)
  selected.value = new Set()
  filter.value = ''
}

function onClose() {
  selected.value = new Set()
  filter.value = ''
  emit('close')
}

function trackingVariant(s: string) {
  if (['Disponible', 'Genotype confirme'].includes(s)) return 'green'
  if (['En experience', 'Reserve'].includes(s)) return 'blue'
  if (['A sevrer', 'A genotyper', 'Genotypage en cours'].includes(s)) return 'yellow'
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
<AppModal :open="open" :title="props.title ?? t('picker_title')" width="600px" @close="onClose">

  <!-- Filter bar -->
  <div class="filter-bar">
    <span class="filter-icon">🔍</span>
    <input
      v-model="filter"
      class="filter-input"
      :placeholder="t('anim_search_ph')"
      autofocus
    />
    <span v-if="filter" class="filter-count">{{ filtered.length }} / {{ allAnimals.length }}</span>
    <button v-if="filter" class="clear-btn" @click="filter = ''">✕</button>
  </div>

  <!-- Loading -->
  <div v-if="store.loading" class="state-center">
    <span class="spinner"></span>
    {{ t('picker_searching') }}
  </div>

  <!-- Empty -->
  <div v-else-if="!allAnimals.length" class="state-center">
    {{ t('general_no_results') }}
  </div>

  <!-- List -->
  <div v-else class="selector-list">
    <div
      v-for="a in filtered"
      :key="a.id"
      :class="['selector-item', { 'selector-item--on': selected.has(a.id) }]"
      @click="toggle(a.id)"
    >
      <!-- Checkbox -->
      <div :class="['check', { 'check--on': selected.has(a.id) }]">
        <svg v-if="selected.has(a.id)" viewBox="0 0 12 12" width="12" height="12"><path d="M2 6l3 3 5-5" stroke="currentColor" stroke-width="1.8" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>
      </div>

      <!-- Info -->
      <div class="item-info">
        <span class="item-id">{{ a.animal_id || a.tmp_id || a.id.slice(0, 8) }}</span>
        <span class="item-sep">·</span>
        <span class="item-species">{{ SPECIES_MAP[a.species] ?? a.species }}</span>
        <template v-if="a.sex">
          <span class="item-sep">·</span>
          <span class="item-sex">{{ SEX_MAP[a.sex] ?? a.sex }}</span>
        </template>
        <template v-if="a.genotype">
          <span class="item-sep">·</span>
          <code class="item-geno">{{ a.genotype }}</code>
        </template>
        <template v-if="a.cage">
          <span class="item-sep">·</span>
          <span class="item-cage">🏠 {{ a.cage }}</span>
        </template>
      </div>

      <!-- Badge -->
      <AppBadge :variant="trackingVariant(a.tracking_status)" class="item-badge">
        {{ TRACKING_MAP[a.tracking_status] ?? a.tracking_status }}
      </AppBadge>
    </div>

    <div v-if="filtered.length === 0" class="state-center">{{ t('general_no_results') }}</div>
  </div>

  <!-- Footer -->
  <div class="picker-footer">
    <span v-if="selected.size > 0" class="sel-count">
      {{ t('picker_selected', { n: selected.size }) }}
    </span>
    <span v-else class="sel-hint">{{ t('picker_hint') }}</span>
    <div class="footer-actions">
      <button class="btn btn-ghost btn-sm" @click="onClose">{{ t('general_cancel') }}</button>
      <button class="btn btn-blue btn-sm" :disabled="selected.size === 0" @click="confirm">
        {{ props.addLabel ?? t('picker_add_btn') }}
      </button>
    </div>
  </div>

</AppModal>
</template>

<style scoped>
/* Filter bar */
.filter-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  background: var(--surface2);
  border: 1.5px solid var(--border);
  border-radius: 10px;
  padding: 8px 12px;
  margin-bottom: 12px;
  transition: border-color .15s;
}
.filter-bar:focus-within { border-color: var(--cyan); }
.filter-icon { color: var(--muted); font-size: 14px; flex-shrink: 0; }
.filter-input {
  flex: 1; background: transparent; border: none; outline: none;
  color: var(--text); font-size: 13px; font-family: inherit;
}
.filter-input::placeholder { color: var(--muted); }
.filter-count { font-size: 11px; color: var(--muted); flex-shrink: 0; }
.clear-btn {
  background: none; border: none; color: var(--muted);
  cursor: pointer; font-size: 14px; line-height: 1; padding: 0; flex-shrink: 0;
}
.clear-btn:hover { color: var(--text); }

/* Selector list */
.selector-list {
  display: flex;
  flex-direction: column;
  gap: 2px;
  max-height: 360px;
  overflow-y: auto;
  margin: 0 -4px;
  padding: 0 4px;
}
.selector-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 12px;
  border-radius: 8px;
  cursor: pointer;
  border: 1px solid transparent;
  transition: background .12s, border-color .12s;
  user-select: none;
}
.selector-item:hover { background: var(--surface2); }
.selector-item--on {
  background: rgba(6,182,212,.08);
  border-color: rgba(6,182,212,.3);
}

/* Checkbox */
.check {
  width: 18px; height: 18px; flex-shrink: 0;
  border-radius: 5px;
  border: 1.5px solid var(--border);
  display: flex; align-items: center; justify-content: center;
  transition: background .12s, border-color .12s;
}
.check--on {
  background: var(--cyan);
  border-color: var(--cyan);
  color: #000;
}

/* Item info */
.item-info {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 5px;
  flex-wrap: wrap;
  min-width: 0;
}
.item-id { font-weight: 700; font-size: 13px; color: var(--text); }
.item-sep { color: var(--muted); font-size: 11px; }
.item-species { font-size: 12px; color: var(--text2); }
.item-sex { font-size: 12px; color: var(--text2); }
.item-geno { font-size: 11px; color: var(--cyan); font-family: monospace; }
.item-cage { font-size: 12px; color: var(--text2); }
.item-badge { flex-shrink: 0; }

/* Footer */
.picker-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-top: 14px;
  margin-top: 12px;
  border-top: 1px solid var(--border);
  gap: 12px;
}
.footer-actions { display: flex; gap: 8px; }
.sel-count { font-size: 12px; font-weight: 600; color: var(--cyan); }
.sel-hint { font-size: 12px; color: var(--muted); }

/* States */
.state-center {
  display: flex; align-items: center; justify-content: center; gap: 8px;
  padding: 40px; color: var(--muted); font-size: 13px;
}
.spinner {
  width: 16px; height: 16px; border-radius: 50%;
  border: 2px solid var(--border); border-top-color: var(--cyan);
  animation: spin .7s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }
</style>
