<script setup lang="ts">
import type { Animal } from '~/types'
const { t } = useI18n()
const { fmtDate, fmtDateTime } = useI18nDate()
const props = defineProps<{ open: boolean; animal: Animal | null }>()
const emit = defineEmits<{ close: []; edit: [a: Animal]; updated: [a: Animal] }>()
const store = useAnimalsStore()

type Tab = 'fiche' | 'notes' | 'historique'
const activeTab = ref<Tab>('fiche')
const noteText = ref(''); const noteLevel = ref('info'); const savingNote = ref(false)

watch(() => props.open, v => { if (v) activeTab.value = 'fiche' })

function formatDate(d: string | null | undefined) {
  return fmtDate(d, { day: '2-digit', month: 'short', year: 'numeric' })
}

function formatDatetime(d: string | null | undefined) {
  return fmtDateTime(d)
}

function levelVariant(l: string) {
  return l === 'critique' ? 'red' : l === 'warning' ? 'yellow' : 'blue'
}

async function addNote() {
  if (!noteText.value.trim() || !props.animal) return
  savingNote.value = true
  try {
    const updated = await store.addAnimalNote(props.animal.id, noteText.value.trim(), noteLevel.value)
    emit('updated', updated); noteText.value = ''
  } finally { savingNote.value = false }
}

async function resolveNote(time: string) {
  if (!props.animal) return
  const updated = await store.resolveAnimalNote(props.animal.id, time)
  emit('updated', updated)
}

function statusVariant(s: string) {
  const m: Record<string, string> = { 'Vivant': 'green', 'Euthanasié': 'red', 'Décédé': 'grey', 'Transféré': 'blue' }
  return m[s] || 'grey'
}
function trackingVariant(s: string) {
  if (['Disponible', 'Génotype confirmé'].includes(s)) return 'green'
  if (['En expérience', 'Réservé'].includes(s)) return 'blue'
  if (['À sevrer', 'À génotyper'].includes(s)) return 'yellow'
  return 'grey'
}

const STATUS_MAP = computed((): Record<string, string> => ({
  'Vivant': t('anim_st_alive'),
  'Euthanasié': t('anim_st_euthanised'),
  'Décédé': t('anim_st_dead'),
  'Transféré': t('anim_st_transferred'),
  'Perdu': t('anim_st_lost'),
  'Exclu': t('anim_st_excluded'),
}))

const TRACKING_MAP = computed((): Record<string, string> => ({
  'Nouveau-né': t('anim_ts_newborn'),
  'À sevrer': t('anim_ts_wean'),
  'ID à attribuer': t('anim_ts_id_needed'),
  'Sevré': t('anim_ts_weaned'),
  'À génotyper': t('anim_ts_geno_needed'),
  'Génotypage en cours': t('anim_ts_geno_progress'),
  'Génotype confirmé': t('anim_ts_geno_confirmed'),
  'Disponible': t('anim_ts_available'),
  'Réservé': t('anim_ts_reserved'),
  'En expérience': t('anim_ts_experiment'),
  'Suivi terminé': t('anim_ts_done'),
}))

const SPECIES_MAP = computed((): Record<string, string> => ({
  'Souris': t('anim_sp_souris'),
  'Rat': t('anim_sp_rat'),
  'Zebrafish': t('anim_sp_zebrafish'),
  'Lapin': t('anim_sp_lapin'),
  'Cobaye': t('anim_sp_cobaye'),
  'Autre': t('anim_sp_other'),
}))

const SEX_MAP = computed((): Record<string, string> => ({
  'Mâle': t('anim_sex_male'),
  'Femelle': t('anim_sex_female'),
  'Inconnu': t('anim_sex_unknown'),
}))
</script>

