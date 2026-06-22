<script setup lang="ts">
const { t } = useI18n()
const emit = defineEmits<{ close: []; imported: [count: number] }>()
defineProps<{ open: boolean }>()
const store = useProtocolsStore()

type ImportMode = 'json' | 'manual'
const mode = ref<ImportMode>('json')
const jsonText = ref('')
const importing = ref(false)
const result = ref<{ imported: number; skipped: number; errors: string[] } | null>(null)
const parseError = ref('')

// Manual entry
const manualRows = ref([
  { name: '', category: '', description: '', steps: '', tags: '' }
])

function addRow() {
  manualRows.value.push({ name: '', category: '', description: '', steps: '', tags: '' })
}
function removeRow(i: number) {
  manualRows.value.splice(i, 1)
}

function sampleJson(): string {
  return JSON.stringify([
    {
      name: "Western Blot Anti-tubuline",
      category: "Western Blot",
      description: "Protocole standard pour la détection de α-tubuline.",
      steps: "1. Lyse cellulaire RIPA\n2. Dosage Bradford\n3. SDS-PAGE 12%\n4. Transfert PVDF\n5. Blocking 5% lait\n6. Anti-tubuline 1:5000 O/N 4°C\n7. HRP secondaire 1:10000\n8. Révélation ECL",
      tags: ["wb", "tubuline", "protéines"]
    },
    {
      name: "PCR Génotypage",
      category: "PCR",
      description: "Génotypage standard souris transgéniques.",
      steps: "1. Extraction ADN queue (NaOH 50mM)\n2. PCR: 95°C 5min, 35× (95°C 30s, 58°C 30s, 72°C 45s), 72°C 5min\n3. Gel agarose 2%",
      tags: ["pcr", "génotypage"]
    }
  ], null, 2)
}

async function doImport() {
  parseError.value = ''; result.value = null
  let items: any[]

  if (mode.value === 'json') {
    try {
      const parsed = JSON.parse(jsonText.value)
      items = Array.isArray(parsed) ? parsed : [parsed]
    } catch {
      parseError.value = 'JSON invalide. Vérifiez la syntaxe.'
      return
    }
  } else {
    items = manualRows.value
      .filter(r => r.name.trim())
      .map(r => ({
        name: r.name.trim(),
        category: r.category || undefined,
        description: r.description || undefined,
        steps: r.steps || undefined,
        tags: r.tags ? r.tags.split(',').map((t: string) => t.trim().toLowerCase()).filter(Boolean) : [],
      }))
    if (!items.length) { parseError.value = t('general_no_results'); return }
  }

  importing.value = true
  try {
    result.value = await store.importProtocols(items)
    if (result.value.imported > 0) {
      setTimeout(() => emit('imported', result.value!.imported), 1200)
    }
  } catch (e: any) {
    parseError.value = e?.data?.detail || 'Erreur lors de l\'import.'
  } finally { importing.value = false }
}
</script>

<template>
<AppModal :open="open" :title="t('prot_import_title')" width="760px" @close="$emit('close')">
  <div v-if="!result">
    <!-- Mode switch -->
    <div class="mode-switch">
      <button :class="['mode-btn', { active: mode==='json' }]" @click="mode='json'">📄 JSON</button>
      <button :class="['mode-btn', { active: mode==='manual' }]" @click="mode='manual'">{{ t('prot_import_manual_mode') }}</button>
    </div>

    <!-- JSON mode -->
    <div v-if="mode==='json'">
      <div class="hint-block">
        <span>{{ t('prot_import_format_hint') }}</span>
        <button class="link-btn" @click="jsonText = sampleJson()">{{ t('prot_import_load_example') }}</button>
      </div>
      <textarea v-model="jsonText" class="input textarea json-area" rows="16"
        placeholder='[{ "name": "Mon protocole", "category": "PCR", "steps": "1. ...", "tags": ["pcr"] }]' />
    </div>

    <!-- Manual mode -->
    <div v-if="mode==='manual'" class="manual-table-wrap">
      <table class="manual-table">
        <thead>
          <tr>
            <th>{{ t('prot_import_name_col') }}</th><th>{{ t('exp_file_col_cat') }}</th><th>{{ t('exp_form_desc_label') }}</th><th>{{ t('prot_import_tags_col') }}</th><th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, i) in manualRows" :key="i">
            <td><input v-model="row.name" class="input input-sm" :placeholder="t('prot_import_name_ph')" /></td>
            <td><input v-model="row.category" class="input input-sm" placeholder="ex: PCR" /></td>
            <td><input v-model="row.description" class="input input-sm" placeholder="Description…" /></td>
            <td><input v-model="row.tags" class="input input-sm" placeholder="pcr, génotypage" /></td>
            <td>
              <button class="icon-btn-sm" @click="removeRow(i)" :disabled="manualRows.length===1">✕</button>
            </td>
          </tr>
        </tbody>
      </table>
      <button class="btn btn-ghost btn-sm" style="margin-top:8px" @click="addRow">{{ t('exp_add_row') }}</button>
    </div>

    <div v-if="parseError" class="form-error">{{ parseError }}</div>

    <div class="form-footer">
      <button class="btn btn-ghost" @click="$emit('close')">{{ t('general_cancel') }}</button>
      <button class="btn btn-blue" :disabled="importing || (mode==='json' && !jsonText.trim())" @click="doImport">
        {{ importing ? t('prot_import_running') : t('prot_import_btn') }}
      </button>
    </div>
  </div>

  <!-- Result -->
  <div v-else class="result-view">
    <div :class="['result-icon', result.imported > 0 ? 'success' : 'warning']">
      {{ result.imported > 0 ? '✅' : '⚠️' }}
    </div>
    <div class="result-title">{{ t('prot_import_done_title') }}</div>
    <div class="result-stats">
      <div class="stat-item"><span class="stat-val green">{{ result.imported }}</span><span class="stat-lbl">{{ t('prot_import_imported') }}</span></div>
      <div class="stat-item"><span class="stat-val orange">{{ result.skipped }}</span><span class="stat-lbl">{{ t('prot_import_skipped') }}</span></div>
    </div>
    <div v-if="result.errors.length" class="errors-list">
      <div class="errors-title">{{ t('prot_import_errors') }}</div>
      <div v-for="(err, i) in result.errors" :key="i" class="error-row">{{ err }}</div>
    </div>
    <button class="btn btn-blue" style="margin-top:20px" @click="$emit('close')">{{ t('general_close') }}</button>
  </div>
