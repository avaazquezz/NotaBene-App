<!-- ─────────────────────────────────────────────────────────────────────────────
  NotaBene — Experiment Detail Page  (OLA-1 Tarea 1)
  Tabs: Protocol, Results, Reagents, Animals, Files, Discussion, History
────────────────────────────────────────────────────────────────────────────── -->
<template>
  <div class="page" v-if="exp">
    <!-- ── Header ─────────────────────────────────────────────────────────── -->
    <div class="exp-header">
      <div class="exp-header-left">
        <button class="btn btn-outline btn-sm" @click="goBack">{{ t('exp_detail_back') }}</button>
        <h1 class="exp-title">{{ exp.title }}</h1>
        <div class="exp-meta">
          <span class="badge" :class="statusBadgeClass(exp.status)">{{ statusLabel(exp.status) }}</span>
          <span class="badge badge-grey">{{ exp.type || '—' }}</span>
          <span v-if="exp.project_name" class="meta-chip">📁 {{ exp.project_name }}</span>
          <span class="meta-chip">📅 {{ formatDate(exp.created_at) }}</span>
          <span v-if="exp.tags?.length" style="display:flex;gap:3px;flex-wrap:wrap">
            <span v-for="tag in exp.tags" :key="tag" class="tag">{{ tag }}</span>
          </span>
        </div>
      </div>
      <div class="exp-header-right">
        <div class="ws-indicator" :class="wsClass" :title="wsTitle"></div>
        <select v-model="expStatus" class="status-select" @change="doStatusChange">
          <option v-for="s in STATUS_OPTIONS" :key="s.value" :value="s.value">{{ s.label }}</option>
        </select>
        <AppButton variant="blue" size="sm" @click="showEditModal = true">
          {{ t('exp_action_bar_modify') }}
        </AppButton>
        <button class="btn btn-red btn-sm" @click="confirmDelete">🗑️</button>
      </div>
    </div>

    <!-- ── Goal / Readout box ─────────────────────────────────────────────── -->
    <div v-if="exp.goal || exp.readout" class="goal-box">
      <div v-if="exp.goal"><strong>{{ t('exp_detail_objective') }}&nbsp;:</strong> {{ exp.goal }}</div>
      <div v-if="exp.readout"><strong>{{ t('exp_detail_readout') }}&nbsp;:</strong> {{ exp.readout }}</div>
    </div>

    <!-- ── Quick action bar ───────────────────────────────────────────────── -->
    <div class="action-bar">
      <span class="action-group-label">Añadir</span>
      <button class="action-btn" @click="activateTab('results')">📊 {{ t('exp_action_bar_add_result') }}</button>
      <button class="action-btn" @click="activateTab('reagents')">🧪 {{ t('exp_action_bar_add_reagent') }}</button>
      <button class="action-btn" @click="activateTab('animals')">🐭 {{ t('exp_action_bar_add_animal') }}</button>
      <button class="action-btn" @click="activateTab('results')">📝 {{ t('exp_action_bar_add_note') }}</button>
      <span class="action-divider"></span>
      <button class="action-btn action-btn--export" @click="showExportModal = true">⬇ {{ t('exp_action_bar_pdf') }}</button>
      <button class="action-btn action-btn--export" @click="showExportModal = true">⬇ {{ t('exp_action_bar_word') }}</button>
    </div>

    <!-- ── Antibodies (legacy read-only) ─────────────────────────────────── -->
    <div v-if="exp.antibodies?.length" class="detail-section">
      <h3>{{ t('exp_detail_antibodies') }}</h3>
      <table>
        <thead>
          <tr>
            <th>{{ t('exp_form_ab_type') }}</th>
            <th>{{ t('exp_ab_col_name') }}</th>
            <th>{{ t('exp_ab_col_supplier') }}</th>
            <th>{{ t('exp_ab_col_species') }}</th>
            <th>{{ t('exp_ab_col_dilution') }}</th>
            <th>{{ t('exp_ab_col_channel') }}</th>
            <th>{{ t('exp_ab_col_conditions') }}</th>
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

    <!-- ── Tabs ───────────────────────────────────────────────────────────── -->
    <div class="exp-tabs-wrap">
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
    </div>

    <!-- ── Tab Content ─────────────────────────────────────────────────────── -->
    <div class="tab-content">
      <!-- Protocol -->
      <div v-if="activeTab === 'protocol'">
        <!-- Show snapshot if available, otherwise live data -->
        <div v-if="protocolContent" class="protocol-header">
          <span v-if="exp.protocol_snapshot" class="snapshot-badge">
            {{ t('exp_protocol_snapshot_label') }}
            <span class="snapshot-hint">{{ t('exp_protocol_snapshot_notice') }}</span>
          </span>
          <button v-if="exp.linked_protocol_id" class="btn btn-outline btn-sm" @click="showProtocolEditModal = true">
            {{ t('exp_action_bar_edit_protocol') }}
          </button>
        </div>

        <ExpStepList
          v-if="exp.steps?.length"
          :steps="exp.steps"
          :exp-id="exp.id"
          @toggle="doToggleStep"
          @delete="doDeleteStep"
          @add="doAddStep"
        />
        <div v-else-if="protocolContent" class="protocol-text">
          <pre>{{ protocolContent }}</pre>
        </div>
        <div v-else class="empty">
          <h3>{{ t('exp_no_steps') }}</h3>
          <p>{{ t('exp_add_via_edit') }}</p>
        </div>

      </div>

      <!-- Results -->
      <div v-if="activeTab === 'results'">
        <div class="result-composer">
          <select v-model="newNoteType" class="filter-select">
            <option value="observation">{{ t('exp_note_type_obs') }}</option>
            <option value="resultat">{{ t('exp_note_type_result') }}</option>
            <option value="incident">{{ t('exp_note_type_incident') }}</option>
            <option value="ecart">{{ t('exp_note_type_deviation') }}</option>
            <option value="essai_rate">{{ t('exp_note_type_failed') }}</option>
          </select>
          <textarea v-model="newNoteText" rows="3" :placeholder="t('general_note_ph')"></textarea>
          <div class="composer-actions">
            <button class="btn btn-outline btn-sm" @click="startVoice">
              {{ isRecording ? t('exp_voice_recording') : t('exp_voice_btn') }}
            </button>
            <button class="btn btn-blue btn-sm" :disabled="!newNoteText.trim()" @click="doAddNote">{{ t('exp_note_save_btn') }}</button>
          </div>
          <div v-if="isRecording" class="recording-indicator">
            <span class="recording-dot"></span> {{ t('exp_voice_recording') }}
          </div>
        </div>

        <ExpNoteList :notes="exp.notes || []" @delete="doDeleteNote" />

        <!-- Figures as subsection of Results (spec 7C) -->
        <ExpFigurePanel
          :figures="exp.figures"
          :exp-id="exp.id"
          @update="doUpdateFigures"
          @update:figures="doUpdateFigures"
        />
      </div>

      <!-- Reagents (BOM) -->
      <div v-if="activeTab === 'reagents'">
        <ExpReagentTable
          :products="exp.products_used || []"
          :exp-id="exp.id"
          @save="doUpdateProducts"
        />
      </div>

      <!-- Animals -->
      <div v-if="activeTab === 'animals'">
        <ExpAnimalTable
          :animals="exp.animals_used || []"
          :exp-id="exp.id"
          @save="doUpdateAnimals"
        />
      </div>

      <!-- Files -->
      <div v-if="activeTab === 'files'">
        <ExpFileTable
          :files="exp.files || []"
          :exp-id="exp.id"
          @upload="doUploadFile"
          @delete="doDeleteFile"
        />
      </div>

      <!-- Discussion -->
      <div v-if="activeTab === 'discussion'">
        <ExpChat
          :comments="exp.comments || []"
          :exp-id="exp.id"
          @send="doAddComment"
          @delete="doDeleteComment"
        />
      </div>

      <!-- History -->
      <div v-if="activeTab === 'history'">
        <div v-if="!exp.history?.length" class="empty">
          <h3>{{ t('exp_no_history') }}</h3>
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

    <!-- ── Edit experiment modal (OLA-1) ──────────────────────────────────── -->
    <ExpEditModal
      :open="showEditModal"
      :experiment="exp"
      @close="showEditModal = false"
      @saved="onEditSaved"
    />

    <!-- ── Legacy edit modal (fallback) ──────────────────────────────────── -->
    <ExpModal
      v-if="showProtocolEditModal"
      :experiment="exp"
      @close="showProtocolEditModal = false"
      @saved="onEditSaved"
    />

    <!-- ── Export modal (OLA-2) ───────────────────────────────────────────── -->
    <ExpExportModal
      v-if="showExportModal"
      :exp-id="exp.id"
      :exp-title="exp.title"
      @close="showExportModal = false"
    />
  </div>

  <div v-else-if="store.activeExperimentLoading" class="page" style="text-align:center;padding:80px;color:var(--muted)">
    {{ t('general_loading') }}
  </div>
