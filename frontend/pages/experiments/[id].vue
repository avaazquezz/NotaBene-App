<!-- ─────────────────────────────────────────────────────────────────────────────
  NotaBene — Experiment Detail Page
  Branch 6 — Tabs: Protocole, Résultats, Réactifs, Animaux, Fichiers, Discussion
────────────────────────────────────────────────────────────────────────────── -->
<template>
  <div class="page" v-if="exp">
    <!-- Header -->
    <div class="exp-header">
      <div class="exp-header-left">
        <button class="btn btn-outline btn-sm" @click="goBack">← Retour</button>
        <h1 class="exp-title">{{ exp.title }}</h1>
        <div class="exp-meta">
          <span class="badge badge-grey">{{ exp.type || '—' }}</span>
          <span v-if="exp.project_name" class="meta-chip">{{ exp.project_name }}</span>
          <span class="meta-chip">{{ formatDate(exp.created_at) }}</span>
          <span v-if="exp.tags?.length" style="display:flex;gap:3px;flex-wrap:wrap">
            <span v-for="t in exp.tags" :key="t" class="tag">{{ t }}</span>
          </span>
        </div>
      </div>
      <div class="exp-header-right">
        <div class="ws-indicator" :class="wsClass" :title="wsTitle"></div>
        <select v-model="expStatus" class="status-select" @change="doStatusChange">
          <option v-for="s in STATUSES" :key="s" :value="s">{{ s }}</option>
        </select>
        <button class="btn btn-outline btn-sm" @click="showEditModal = true">✏️ Modifier</button>
        <div class="dropdown-wrapper">
          <button class="btn btn-outline btn-sm" @click="exportOpen = !exportOpen">📥 Export</button>
          <div v-if="exportOpen" class="dropdown-menu">
            <button @click="doExportWord">📄 Word (.doc)</button>
            <button @click="doExportPdf">🖨️ PDF (imprimer)</button>
          </div>
        </div>
        <button class="btn btn-red btn-sm" @click="confirmDelete">🗑️</button>
      </div>
    </div>

    <!-- Goal / Readout box -->
    <div v-if="exp.goal || exp.readout" class="goal-box">
      <div v-if="exp.goal"><strong>Objectif&nbsp;:</strong> {{ exp.goal }}</div>
      <div v-if="exp.readout"><strong>Read-out&nbsp;:</strong> {{ exp.readout }}</div>
    </div>

    <!-- Antibody table (read-only) -->
    <div v-if="exp.antibodies?.length" class="detail-section">
      <h3>Anticorps</h3>
      <table>
        <thead>
          <tr>
            <th>Type</th><th>Anticorps</th><th>Fournisseur</th>
            <th>Espèce</th><th>Dilution</th><th>Canal</th><th>Conditions</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(ab, i) in exp.antibodies" :key="i">
            <td>{{ ab.type }}</td><td>{{ ab.name }}</td><td>{{ ab.supplier }}</td>
            <td>{{ ab.species }}</td><td>{{ ab.dilution }}</td>
            <td><span class="channel-dot" :style="{ background: channelColor(ab.channel) }"></span> {{ ab.channel }}</td>
            <td>{{ ab.conditions }}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Tabs -->
    <div class="exp-tabs">
      <button
        v-for="tab in TABS"
        :key="tab.key"
        class="exp-tab"
        :class="{ active: activeTab === tab.key }"
        @click="activeTab = tab.key"
      >
        {{ tab.label }}
        <span v-if="tab.key === 'discussion' && unreadComments" class="tab-badge">{{ unreadComments }}</span>
      </button>
    </div>

    <!-- Tab Content -->
    <div class="tab-content">
      <!-- Protocole -->
      <div v-if="activeTab === 'protocol'">
        <ExpStepList
          v-if="exp.steps?.length"
          :steps="exp.steps"
          :exp-id="exp.id"
          @toggle="doToggleStep"
          @delete="doDeleteStep"
          @add="doAddStep"
        />
        <div v-else-if="exp.protocol_text" class="protocol-text">
          <pre>{{ exp.protocol_text }}</pre>
        </div>
        <div v-else class="empty">
          <h3>Aucune étape définie</h3>
          <p>Ajoutez des étapes via le bouton « Modifier ».</p>
        </div>

        <!-- Figures section -->
        <ExpFigurePanel
          :figures="exp.figures"
          :exp-id="exp.id"
          @update="doUpdateFigures"
        />
      </div>

      <!-- Résultats -->
      <div v-if="activeTab === 'results'">
        <div class="result-composer">
          <select v-model="newNoteType" class="filter-select">
            <option value="observation">Observation</option>
            <option value="resultat">Résultat</option>
            <option value="incident">Incident</option>
            <option value="ecart">Écart</option>
            <option value="essai_rate">Essai raté</option>
          </select>
          <textarea v-model="newNoteText" rows="3" placeholder="Note…"></textarea>
          <div class="composer-actions">
            <button class="btn btn-outline btn-sm" @click="startVoice">🎙 Dicter</button>
            <button class="btn btn-blue btn-sm" :disabled="!newNoteText.trim()" @click="doAddNote">Enregistrer</button>
          </div>
          <div v-if="isRecording" class="recording-indicator">
            <span class="recording-dot"></span> Dictée en cours…
          </div>
        </div>

        <ExpNoteList :notes="exp.notes || []" />
      </div>

      <!-- Réactifs (BOM) -->
      <div v-if="activeTab === 'reagents'">
        <ExpReagentTable
          :products="exp.products_used || []"
          :exp-id="exp.id"
          @save="doUpdateProducts"
        />
      </div>

      <!-- Animaux -->
      <div v-if="activeTab === 'animals'">
        <ExpAnimalTable
          :animals="exp.animals_used || []"
          :exp-id="exp.id"
          @save="doUpdateAnimals"
        />
      </div>

      <!-- Fichiers -->
      <div v-if="activeTab === 'files'">
        <ExpFileTable
          :files="exp.files || []"
          :exp-id="exp.id"
          @upload="doUploadFile"
          @delete="doDeleteFile"
          @category="doUpdateFileCategory"
        />
      </div>

      <!-- Discussion -->
      <div v-if="activeTab === 'discussion'">
        <ExpChat
          :comments="exp.comments || []"
          :exp-id="exp.id"
          @send="doAddComment"
        />
      </div>

      <!-- Historique -->
      <div v-if="activeTab === 'history'">
        <div v-if="!exp.history?.length" class="empty">
          <h3>Aucun historique</h3>
        </div>
        <div v-else class="history-list">
          <div v-for="(h, i) in exp.history.slice().reverse()" :key="i" class="history-entry">
            <span class="badge" :class="historyBadge(h.event)">{{ h.event }}</span>
            <span class="history-author">{{ h.author }}</span>
            <span class="history-time">{{ h.date }}</span>
            <div v-if="h.comment" class="history-comment">{{ h.comment }}</div>
          </div>
        </div>
      </div>
    </div>

    <!-- Edit modal -->
    <ExpModal
      v-if="showEditModal"
      :experiment="exp"
      @close="showEditModal = false"
      @saved="onEditSaved"
    />
  </div>

  <div v-else-if="store.activeExperimentLoading" class="page" style="text-align:center;padding:80px;color:var(--muted)">
    Chargement…
  </div>
