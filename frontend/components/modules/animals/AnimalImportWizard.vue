<script setup lang="ts">
const { t } = useI18n()
const store = useAnimalsStore()
const toast = useToast()
const emit = defineEmits<{ close: []; imported: [count: number] }>()

// Columnas del ImportAnimal schema
const IMPORT_COLUMNS = [
  'animal_id', 'tmp_id', 'species', 'sex', 'genotype',
  'lineage', 'generation', 'colony', 'cage', 'project',
  'birth_date', 'status', 'tracking_status', 'usage', 'notes'
]

type Step = 1 | 2 | 3
const step = ref<Step>(1)

// Step 1: Upload
const csvRaw = ref('')
const csvHeaders = ref<string[]>([])
const csvRows = ref<string[][]>([])
const fileInputRef = ref<HTMLInputElement | null>(null)
const parseError = ref('')

function onFileChange(e: Event) {
  parseError.value = ''
  const file = (e.target as HTMLInputElement).files?.[0]
  if (!file) return
  const reader = new FileReader()
  reader.onload = (ev) => {
    csvRaw.value = ev.target?.result as string || ''
    parseCSV()
  }
  reader.readAsText(file, 'UTF-8')
}

function parseCSV() {
  try {
    const lines = csvRaw.value.trim().split('\n').map(l => l.trim()).filter(Boolean)
    if (lines.length < 2) { parseError.value = t('import_csv_too_few_rows'); return }
    const parseLine = (l: string) => l.split(',').map(v => v.trim().replace(/^"|"$/g, '').replace(/""/g, '"'))
    csvHeaders.value = parseLine(lines[0])
    csvRows.value = lines.slice(1).map(parseLine)
    if (csvRows.value.length > 0) step.value = 2
  } catch {
    parseError.value = t('import_csv_parse_error')
  }
}

function downloadTemplate() {
  const headers = IMPORT_COLUMNS.join(',')
  const example = ['S-2026-001', 'T-001', 'Souris', 'Mâle', '+/-', 'C57BL/6J', 'F2', 'Col1', 'C01', 'ProjetX', '2025-01-15', 'Vivant', 'Disponible', 'Recherche', 'Exemple'].join(',')
  const csv = headers + '\n' + example
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = 'template_import_animaux.csv'
  a.click()
  URL.revokeObjectURL(url)
}

// Step 2: Column mapping
const mapping = ref<Record<string, string>>({})

function initMapping() {
  const m: Record<string, string> = {}
  IMPORT_COLUMNS.forEach(col => {
    // Auto-map if header matches exactly (case-insensitive)
    const match = csvHeaders.value.find(h => h.toLowerCase() === col.toLowerCase())
    m[col] = match || ''
  })
  mapping.value = m
}

watch(() => step.value, (s) => {
  if (s === 2) initMapping()
  if (s === 3) buildPreview()
})

// Step 3: Preview + import
const previewRows = ref<Record<string, string>[]>([])
const importing = ref(false)
const importResult = ref<{ imported: number; errors: string[] } | null>(null)

function buildPreview() {
  const headerIdx: Record<string, number> = {}
  csvHeaders.value.forEach((h, i) => { headerIdx[h] = i })
  previewRows.value = csvRows.value.slice(0, 5).map(row => {
    const obj: Record<string, string> = {}
    IMPORT_COLUMNS.forEach(col => {
      const src = mapping.value[col]
      if (src && headerIdx[src] !== undefined) {
        obj[col] = row[headerIdx[src]] || ''
      }
    })
    return obj
  })
}