</template>

<script setup lang="ts">
import type { Experiment } from '~/types'
import { useWebSocket } from '~/composables/useWebSocket'
import { useWsBase } from '~/composables/useWsBase'

definePageMeta({})
const route = useRoute()
const store = useExperimentsStore()

const config = useRuntimeConfig()
const toast = useToast()
const { confirm: confirmDialog } = useConfirm()
const { t } = useI18n()
const { fmtDate, voiceLang } = useI18nDate()

const expId = computed(() => route.params.id as string)
const exp = computed(() => store.activeExperiment)
useHead({ title: () => exp.value ? `${exp.value.title} — NotaBene` : 'NotaBene' })
const activeTab = ref('protocol')
const showEditModal = ref(false)
const showProtocolEditModal = ref(false)
const showExportModal = ref(false)

const newNoteText = ref('')
const newNoteType = ref('observation')
const isRecording = ref(false)
const addingNote = ref(false)

// Show the protocol text from snapshot (preferred) or fallback to protocol_text
const protocolContent = computed(() => {
  if (exp.value?.protocol_snapshot?.steps) return exp.value.protocol_snapshot.steps
  return exp.value?.protocol_text || null
})

const STATUS_OPTIONS = computed(() => [
  { value: 'Planifiée', label: t('status_planned') },
  { value: 'En cours',  label: t('status_in_progress') },
  { value: 'Terminée',  label: t('status_completed') },
  { value: 'Suspendue', label: t('status_suspended') },
])