</template>

<script setup lang="ts">
import type { Experiment } from '~/types'
import { useWebSocket } from '~/composables/useWebSocket'

definePageMeta({ middleware: 'auth' })
const route = useRoute()
const store = useExperimentsStore()
const config = useRuntimeConfig()

const expId = computed(() => route.params.id as string)
const exp = computed(() => store.activeExperiment)
const activeTab = ref('protocol')
const showEditModal = ref(false)
const exportOpen = ref(false)

// Composer state
const newNoteText = ref('')
const newNoteType = ref('observation')
const isRecording = ref(false)

const STATUSES = ['Planifiée', 'En cours', 'Terminée', 'Suspendue']

const TABS = [
  { key: 'protocol', label: 'Protocole' },
  { key: 'results', label: 'Résultats' },
  { key: 'reagents', label: 'Réactifs' },
  { key: 'animals', label: 'Animaux' },
  { key: 'files', label: 'Fichiers' },
  { key: 'discussion', label: 'Discussion' },
  { key: 'history', label: 'Historique' },
]

// Computed
const expStatus = computed({
  get: () => exp.value?.status || 'Planifiée',
  set: (_v) => {},
})
const wsClass = computed(() =>
  wsStatus.value === 'connected' ? 'ws-on' : wsStatus.value === 'reconnecting' ? 'ws-reconnecting' : 'ws-off'
)
const wsTitle = computed(() => {
  if (wsStatus.value === 'connected') return 'WebSocket connecté'
  if (wsStatus.value === 'reconnecting') return 'Reconnexion…'
  return 'WebSocket déconnecté'
})
const unreadComments = ref(0)