<template>
<AppModal :open="open" :title="animal ? (animal.animal_id || animal.tmp_id || 'Animal') : ''" width="680px" @close="$emit('close')">
  <div v-if="animal">
    <div class="detail-header">
      <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
        <AppBadge :variant="statusVariant(animal.status)">{{ STATUS_MAP[animal.status] ?? animal.status }}</AppBadge>
        <AppBadge :variant="trackingVariant(animal.tracking_status)">{{ TRACKING_MAP[animal.tracking_status] ?? animal.tracking_status }}</AppBadge>
        <AppBadge variant="blue">{{ SPECIES_MAP[animal.species] ?? animal.species }}</AppBadge>
        <span v-if="animal.sex" class="text-muted text-sm">{{ SEX_MAP[animal.sex] ?? animal.sex }}</span>
      </div>
      <button class="btn btn-sm btn-outline" @click="$emit('edit', animal)">{{ t('anim_detail_edit_btn') }}</button>
    </div>

    <div class="tabs">
      <button :class="['tab-btn', { active: activeTab==='fiche' }]" @click="activeTab='fiche'">
        {{ t('anim_tab_sheet') }}
      </button>
      <button :class="['tab-btn', { active: activeTab==='notes' }]" @click="activeTab='notes'">
        {{ t('anim_tab_notes_count', { n: animal.team_notes?.length ?? 0 }) }}
      </button>
      <button :class="['tab-btn', { active: activeTab==='historique' }]" @click="activeTab='historique'">
        {{ t('anim_tab_history') }}
      </button>
    </div>

    <!-- Sheet -->
    <div v-if="activeTab==='fiche'" class="tab-content">
      <div class="info-grid">
        <div class="info-item"><label>{{ t('anim_detail_id') }}</label><span>{{ animal.animal_id || '—' }}</span></div>
        <div class="info-item"><label>{{ t('anim_detail_tmp_id') }}</label><span>{{ animal.tmp_id || '—' }}</span></div>
        <div class="info-item"><label>{{ t('anim_detail_genotype') }}</label><code v-if="animal.genotype" class="geno-code">{{ animal.genotype }}</code><span v-else>—</span></div>
        <div class="info-item"><label>{{ t('anim_detail_lineage') }}</label><span>{{ animal.lineage || '—' }}</span></div>
        <div class="info-item"><label>{{ t('anim_detail_colony') }}</label><span>{{ animal.colony || '—' }}</span></div>
        <div class="info-item"><label>{{ t('anim_detail_generation') }}</label><span>{{ animal.generation || '—' }}</span></div>
        <div class="info-item"><label>{{ t('anim_detail_cage') }}</label><code v-if="animal.cage" class="cage-code">{{ animal.cage }}</code><span v-else>—</span></div>
        <div class="info-item"><label>{{ t('anim_detail_project') }}</label><span>{{ animal.project || '—' }}</span></div>
        <div class="info-item">
          <label>{{ t('anim_detail_birth') }}</label>
          <span>{{ formatDate(animal.birth_date) }}<span v-if="animal.dob_approx" class="approx"> ~approx</span></span>
        </div>
        <div class="info-item"><label>{{ t('anim_detail_entry') }}</label><span>{{ formatDate(animal.entry_date) }}</span></div>
        <div class="info-item"><label>{{ t('anim_detail_father') }}</label><span>{{ animal.father || '—' }}</span></div>
        <div class="info-item"><label>{{ t('anim_detail_mother') }}</label><span>{{ animal.mother || '—' }}</span></div>
        <div class="info-item"><label>{{ t('anim_detail_usage') }}</label><span>{{ animal.usage || '—' }}</span></div>
        <div class="info-item"><label>{{ t('anim_detail_created_on') }}</label><span class="text-sm">{{ formatDatetime(animal.created_at) }}</span></div>
      </div>
      <div v-if="animal.notes" class="notes-block">
        <label>{{ t('anim_detail_general_notes') }}</label>
        <p>{{ animal.notes }}</p>
      </div>
    </div>

    <!-- Team notes -->
    <div v-if="activeTab==='notes'" class="tab-content">
      <div class="note-form">
        <textarea v-model="noteText" class="input textarea" rows="2" :placeholder="t('anim_detail_add_note_ph')" />
        <div class="note-form-row">
          <select v-model="noteLevel" class="input input-sm">
            <option value="info">{{ t('anim_note_info') }}</option>
            <option value="warning">{{ t('anim_note_warning') }}</option>
            <option value="critique">{{ t('anim_note_critical') }}</option>
          </select>
          <button class="btn btn-sm btn-blue" :disabled="savingNote||!noteText.trim()" @click="addNote">
            {{ savingNote ? '…' : t('anim_detail_add_btn') }}
          </button>
        </div>
      </div>
      <div v-if="!animal.team_notes?.length" class="empty-inline">{{ t('anim_detail_no_notes') }}</div>
      <div v-else class="notes-list">
        <div v-for="n in [...animal.team_notes].reverse()" :key="n.time" :class="['note-item', n.status==='resolved'?'note-resolved':'']">
          <div class="note-header">
            <AppBadge :variant="levelVariant(n.level)">{{ { critique: t('note_level_critique'), warning: t('note_level_warning'), info: t('note_level_info') }[n.level] ?? n.level }}</AppBadge>
            <span class="text-muted text-sm">{{ n.author }} · {{ formatDatetime(n.time) }}</span>
            <button v-if="n.status!=='resolved'" class="btn-micro" @click="resolveNote(n.time)">{{ t('anim_detail_resolved_btn') }}</button>
          </div>
          <p class="note-text">{{ n.text }}</p>
        </div>
      </div>
    </div>

    <!-- History -->
    <div v-if="activeTab==='historique'" class="tab-content">
      <div v-if="!animal.history?.length" class="empty-inline">{{ t('anim_detail_no_history') }}</div>
      <div v-else class="history-list">
        <div v-for="(h, i) in [...animal.history].reverse()" :key="i" class="history-item">
          <div class="history-dot"></div>
          <div>
            <div class="history-event">{{ h.event }}</div>
            <div class="text-muted text-sm">{{ h.author }} · {{ formatDatetime(h.date) }}</div>
            <div v-if="h.comment" class="text-muted text-sm">{{ h.comment }}</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</AppModal>