const TABS = computed(() => [
  { key: 'protocol',   label: t('exp_tab_protocol') },
  { key: 'results',    label: t('exp_tab_results') },
  { key: 'reagents',   label: t('exp_tab_reagents') },
  { key: 'animals',    label: t('exp_tab_animals') },
  { key: 'files',      label: t('exp_tab_files') },
  { key: 'discussion', label: t('exp_tab_discussion') },
  { key: 'history',    label: t('exp_tab_history') },
])

const expStatus = computed({
  get: () => exp.value?.status || 'Planifiée',
  set: (_v) => {},
})
const wsClass = computed(() =>
  wsStatus.value === 'connected' ? 'ws-on' : wsStatus.value === 'reconnecting' ? 'ws-reconnecting' : 'ws-off'
)
const wsTitle = computed(() => {
  if (wsStatus.value === 'connected') return t('ws_connected')
  if (wsStatus.value === 'reconnecting') return t('ws_reconnecting')
  return t('ws_disconnected')
})
const unreadComments = ref(0)

// ── WebSocket ─────────────────────────────────────────────────────────────
const { status: wsStatus, connect: wsConnect, disconnect: wsDisconnect } = useWebSocket({
  url: () => `${useWsBase()}/api/ws/experiments/${expId.value}`,
  onMessage: (data) => store.handleWsEvent(data),
  roomKey: 'experiments',
})

// ── Lifecycle ────────────────────────────────────────────────────────────
onMounted(async () => {
  await store.fetchExperiment(expId.value)
  wsConnect()
})

onUnmounted(() => {
  wsDisconnect()
  store.clearActiveExperiment()
})

// ── Actions ──────────────────────────────────────────────────────────────
function goBack() {
  store.clearActiveExperiment()
  navigateTo('/experiments')
}