async function runImport() {
  importing.value = true
  importResult.value = null
  try {
    const headerIdx: Record<string, number> = {}
    csvHeaders.value.forEach((h, i) => { headerIdx[h] = i })
    const payload = csvRows.value.map(row => {
      const obj: Record<string, string | undefined> = {}
      IMPORT_COLUMNS.forEach(col => {
        const src = mapping.value[col]
        if (src && headerIdx[src] !== undefined) {
          const val = row[headerIdx[src]]
          if (val) obj[col] = val
        }
      })
      return obj
    })
    const result = await store.importAnimals(payload)
    importResult.value = result
    toast.success(t('import_success', { n: result.imported }))
    emit('imported', result.imported)
  } catch (err: any) {
    toast.error(err?.data?.detail || t('general_error'))
  } finally {
    importing.value = false
  }
}
</script>

<template>
<AppModal :open="true" :title="t('anim_import_title')" width="680px" @close="$emit('close')">
  <!-- Progress bar -->
  <div class="wizard-steps">
    <div v-for="n in [1, 2, 3]" :key="n" :class="['wizard-step', { active: step === n, done: step > n }]">
      <span class="step-num">{{ step > n ? '✓' : n }}</span>
      <span class="step-label">{{ [t('import_step1'), t('import_step2'), t('import_step3')][n-1] }}</span>
    </div>
  </div>

  <!-- Step 1: Upload -->
  <div v-if="step === 1" class="wizard-body">
    <p class="wizard-intro">{{ t('import_step1_desc') }}</p>
    <div class="upload-area" @click="fileInputRef?.click()" @dragover.prevent @drop.prevent="(e) => { const f = e.dataTransfer?.files[0]; if(f) { const inp = fileInputRef; if(inp){ const dt = new DataTransfer(); dt.items.add(f); inp.files = dt.files; onFileChange({target: inp} as any) } } }">
      <input ref="fileInputRef" type="file" accept=".csv,.txt" style="display:none" @change="onFileChange" />
      <div class="upload-icon">📂</div>
      <div class="upload-label">{{ t('import_drop_csv') }}</div>
      <div class="upload-sub">{{ t('import_csv_formats') }}</div>
    </div>
    <div v-if="parseError" class="import-error">{{ parseError }}</div>
    <div class="step-footer">
      <button class="btn btn-ghost" @click="downloadTemplate">📥 {{ t('import_download_template') }}</button>
    </div>
  </div>

  <!-- Step 2: Mapping -->
  <div v-if="step === 2" class="wizard-body">
    <p class="wizard-intro">{{ t('import_step2_desc', { rows: csvRows.length, cols: csvHeaders.length }) }}</p>
    <div class="mapping-grid">
      <template v-for="col in IMPORT_COLUMNS" :key="col">
        <label class="mapping-col">{{ col }}</label>
        <select v-model="mapping[col]" class="input mapping-select">
          <option value="">— {{ t('import_no_column') }} —</option>
          <option v-for="h in csvHeaders" :key="h" :value="h">{{ h }}</option>
        </select>
      </template>
    </div>
    <div class="step-footer">
      <button class="btn btn-ghost" @click="step = 1">← {{ t('general_back') }}</button>
      <button class="btn btn-blue" @click="step = 3">{{ t('import_preview') }} →</button>
    </div>
  </div>

  <!-- Step 3: Preview + Import -->
  <div v-if="step === 3" class="wizard-body">
    <p class="wizard-intro">{{ t('import_step3_desc', { total: csvRows.length }) }}</p>
    <div class="preview-table-wrap">
      <table class="preview-table">
        <thead>
          <tr>
            <th v-for="col in IMPORT_COLUMNS.filter(c => mapping[c])" :key="col">{{ col }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, i) in previewRows" :key="i">
            <td v-for="col in IMPORT_COLUMNS.filter(c => mapping[c])" :key="col">{{ row[col] || '—' }}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <div v-if="importResult" :class="['import-result', importResult.errors.length ? 'import-result--warn' : 'import-result--ok']">
      ✅ {{ t('import_result', { imported: importResult.imported }) }}
      <div v-if="importResult.errors.length" class="import-errors">
        <div v-for="(e, i) in importResult.errors.slice(0, 5)" :key="i" class="import-error-line">⚠️ {{ e }}</div>
        <div v-if="importResult.errors.length > 5" class="import-error-line text-muted">+{{ importResult.errors.length - 5 }} {{ t('import_more_errors') }}</div>
      </div>
    </div>
    <div class="step-footer">
      <button class="btn btn-ghost" @click="step = 2">← {{ t('general_back') }}</button>
      <button v-if="!importResult" class="btn btn-blue" :disabled="importing" @click="runImport">
        {{ importing ? t('general_loading') : t('import_run', { n: csvRows.length }) }}
      </button>
      <button v-else class="btn btn-blue" @click="$emit('close')">{{ t('import_done') }}</button>
    </div>
  </div>
