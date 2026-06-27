<script setup lang="ts">
import { nextTick } from 'vue'
import type { Animal } from '~/types'
import type { Cohort } from '~/stores/animals'
const { t } = useI18n()
const props = defineProps<{ open: boolean; editCohort: Cohort | null }>()
const emit = defineEmits<{ close: []; saved: [] }>()
const store = useAnimalsStore()

const form = reactive({
  name: '', project: '', type: '', goal: '', sex_criteria: '', geno_criteria: '', status: 'En cours'
})
const saving = ref(false); const error = ref('')

// Animales de la cohorte
const cohortAnimals = ref<Animal[]>([])
const loadingCohortAnimals = ref(false)
const exportingCsv = ref(false)

async function loadCohortAnimals() {
  if (!props.editCohort?.id) return
  loadingCohortAnimals.value = true
  try {
    const full = await store.fetchCohort(props.editCohort.id)
    cohortAnimals.value = full.animals || []
  } finally {
    loadingCohortAnimals.value = false
  }
}

function exportCsv() {
  if (!cohortAnimals.value.length) return
  exportingCsv.value = true
  try {
    const headers = ['ID', 'TmpID', 'Species', 'Sex', 'Genotype', 'Lineage', 'Colony', 'Generation', 'Cage', 'BirthDate', 'Status', 'TrackingStatus', 'Notes']
    const rows = cohortAnimals.value.map(a => [
      a.animal_id || '', a.tmp_id || '', a.species || '', a.sex || '',
      a.genotype || '', a.lineage || '', a.colony || '', a.generation || '',
      a.cage || '', a.birth_date || '', a.status, a.tracking_status, a.notes || ''
    ])
    const csv = [headers, ...rows].map(r => r.map(v => `"${String(v).replace(/"/g, '""')}"`).join(',')).join('\n')
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `cohorte_${props.editCohort?.name || 'export'}_${new Date().toISOString().slice(0, 10)}.csv`
    a.click()
    URL.revokeObjectURL(url)
  } finally {
    exportingCsv.value = false
  }
}

watch(() => props.open, v => {
  if (!v) return
  error.value = ''
  cohortAnimals.value = []
  if (props.editCohort) {
    Object.assign(form, {
      name: props.editCohort.name, project: props.editCohort.project || '',
      type: props.editCohort.type || '', goal: props.editCohort.goal || '',
      sex_criteria: props.editCohort.sex_criteria || '', geno_criteria: props.editCohort.geno_criteria || '',
      status: props.editCohort.status
    })
    nextTick(() => loadCohortAnimals())
  } else {
    Object.assign(form, { name: '', project: '', type: '', goal: '', sex_criteria: '', geno_criteria: '', status: 'En cours' })
  }
})

async function save() {
  if (!form.name.trim()) { error.value = t('cohort_val_error'); return }
  saving.value = true; error.value = ''
  try {
    if (props.editCohort) await store.updateCohort(props.editCohort.id, form)
    else await store.createCohort(form)
    emit('saved')
  } catch (e: any) {
    error.value = e?.data?.detail || e?.message || t('general_error')
  } finally { saving.value = false }
}
</script>