function activateTab(key: string) {
  activeTab.value = key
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

function statusBadgeClass(status: string): string {
  const m: Record<string, string> = {
    'Planifiée': 'badge-blue',
    'En cours': 'badge-orange',
    'Terminée': 'badge-green',
    'Suspendue': 'badge-grey',
  }
  return m[status] || 'badge-grey'
}

async function doStatusChange() {
  if (!exp.value) return
  const sel = (document.querySelector('.status-select') as HTMLSelectElement)?.value
  if (!sel) return
  try {
    await store.changeStatus(exp.value.id, sel)
    toast.info(t('exp_status_changed', { status: statusLabel(sel) }))
  } catch {
    toast.error(t('exp_status_change_error'))
  }
}

async function confirmDelete() {
  if (!exp.value) return
  const ok = await confirmDialog({
    title: t('exp_delete_title'),
    message: t('exp_delete_msg', { title: exp.value.title }),
    confirmLabel: t('general_delete'),
    cancelLabel: t('general_cancel'),
    variant: 'danger',
  })
  if (!ok) return
  try {
    await store.deleteExperiment(exp.value.id)
    toast.success(t('exp_deleted'))
    navigateTo('/experiments')
  } catch (err: any) {
    toast.error(err?.data?.detail || t('exp_delete_error'))
  }
}

function onEditSaved(_updated?: Experiment) {
  showEditModal.value = false
  showProtocolEditModal.value = false
}

// ── Steps ────────────────────────────────────────────────────────────────
async function doToggleStep(stepId: string) {
  await store.toggleStep(expId.value, stepId)
}
async function doDeleteStep(stepId: string) {
  await store.deleteStep(expId.value, stepId)
}
async function doAddStep(description: string) {
  await store.addStep(expId.value, description)
}

// ── Notes ────────────────────────────────────────────────────────────────
async function doDeleteNote(noteId: string) {
  try {
    await store.deleteNote(expId.value, noteId)
  } catch {
    toast.error(t('exp_note_error'))
  }
}
async function doAddNote() {
  if (!newNoteText.value.trim()) return
  stopVoice()
  addingNote.value = true
  try {
    await store.addNote(expId.value, newNoteText.value, newNoteType.value)
    newNoteText.value = ''
    toast.success(t('exp_note_added'))
  } catch {
    toast.error(t('exp_note_error'))
  } finally {
    addingNote.value = false
  }
}

// ── Comments ─────────────────────────────────────────────────────────────
async function doAddComment(text: string) {
  await store.addComment(expId.value, text)
}
async function doDeleteComment(commentId: string) {
  try {
    await store.deleteComment(expId.value, commentId)
  } catch {
    toast.error(t('exp_note_error'))
  }
}

// ── Products ─────────────────────────────────────────────────────────────
async function doUpdateProducts(products: any[]) {
  try {
    await store.updateProducts(expId.value, products)
    toast.success(t('exp_reagent_save'))
  } catch {
    toast.error(t('general_error'))
  }
}

// ── Animals ──────────────────────────────────────────────────────────────
async function doUpdateAnimals(animals: any[]) {
  await store.updateAnimalsUsed(expId.value, animals)
}

// ── Figures ──────────────────────────────────────────────────────────────
async function doUpdateFigures(figures: any[]) {
  await store.updateFigures(expId.value, figures)
}

// ── Files ────────────────────────────────────────────────────────────────
async function doUploadFile(file: File) {
  await store.uploadFile(expId.value, file)
}
async function doDeleteFile(fileId: string) {
  await store.deleteFile(expId.value, fileId)
}

// ── Export ─────────────────────────────────────────────────────────────────
// Export is handled by ExpExportModal — showExportModal = true opens it

// ── Voice dictation ──────────────────────────────────────────────────────
let recognition: any = null

function startVoice() {
  if (isRecording.value) {
    stopVoice()
    return
  }

  const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition
  if (!SpeechRecognition) {
    toast.warning(t('exp_voice_unsupported'))
    return
  }

  recognition = new SpeechRecognition()
  recognition.lang = voiceLang.value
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

// ── Display helpers ──────────────────────────────────────────────────────
function formatDate(dateStr: string | undefined) {
  return fmtDate(dateStr, { day: '2-digit', month: 'short', year: 'numeric' })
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
  margin-bottom: 16px; gap: 16px; flex-wrap: wrap;
}
.exp-header-left { display: flex; flex-direction: column; gap: 8px; }
.exp-title { font-size: 22px; font-weight: 800; color: #fff; margin: 0; }
.exp-meta { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
.exp-header-right { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }

.ws-indicator {
  width: 10px; height: 10px; border-radius: 50%; margin-right: 6px;
}
.ws-on { background: var(--green); box-shadow: 0 0 6px var(--green); }
.ws-off { background: var(--red); }
.ws-reconnecting { background: var(--orange); }

.status-select {
  background: rgba(0,0,0,.3); border: 1.5px solid var(--border); border-radius: 8px;
  color: var(--text); padding: 6px 10px; font-size: 12px;
}

/* Action bar */
.action-bar {
  display: flex; gap: 6px; margin-bottom: 20px; overflow-x: auto;
  padding: 10px 12px; background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px; flex-wrap: nowrap; -webkit-overflow-scrolling: touch;
  align-items: center;
  box-shadow: 0 1px 4px rgba(0,0,0,.15);
}
.action-group-label {
  font-size: 10px; font-weight: 700; color: var(--text2);
  text-transform: uppercase; letter-spacing: .08em;
  padding-right: 4px; flex-shrink: 0;
}
.action-divider {
  width: 1px; height: 20px; background: var(--border);
  flex-shrink: 0; margin: 0 4px;
}
.action-btn {
  white-space: nowrap; padding: 6px 12px; border-radius: 8px; font-size: 12px; font-weight: 600;
  cursor: pointer; background: transparent; border: 1px solid transparent;
  color: var(--text2); transition: background .15s, border-color .15s, color .15s;
  font-family: inherit; flex-shrink: 0; display: flex; align-items: center; gap: 5px;
}
.action-btn:hover {
  background: var(--cyan-dim); border-color: rgba(6,182,212,.3); color: var(--cyan);
}
.action-btn--export {
  color: var(--muted);
}
.action-btn--export:hover {
  background: rgba(255,255,255,.05); border-color: var(--border); color: var(--text);
}

.goal-box {
  background: var(--cyan-dim); border-left: 3px solid var(--cyan);
  padding: 14px 18px; border-radius: 0 8px 8px 0; margin-bottom: 20px;
  font-size: 13px; line-height: 1.5;
}
.goal-box strong { color: var(--cyan); }

/* Protocol header */
.protocol-header {
  display: flex; align-items: center; gap: 10px; margin-bottom: 12px; flex-wrap: wrap;
}
.snapshot-badge {
  display: inline-flex; align-items: center; gap: 6px;
  background: var(--cyan-dim); color: var(--cyan); font-size: 12px; font-weight: 600;
  padding: 3px 10px; border-radius: 20px; border: 1px solid var(--cyan);
}
.snapshot-hint {
  font-weight: 400; color: var(--text2); font-size: 11px;
}

/* Tabs */
.exp-tabs-wrap {
  margin-bottom: 20px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 4px;
  display: inline-flex;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  width: 100%;
  box-sizing: border-box;
}
.exp-tabs {
  display: flex; gap: 2px; width: 100%;
}
.exp-tab {
  padding: 7px 16px; font-size: 13px; font-weight: 600; cursor: pointer;
  background: transparent; border: none; border-radius: 8px;
  color: var(--muted); transition: background .15s, color .15s;
  position: relative; white-space: nowrap; flex-shrink: 0;
}
.exp-tab:hover { color: var(--text); background: rgba(255,255,255,.05); }
.exp-tab.active {
  color: var(--cyan);
  background: rgba(6,182,212,.12);
  box-shadow: inset 0 0 0 1px rgba(6,182,212,.2);
}

.tab-badge {
  position: absolute; top: 3px; right: 3px;
  background: var(--red); color: #fff; font-size: 9px; font-weight: 800;
  padding: 1px 5px; border-radius: 8px;
  line-height: 1.4;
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

/* Badge variants */
.badge-blue { background: rgba(0,100,255,.15); color: #4da6ff; border: 1px solid rgba(0,100,255,.2); }
.badge-orange { background: rgba(255,140,0,.15); color: var(--orange); border: 1px solid rgba(255,140,0,.2); }
.badge-green { background: rgba(0,200,100,.15); color: var(--green); border: 1px solid rgba(0,200,100,.2); }
.badge-grey { background: rgba(128,128,128,.15); color: var(--text2); border: 1px solid rgba(128,128,128,.2); }

/* Meta chip */
.meta-chip {
  background: var(--surface2); color: var(--text2); border-radius: 12px;
  padding: 2px 10px; font-size: 12px;
}

/* Tag */
.tag {
  background: var(--cyan-dim); color: var(--cyan); border-radius: 10px;
  padding: 2px 8px; font-size: 11px;
}

@media (max-width: 768px) {
  .exp-header { flex-direction: column; }
  .exp-header-right { flex-wrap: wrap; }
  .action-bar { gap: 4px; }
}
</style>