// ── WebSocket (Branch 13) ─────────────────────────────────────────────────
const { status: wsStatus, connect: wsConnect, disconnect: wsDisconnect } = useWebSocket({
  url: () => {
    const wsBase = config.public.apiBase.replace(/^http/, 'ws')
    return `${wsBase}/api/ws/experiments/${expId.value}`
  },
  onMessage: (data) => store.handleWsEvent(data),
  roomKey: 'experiments',
})

// ── Lifecycle ────────────────────────────────────────────────────────────────
onMounted(async () => {
  await store.fetchExperiment(expId.value)
  wsConnect()
})

onUnmounted(() => {
  wsDisconnect()
  store.clearActiveExperiment()
})

// ── Actions ──────────────────────────────────────────────────────────────────
function goBack() {
  store.clearActiveExperiment()
  navigateTo('/experiments')
}

async function doStatusChange() {
  if (!exp.value) return
  const sel = (document.querySelector('.status-select') as HTMLSelectElement)?.value
  if (!sel) return
  await store.changeStatus(exp.value.id, sel)
}

async function confirmDelete() {
  if (!exp.value) return
  if (!confirm(`Supprimer "${exp.value.title}" ?`)) return
  await store.deleteExperiment(exp.value.id)
  navigateTo('/experiments')
}

function onEditSaved() {
  showEditModal.value = false
}

// ── Steps ────────────────────────────────────────────────────────────────────
async function doToggleStep(stepId: string) {
  await store.toggleStep(expId.value, stepId)
}
async function doDeleteStep(stepId: string) {
  await store.deleteStep(expId.value, stepId)
}
async function doAddStep(description: string) {
  await store.addStep(expId.value, description)
}

// ── Notes ────────────────────────────────────────────────────────────────────
async function doAddNote() {
  if (!newNoteText.value.trim()) return
  await store.addNote(expId.value, newNoteText.value, newNoteType.value)
  newNoteText.value = ''
}

// ── Comments ─────────────────────────────────────────────────────────────────
async function doAddComment(text: string) {
  await store.addComment(expId.value, text)
}

// ── Products ─────────────────────────────────────────────────────────────────
async function doUpdateProducts(products: any[]) {
  await store.updateProducts(expId.value, products)
}

// ── Animals ──────────────────────────────────────────────────────────────────
async function doUpdateAnimals(animals: any[]) {
  await store.updateAnimalsUsed(expId.value, animals)
}

// ── Figures ──────────────────────────────────────────────────────────────────
async function doUpdateFigures(figures: any[]) {
  await store.updateFigures(expId.value, figures)
}

// ── Files ────────────────────────────────────────────────────────────────────
async function doUploadFile(file: File) {
  await store.uploadFile(expId.value, file)
}
async function doDeleteFile(fileId: string) {
  await store.deleteFile(expId.value, fileId)
}
async function doUpdateFileCategory(fileId: string, category: string) {
  await store.updateFileCategory(expId.value, fileId, category)
}

// ── Export ───────────────────────────────────────────────────────────────────
async function doExportWord() {
  exportOpen.value = false
  if (!exp.value) return
  await store.exportWord(exp.value.id)
}

function doExportPdf() {
  exportOpen.value = false
  window.print()
}

// ── Voice dictation ──────────────────────────────────────────────────────────
let recognition: any = null

function startVoice() {
  if (isRecording.value) {
    stopVoice()
    return
  }

  const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition
  if (!SpeechRecognition) {
    alert('La reconnaissance vocale n\'est pas supportée par ce navigateur.')
    return
  }

  recognition = new SpeechRecognition()
  recognition.lang = 'fr-FR'
  recognition.interimResults = true
  recognition.continuous = true

  recognition.onresult = (event: any) => {
    let final = ''
    for (let i = 0; i < event.results.length; i++) {
      final += event.results[i][0].transcript
    }
    newNoteText.value = final
  }

  recognition.onerror = () => { stopVoice() }
  recognition.onend = () => { isRecording.value = false }

  isRecording.value = true
  recognition.start()
}

function stopVoice() {
  if (recognition) {
    recognition.stop()
    recognition = null
  }
  isRecording.value = false
}

// ── Display helpers ──────────────────────────────────────────────────────────
function formatDate(dateStr: string | undefined) {
  if (!dateStr) return '—'
  return new Date(dateStr).toLocaleDateString('fr-FR')
}

function channelColor(channel: string) {
  const m: Record<string, string> = {
    '488': '#00e676', '555': '#ffab40', '647': '#ff4d6d', '405': '#b388ff',
  }
  return m[channel] || '#888'
}

