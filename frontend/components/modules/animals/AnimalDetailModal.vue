<script setup lang="ts">
import type { Animal } from '~/types'
const props = defineProps<{ open: boolean; animal: Animal | null }>()
const emit = defineEmits<{ close: []; edit: [a: Animal]; updated: [a: Animal] }>()
const store = useAnimalsStore()
const { locale } = useI18n()

type Tab = 'fiche' | 'notes' | 'historique'
const activeTab = ref<Tab>('fiche')
const noteText = ref(''); const noteLevel = ref('info'); const savingNote = ref(false)

watch(() => props.open, v => { if (v) activeTab.value = 'fiche' })

function formatDate(d: string | null | undefined) {
  if (!d) return '—'
  return new Date(d).toLocaleDateString(locale.value === 'fr' ? 'fr-FR' : 'en-US')
}

function formatDatetime(d: string | null | undefined) {
  if (!d) return '—'
  return new Date(d).toLocaleString(locale.value === 'fr' ? 'fr-FR' : 'en-US')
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
</script>

<template>
<AppModal :open="open" :title="animal ? (animal.animal_id || animal.tmp_id || 'Animal') : ''" width="680px" @close="$emit('close')">
  <div v-if="animal">
    <div class="detail-header">
      <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
        <AppBadge :variant="statusVariant(animal.status)">{{ animal.status }}</AppBadge>
        <AppBadge :variant="trackingVariant(animal.tracking_status)">{{ animal.tracking_status }}</AppBadge>
        <AppBadge variant="blue">{{ animal.species }}</AppBadge>
        <span v-if="animal.sex" class="text-muted text-sm">{{ animal.sex }}</span>
      </div>
      <button class="btn btn-sm btn-outline" @click="$emit('edit', animal)">✏️ Modifier</button>
    </div>

    <div class="tabs">
      <button v-for="tab in (['fiche','notes','historique'] as Tab[])" :key="tab"
        :class="['tab-btn', { active: activeTab===tab }]"
        @click="activeTab=tab">
        {{ tab === 'fiche' ? '🐾 Fiche' : tab === 'notes' ? `📝 Notes (${animal.team_notes?.length??0})` : '🕐 Historique' }}
      </button>
    </div>

    <!-- Fiche -->
    <div v-if="activeTab==='fiche'" class="tab-content">
      <div class="info-grid">
        <div class="info-item"><label>ID animal</label><span>{{ animal.animal_id || '—' }}</span></div>
        <div class="info-item"><label>ID temporaire</label><span>{{ animal.tmp_id || '—' }}</span></div>
        <div class="info-item"><label>Génotype</label><code v-if="animal.genotype" class="geno-code">{{ animal.genotype }}</code><span v-else>—</span></div>
        <div class="info-item"><label>Lignée</label><span>{{ animal.lineage || '—' }}</span></div>
        <div class="info-item"><label>Colonie</label><span>{{ animal.colony || '—' }}</span></div>
        <div class="info-item"><label>Génération</label><span>{{ animal.generation || '—' }}</span></div>
        <div class="info-item"><label>Cage</label><code v-if="animal.cage" class="cage-code">{{ animal.cage }}</code><span v-else>—</span></div>
        <div class="info-item"><label>Projet</label><span>{{ animal.project || '—' }}</span></div>
        <div class="info-item">
          <label>Naissance</label>
          <span>{{ formatDate(animal.birth_date) }}<span v-if="animal.dob_approx" class="approx"> ~approx</span></span>
        </div>
        <div class="info-item"><label>Entrée</label><span>{{ formatDate(animal.entry_date) }}</span></div>
        <div class="info-item"><label>Père</label><span>{{ animal.father || '—' }}</span></div>
        <div class="info-item"><label>Mère</label><span>{{ animal.mother || '—' }}</span></div>
        <div class="info-item"><label>Usage</label><span>{{ animal.usage || '—' }}</span></div>
        <div class="info-item"><label>Créé le</label><span class="text-sm">{{ formatDatetime(animal.created_at) }}</span></div>
      </div>
      <div v-if="animal.notes" class="notes-block">
        <label>Notes générales</label>
        <p>{{ animal.notes }}</p>
      </div>
    </div>

    <!-- Notes d'équipe -->
    <div v-if="activeTab==='notes'" class="tab-content">
      <div class="note-form">
        <textarea v-model="noteText" class="input textarea" rows="2" placeholder="Ajouter une note d'équipe…" />
        <div class="note-form-row">
          <select v-model="noteLevel" class="input input-sm">
            <option value="info">ℹ️ Info</option>
            <option value="warning">⚠️ Avertissement</option>
            <option value="critique">🔴 Critique</option>
          </select>
          <button class="btn btn-sm btn-blue" :disabled="savingNote||!noteText.trim()" @click="addNote">
            {{ savingNote ? '…' : 'Ajouter' }}
          </button>
        </div>
      </div>
      <div v-if="!animal.team_notes?.length" class="empty-inline">Aucune note d'équipe.</div>
      <div v-else class="notes-list">
        <div v-for="n in [...animal.team_notes].reverse()" :key="n.time" :class="['note-item', n.status==='resolved'?'note-resolved':'']">
          <div class="note-header">
            <AppBadge :variant="levelVariant(n.level)">{{ n.level }}</AppBadge>
            <span class="text-muted text-sm">{{ n.author }} · {{ formatDatetime(n.time) }}</span>
            <button v-if="n.status!=='resolved'" class="btn-micro" @click="resolveNote(n.time)">✓ Résolu</button>
          </div>
          <p class="note-text">{{ n.text }}</p>
        </div>
      </div>
    </div>

    <!-- Historique -->
    <div v-if="activeTab==='historique'" class="tab-content">
      <div v-if="!animal.history?.length" class="empty-inline">Aucun événement enregistré.</div>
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