</AppModal>
</template>

<style scoped>
.wizard-steps { display:flex; gap:0; margin-bottom:24px; }
.wizard-step { flex:1; display:flex; align-items:center; gap:8px; padding:10px 14px; font-size:12px; color:var(--text2); border-bottom:3px solid var(--border); position:relative; }
.wizard-step.active { color:var(--cyan); border-bottom-color:var(--cyan); font-weight:700; }
.wizard-step.done { color:var(--green); border-bottom-color:var(--green); }
.step-num { width:22px; height:22px; border-radius:50%; background:var(--surface2); display:flex; align-items:center; justify-content:center; font-size:11px; font-weight:700; flex-shrink:0; }
.wizard-step.active .step-num { background:var(--cyan); color:#fff; }
.wizard-step.done .step-num { background:var(--green); color:#fff; }
.step-label { font-size:12px; }
.wizard-body { min-height:200px; }
.wizard-intro { font-size:13px; color:var(--text2); margin-bottom:16px; }
.upload-area { border:2px dashed var(--border); border-radius:12px; padding:40px 20px; text-align:center; cursor:pointer; transition:.15s; }
.upload-area:hover { border-color:var(--cyan); background:rgba(6,182,212,0.04); }
.upload-icon { font-size:36px; margin-bottom:8px; }
.upload-label { font-size:14px; font-weight:600; color:var(--text); margin-bottom:4px; }
.upload-sub { font-size:12px; color:var(--text2); }
.mapping-grid { display:grid; grid-template-columns:150px 1fr; gap:8px 12px; align-items:center; max-height:280px; overflow-y:auto; padding-right:4px; }
.mapping-col { font-size:12px; font-weight:600; color:var(--text2); font-family:monospace; }
.mapping-select { font-size:12px; padding:6px 8px; }
.preview-table-wrap { overflow-x:auto; margin-bottom:12px; max-height:200px; overflow-y:auto; }
.preview-table { width:100%; border-collapse:collapse; font-size:12px; }
.preview-table th { background:var(--surface2); padding:6px 8px; text-align:left; border-bottom:1px solid var(--border); white-space:nowrap; font-size:11px; color:var(--text2); }
.preview-table td { padding:5px 8px; border-bottom:1px solid var(--border); color:var(--text); }
.import-result { padding:10px 14px; border-radius:8px; margin-bottom:12px; font-size:13px; }
.import-result--ok { background:rgba(34,197,94,0.1); color:var(--green); }
.import-result--warn { background:rgba(245,158,11,0.1); color:var(--orange); }
.import-errors { margin-top:6px; display:flex; flex-direction:column; gap:3px; }
.import-error-line { font-size:11px; color:var(--text2); }
.import-error { background:rgba(239,68,68,0.1); color:var(--red); border-radius:6px; padding:8px 12px; margin-top:8px; font-size:12px; }
.step-footer { display:flex; justify-content:space-between; align-items:center; margin-top:20px; padding-top:16px; border-top:1px solid var(--border); }
.input { background:var(--surface2); border:1px solid var(--border); border-radius:6px; padding:8px 10px; color:var(--text); font-size:13px; font-family:inherit; width:100%; box-sizing:border-box; }
.input:focus { outline:none; border-color:var(--cyan); }
.text-muted { color:var(--text2); }
</style>