function historyBadge(event: string) {
  const m: Record<string, string> = {
    'created': 'badge-blue', 'modified': 'badge-orange',
    'status_change': 'badge-purple', 'step_toggled': 'badge-green',
  }
  return m[event] || 'badge-grey'
}
</script>

<style scoped>
.exp-header {
  display: flex; justify-content: space-between; align-items: flex-start;
  margin-bottom: 24px; gap: 16px; flex-wrap: wrap;
}
.exp-header-left { display: flex; flex-direction: column; gap: 8px; }
.exp-title { font-size: 22px; font-weight: 800; color: #fff; }
.exp-meta { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
.exp-header-right { display: flex; gap: 8px; align-items: center; }

.ws-indicator {
  width: 10px; height: 10px; border-radius: 50%; margin-right: 6px;
}
.ws-on { background: var(--green); box-shadow: 0 0 6px var(--green); }
.ws-off { background: var(--red); }

.status-select {
  background: rgba(0,0,0,.3); border: 1.5px solid var(--border); border-radius: 8px;
  color: var(--text); padding: 6px 10px; font-size: 12px;
}

.dropdown-wrapper { position: relative; }
.dropdown-menu {
  position: absolute; top: 100%; right: 0; margin-top: 4px;
  background: var(--surface2); border: 1px solid var(--border2); border-radius: 8px;
  z-index: 50; min-width: 160px;
}
.dropdown-menu button {
  display: block; width: 100%; text-align: left; padding: 8px 14px;
  background: none; border: none; color: var(--text); cursor: pointer;
  font-size: 13px;
}
.dropdown-menu button:hover { background: var(--cyan-dim); }

.goal-box {
  background: var(--cyan-dim); border-left: 3px solid var(--cyan);
  padding: 14px 18px; border-radius: 0 8px 8px 0; margin-bottom: 20px;
  font-size: 13px; line-height: 1.5;
}
.goal-box strong { color: var(--cyan); }

/* Tabs */
.exp-tabs {
  display: flex; gap: 0; border-bottom: 1px solid var(--border); margin-bottom: 20px;
}
.exp-tab {
  padding: 10px 18px; font-size: 13px; font-weight: 600; cursor: pointer;
  background: none; border: none; border-bottom: 2px solid transparent;
  color: var(--muted); transition: .15s; position: relative;
}
.exp-tab:hover { color: var(--cyan); }
.exp-tab.active { color: var(--cyan); border-bottom-color: var(--cyan); }

.tab-badge {
  position: absolute; top: 2px; right: 2px;
  background: var(--red); color: #fff; font-size: 9px; font-weight: 800;
  padding: 1px 5px; border-radius: 8px;
}

.tab-content { min-height: 300px; }

/* Results composer */
.result-composer {
  display: flex; flex-direction: column; gap: 10px;
  margin-bottom: 20px; padding: 14px;
  background: var(--surface); border: 1px solid var(--border); border-radius: 10px;
}
.result-composer textarea {
  width: 100%; padding: 10px; border: 1.5px solid var(--border); border-radius: 8px;
  background: rgba(0,0,0,.3); color: var(--text); resize: vertical; font-family: inherit;
}
.composer-actions { display: flex; gap: 8px; }
.recording-indicator {
  display: flex; align-items: center; gap: 8px;
  color: var(--red); font-weight: 700; font-size: 13px;
}
.recording-dot {
  width: 10px; height: 10px; border-radius: 50%;
  background: var(--red); animation: pulse 1s infinite;
}

/* Protocol text */
.protocol-text pre {
  background: var(--surface); border: 1px solid var(--border); border-radius: 8px;
  padding: 16px; white-space: pre-wrap; font-family: inherit; font-size: 13px;
  color: var(--text); line-height: 1.6;
}

/* Channel dot */
.channel-dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 4px; }

/* History */
.history-list { display: flex; flex-direction: column; gap: 10px; }
.history-entry {
  padding: 10px 14px; background: var(--surface); border: 1px solid var(--border);
  border-radius: 8px; display: flex; gap: 10px; align-items: center; flex-wrap: wrap;
}
.history-author { font-weight: 600; font-size: 12px; }
.history-time { font-size: 11px; color: var(--muted); }
.history-comment { width: 100%; font-size: 12px; color: var(--text2); margin-top: 4px; }

.detail-section { margin-bottom: 24px; }
.detail-section h3 { font-size: 14px; font-weight: 700; color: var(--cyan); margin-bottom: 10px; }
</style>