</AppModal>
</template>

<style scoped>
.mode-switch { display:flex; gap:4px; background:var(--surface2); border-radius:8px; padding:4px; margin-bottom:16px }
.mode-btn { flex:1; background:transparent; border:none; color:var(--text2); padding:8px; border-radius:6px; font-size:13px; font-weight:600; cursor:pointer; font-family:inherit }
.mode-btn.active { background:var(--surface3); color:var(--cyan) }
.hint-block { font-size:12px; color:var(--text2); margin-bottom:8px; display:flex; gap:6px; align-items:center }
.link-btn { background:transparent; border:none; color:var(--cyan); cursor:pointer; font-size:12px; text-decoration:underline; font-family:inherit }
.input { background:var(--surface2); border:1px solid var(--border); border-radius:8px; padding:9px 12px; color:var(--text); font-size:13px; font-family:inherit; width:100%; box-sizing:border-box }
.input:focus { outline:none; border-color:var(--cyan) }
.input-sm { padding:6px 8px; font-size:12px; border-radius:6px }
.textarea { resize:vertical; min-height:80px }
.json-area { font-family:monospace; font-size:12px; line-height:1.6 }
.manual-table-wrap { overflow-x:auto }
.manual-table { width:100%; border-collapse:collapse; font-size:12px }
.manual-table th { text-align:left; padding:6px 8px; color:var(--text2); font-weight:600; border-bottom:1px solid var(--border); white-space:nowrap }
.manual-table td { padding:4px; vertical-align:top }
.icon-btn-sm { background:transparent; border:1px solid var(--border); border-radius:4px; padding:4px 8px; cursor:pointer; color:var(--muted); font-size:11px }
.icon-btn-sm:hover:not(:disabled) { border-color:var(--red); color:var(--red) }
.icon-btn-sm:disabled { opacity:.3; cursor:not-allowed }
.form-error { background:rgba(255,59,59,.1); border:1px solid var(--red); border-radius:6px; padding:8px 12px; color:var(--red); font-size:13px; margin-top:10px }
.form-footer { display:flex; justify-content:flex-end; gap:8px; margin-top:16px; padding-top:16px; border-top:1px solid var(--border) }
.result-view { display:flex; flex-direction:column; align-items:center; padding:24px; text-align:center }
.result-icon { font-size:48px; margin-bottom:12px }
.result-title { font-size:20px; font-weight:700; color:var(--text); margin-bottom:16px }
.result-stats { display:flex; gap:32px; margin-bottom:16px }
.stat-item { display:flex; flex-direction:column; align-items:center; gap:4px }
.stat-val { font-size:32px; font-weight:800; line-height:1 }
.stat-val.green { color:var(--green) }
.stat-val.orange { color:var(--orange) }
.stat-lbl { font-size:12px; color:var(--text2) }
.errors-list { background:rgba(255,59,59,.08); border:1px solid var(--red); border-radius:8px; padding:12px 16px; text-align:left; width:100%; max-height:160px; overflow-y:auto }
.errors-title { font-size:12px; font-weight:700; color:var(--red); margin-bottom:6px }
.error-row { font-size:12px; color:var(--red); padding:2px 0 }
</style>