<template>
<AppModal :open="open" :title="editCohort ? t('cohort_title_edit') : t('cohort_title_new')" width="580px" @close="$emit('close')">
  <form @submit.prevent="save">
    <div class="form-grid-2">
      <div class="field field-full">
        <label>{{ t('cohort_name_label') }}</label>
        <input v-model="form.name" class="input" :placeholder="t('cohort_name_ph')" required />
      </div>
      <div class="field">
        <label>{{ t('cohort_project') }}</label>
        <input v-model="form.project" class="input" />
      </div>
      <div class="field">
        <label>{{ t('cohort_exp_type') }}</label>
        <input v-model="form.type" class="input" :placeholder="t('cohort_exp_type_ph')" />
      </div>
      <div class="field">
        <label>{{ t('cohort_sex_crit') }}</label>
        <select v-model="form.sex_criteria" class="input">
          <option value="">{{ t('cohort_sex_all') }}</option>
          <option value="Mâle">{{ t('cohort_sex_male') }}</option>
          <option value="Femelle">{{ t('cohort_sex_female') }}</option>
          <option value="Mâles uniquement">{{ t('cohort_sex_males_only') }}</option>
          <option value="Femelles uniquement">{{ t('cohort_sex_females_only') }}</option>
        </select>
      </div>
      <div class="field">
        <label>{{ t('cohort_geno_crit') }}</label>
        <input v-model="form.geno_criteria" class="input" :placeholder="t('cohort_geno_ph')" />
      </div>
      <div class="field">
        <label>{{ t('cohort_status') }}</label>
        <select v-model="form.status" class="input">
          <option value="En cours">{{ t('cohort_st_ongoing') }}</option>
          <option value="Planifiée">{{ t('cohort_st_planned') }}</option>
          <option value="Terminée">{{ t('cohort_st_done') }}</option>
        </select>
      </div>
      <div class="field field-full">
        <label>{{ t('cohort_goal') }}</label>
        <textarea v-model="form.goal" class="input textarea" rows="3" :placeholder="t('cohort_goal_ph')" />
      </div>
    </div>

    <!-- Animales de la cohorte (solo en edición) -->
    <div v-if="editCohort" class="cohort-animals-section">
      <div class="cohort-animals-header">
        <span class="cohort-animals-title">🐭 {{ t('cohort_animals_list') }} ({{ cohortAnimals.length }})</span>
        <button type="button" class="btn btn-sm btn-ghost" :disabled="exportingCsv || !cohortAnimals.length" @click="exportCsv">
          📊 {{ exportingCsv ? '…' : t('cohort_export_csv') }}
        </button>
      </div>
      <div v-if="loadingCohortAnimals" class="cohort-loading">{{ t('general_loading') }}</div>
      <div v-else-if="!cohortAnimals.length" class="cohort-empty">{{ t('cohort_no_animals') }}</div>
      <div v-else class="cohort-animals-list">
        <div v-for="a in cohortAnimals" :key="a.id" class="cohort-animal-row">
          <span class="ca-id">{{ a.animal_id || a.tmp_id || a.id.slice(0, 6) }}</span>
          <span class="ca-species text-muted">{{ a.species }}</span>
          <span class="ca-geno text-muted">{{ a.genotype || '—' }}</span>
          <AppBadge variant="grey" style="font-size:10px">{{ a.tracking_status }}</AppBadge>
        </div>
      </div>
    </div>

    <div v-if="error" class="form-error">{{ error }}</div>
    <div class="form-footer">
      <button type="button" class="btn btn-ghost" @click="$emit('close')">{{ t('general_cancel') }}</button>
      <button type="submit" class="btn btn-blue" :disabled="saving">
        {{ saving ? '…' : (editCohort ? t('general_edit') : t('general_create')) }}
      </button>
    </div>
  </form>
</AppModal>
</template>

<style scoped>
.form-grid-2 { display:grid; grid-template-columns:1fr 1fr; gap:12px }
.field { display:flex; flex-direction:column; gap:4px }
.field-full { grid-column:1/-1 }
label { font-size:12px; color:var(--text2); font-weight:600 }
.input { background:var(--surface2); border:1px solid var(--border); border-radius:6px; padding:8px 10px; color:var(--text); font-size:13px; font-family:inherit; width:100%; box-sizing:border-box }
.input:focus { outline:none; border-color:var(--cyan) }
.textarea { resize:vertical; min-height:70px }
.form-error { background:rgba(255,59,59,.1); border:1px solid var(--red); border-radius:6px; padding:8px 12px; color:var(--red); font-size:13px; margin-top:10px }
.form-footer { display:flex; justify-content:flex-end; gap:8px; margin-top:16px; padding-top:16px; border-top:1px solid var(--border) }
.cohort-animals-section { margin-top: 16px; padding-top: 16px; border-top: 1px solid var(--border); }
.cohort-animals-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
.cohort-animals-title { font-size: 13px; font-weight: 600; color: var(--text); }
.cohort-loading, .cohort-empty { text-align: center; color: var(--muted); font-size: 12px; padding: 16px; }
.cohort-animals-list { display: flex; flex-direction: column; gap: 4px; max-height: 180px; overflow-y: auto; }
.cohort-animal-row { display: flex; gap: 10px; align-items: center; font-size: 12px; padding: 4px 8px; background: var(--surface2); border-radius: 6px; }
.ca-id { font-weight: 600; color: var(--text); min-width: 70px; }
.ca-species, .ca-geno { flex: 1; color: var(--text2); }
.text-muted { color: var(--text2); }
</style>