</template>

<style scoped>
.detail-header { display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:16px; flex-wrap:wrap; gap:8px }
.tabs { display:flex; gap:4px; border-bottom:1px solid var(--border); margin-bottom:16px }
.tab-btn { background:transparent; border:none; border-bottom:2px solid transparent; color:var(--text2); padding:8px 14px; cursor:pointer; font-size:13px; font-weight:600; font-family:inherit; transition:.15s }
.tab-btn:hover { color:var(--text) }
.tab-btn.active { color:var(--cyan); border-bottom-color:var(--cyan) }
.tab-content { min-height:200px }
.info-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(140px,1fr)); gap:10px; margin-bottom:14px }
.info-item { display:flex; flex-direction:column; gap:3px }
.info-item label { font-size:11px; color:var(--muted); text-transform:uppercase; letter-spacing:.4px }
.info-item span { font-size:13px; color:var(--text) }
.geno-code { font-family:monospace; font-size:12px; color:var(--cyan); background:var(--cyan-dim); padding:2px 6px; border-radius:4px }
.cage-code { font-family:monospace; font-size:12px; background:var(--surface2); padding:2px 6px; border-radius:4px }
.approx { font-size:11px; color:var(--orange) }
.notes-block { background:var(--surface2); border-radius:8px; padding:12px; margin-top:8px }
.notes-block label { font-size:11px; color:var(--muted); font-weight:600; text-transform:uppercase }
.notes-block p { margin:6px 0 0; font-size:13px; color:var(--text2); white-space:pre-wrap }
.note-form { display:flex; flex-direction:column; gap:8px; margin-bottom:16px; padding:12px; background:var(--surface2); border-radius:8px }
.note-form-row { display:flex; gap:8px; align-items:center }
.input { background:var(--surface2); border:1px solid var(--border); border-radius:6px; padding:8px 10px; color:var(--text); font-size:13px; font-family:inherit; width:100%; box-sizing:border-box }
.input:focus { outline:none; border-color:var(--cyan) }
.input-sm { padding:6px 10px; font-size:12px; width:auto }
.textarea { resize:vertical; min-height:60px }
.notes-list { display:flex; flex-direction:column; gap:8px }
.note-item { background:var(--surface2); border-radius:8px; padding:10px 12px }
.note-resolved { opacity:.5 }
.note-header { display:flex; align-items:center; gap:8px; margin-bottom:4px; flex-wrap:wrap }
.note-text { font-size:13px; color:var(--text); margin:0 }
.history-list { display:flex; flex-direction:column; gap:0 }
.history-item { display:flex; gap:12px; padding:8px 0; border-bottom:1px solid var(--border) }
.history-item:last-child { border-bottom:none }
.history-dot { width:8px; height:8px; border-radius:50%; background:var(--cyan); margin-top:5px; flex-shrink:0 }
.history-event { font-size:13px; font-weight:600; color:var(--text); margin-bottom:2px }
.text-muted { color:var(--text2) }
.text-sm { font-size:12px }
.empty-inline { text-align:center; color:var(--muted); padding:32px; font-size:13px }
.btn-micro { background:transparent; border:1px solid var(--green); color:var(--green); padding:2px 8px; border-radius:4px; cursor:pointer; font-size:11px; font-family:inherit; margin-left:auto }
</style>
