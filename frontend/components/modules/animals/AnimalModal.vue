<script setup lang="ts">
import type { Animal } from '~/types'
const { t } = useI18n()
const props = defineProps<{ open: boolean; editAnimal: Animal | null }>()
const emit = defineEmits<{ close: []; saved: [] }>()
const store = useAnimalsStore()

const speciesOptions = computed(() => [
  { value: 'Souris', label: t('anim_sp_souris') },
  { value: 'Rat', label: t('anim_sp_rat') },
  { value: 'Zebrafish', label: t('anim_sp_zebrafish') },
  { value: 'Lapin', label: t('anim_sp_lapin') },
  { value: 'Cobaye', label: t('anim_sp_cobaye') },
  { value: 'Autre', label: t('anim_sp_other') },
])

const statusOptions = computed(() => [
  { value: 'Vivant', label: t('anim_st_alive') },
  { value: 'Euthanasié', label: t('anim_st_euthanised') },
  { value: 'Décédé', label: t('anim_st_dead') },
  { value: 'Transféré', label: t('anim_st_transferred') },
  { value: 'Perdu', label: t('anim_st_lost') },
  { value: 'Exclu', label: t('anim_st_excluded') },
])

const trackingOptions = computed(() => [
  { value: 'Nouveau-ne', label: t('anim_ts_newborn') },
  { value: 'A sevrer', label: t('anim_ts_wean') },
  { value: 'ID a attribuer', label: t('anim_ts_id_needed') },
  { value: 'Sevre', label: t('anim_ts_weaned') },
  { value: 'A genotyper', label: t('anim_ts_geno_needed') },
  { value: 'Genotypage en cours', label: t('anim_ts_geno_progress') },
  { value: 'Genotype confirme', label: t('anim_ts_geno_confirmed') },
  { value: 'Disponible', label: t('anim_ts_available') },
  { value: 'Reserve', label: t('anim_ts_reserved') },
  { value: 'En experience', label: t('anim_ts_experiment') },
  { value: 'Suivi termine', label: t('anim_ts_done') },
])

const form = reactive({
  animal_id: '', tmp_id: '', species: 'Souris', sex: '', genotype: '', lineage: '',
  generation: '', colony: '', cage: '', project: '', birth_date: '', dob_approx: false,
  entry_date: '', father: '', mother: '', status: 'Vivant', tracking_status: 'Nouveau-ne',
  usage: '', notes: '', genotype_status: 'non_indique', date_unknown: false
})
const saving = ref(false); const error = ref('')

watch(() => props.open, (v) => {
  if (!v) return
  error.value = ''
  if (props.editAnimal) {
    Object.assign(form, {
      animal_id: props.editAnimal.animal_id || '', tmp_id: props.editAnimal.tmp_id || '',
      species: props.editAnimal.species || 'Souris', sex: props.editAnimal.sex || '',
      genotype: props.editAnimal.genotype || '', lineage: props.editAnimal.lineage || '',
      generation: props.editAnimal.generation || '', colony: props.editAnimal.colony || '',
      cage: props.editAnimal.cage || '', project: props.editAnimal.project || '',
      birth_date: props.editAnimal.birth_date || '', dob_approx: props.editAnimal.dob_approx,
      entry_date: props.editAnimal.entry_date || '', father: props.editAnimal.father || '',
      mother: props.editAnimal.mother || '', status: props.editAnimal.status,
      tracking_status: props.editAnimal.tracking_status, usage: props.editAnimal.usage || '',
      notes: props.editAnimal.notes || '',
      genotype_status: props.editAnimal.genotype_status || 'non_indique',
      date_unknown: props.editAnimal.date_unknown ?? false,
    })
  } else {
    Object.assign(form, {
      animal_id: '', tmp_id: '', species: 'Souris', sex: '', genotype: '', lineage: '',
      generation: '', colony: '', cage: '', project: '', birth_date: '', dob_approx: false,
      entry_date: '', father: '', mother: '', status: 'Vivant', tracking_status: 'Nouveau-ne',
      usage: '', notes: '', genotype_status: 'non_indique', date_unknown: false
    })
  }
})

async function save() {
  saving.value = true; error.value = ''
  try {
    const payload = Object.fromEntries(
      Object.entries(form).filter(([, v]) => v !== '' && v !== null)
    )
    if (props.editAnimal) await store.updateAnimal(props.editAnimal.id, payload)
    else await store.createAnimal(payload)
    emit('saved')
  } catch (e: any) {
    error.value = e?.data?.detail || e?.message || t('general_error')
  } finally { saving.value = false }
}
</script>

<template>
<AppModal :open="open" :title="editAnimal ? t('anim_modal_edit') : t('anim_modal_new')" width="680px" @close="$emit('close')">
  <form @submit.prevent="save">
    <div class="form-grid-2">
      <div class="field">
        <label>{{ t('anim_field_id') }}</label>
        <input v-model="form.animal_id" class="input" placeholder="ex: 2024-001" />
      </div>
      <div class="field">
        <label>{{ t('anim_field_tmp_id') }}</label>
        <input v-model="form.tmp_id" class="input" placeholder="ex: T-001" />
      </div>
      <div class="field">
        <label>{{ t('anim_field_species') }}</label>
        <select v-model="form.species" class="input">
          <option v-for="sp in speciesOptions" :key="sp.value" :value="sp.value">{{ sp.label }}</option>
        </select>
      </div>
      <div class="field">
        <label>{{ t('anim_field_sex') }}</label>
        <select v-model="form.sex" class="input">
          <option value="">—</option>
          <option value="Mâle">{{ t('anim_sex_male') }}</option>
          <option value="Femelle">{{ t('anim_sex_female') }}</option>
          <option value="Inconnu">{{ t('anim_sex_unknown') }}</option>
        </select>
      </div>
      <div class="field field-full">
        <label>{{ t('anim_field_genotype') }}</label>
        <input v-model="form.genotype" class="input" placeholder="ex: Cre+/- Rosa26-lsl-YFP+/+" />
      </div>
      <div class="field field-full">
        <label>{{ t('anim_genotype_status') }}</label>
        <select v-model="form.genotype_status" class="input">
          <option value="non_indique">{{ t('anim_gs_not_indicated') }}</option>
          <option value="a_determiner">{{ t('anim_gs_to_determine') }}</option>
          <option value="en_cours">{{ t('anim_gs_in_progress') }}</option>
          <option value="conforme">{{ t('anim_gs_confirmed') }}</option>
          <option value="non_conforme">{{ t('anim_gs_rejected') }}</option>
        </select>
      </div>
      <div class="field">
        <label>{{ t('anim_field_lineage') }}</label>
        <input v-model="form.lineage" class="input" placeholder="ex: C57BL/6J" />
      </div>
      <div class="field">
        <label>{{ t('anim_field_colony') }}</label>
        <input v-model="form.colony" class="input" />
      </div>
      <div class="field">
        <label>{{ t('anim_field_generation') }}</label>
        <input v-model="form.generation" class="input" placeholder="ex: F2" />
      </div>
      <div class="field">
        <label>{{ t('anim_field_cage') }}</label>
        <input v-model="form.cage" class="input" />
      </div>
      <div class="field">
        <label>{{ t('anim_field_dob') }}</label>
        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
          <input v-model="form.birth_date" type="date" class="input"
            style="flex:1" :disabled="form.date_unknown" />
          <label class="checkbox-label">
            <input v-model="form.dob_approx" type="checkbox" :disabled="form.date_unknown" /> ~approx
          </label>
          <label class="checkbox-label">
            <input v-model="form.date_unknown" type="checkbox" /> {{ t('anim_date_unknown') }}
          </label>
        </div>
      </div>
      <div class="field">
        <label>{{ t('anim_field_father') }}</label>
        <input v-model="form.father" class="input" />
      </div>
      <div class="field">
        <label>{{ t('anim_field_mother') }}</label>
        <input v-model="form.mother" class="input" />
      </div>
      <div class="field">
        <label>{{ t('anim_field_status') }}</label>
        <select v-model="form.status" class="input">
          <option v-for="s in statusOptions" :key="s.value" :value="s.value">{{ s.label }}</option>
        </select>
      </div>
      <div class="field">
        <label>{{ t('anim_field_tracking') }}</label>
        <select v-model="form.tracking_status" class="input">
          <option v-for="ts in trackingOptions" :key="ts.value" :value="ts.value">{{ ts.label }}</option>
        </select>
      </div>
      <div class="field">
        <label>{{ t('anim_field_project') }}</label>
        <input v-model="form.project" class="input" />
      </div>
      <div class="field">
        <label>{{ t('anim_field_usage') }}</label>
        <input v-model="form.usage" class="input" />
      </div>
      <div class="field field-full">
        <label>{{ t('anim_field_notes') }}</label>
        <textarea v-model="form.notes" class="input textarea" rows="3" />
      </div>
    </div>
    <div v-if="error" class="form-error">{{ error }}</div>
    <div class="form-footer">
      <button type="button" class="btn btn-ghost" @click="$emit('close')">{{ t('general_cancel') }}</button>
      <button type="submit" class="btn btn-blue" :disabled="saving">
        {{ saving ? t('anim_saving') : (editAnimal ? t('general_edit') : t('general_create')) }}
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
.checkbox-label { display:flex; align-items:center; gap:4px; font-size:12px; color:var(--text2); white-space:nowrap; cursor:pointer }
.form-error { background:rgba(255,59,59,.1); border:1px solid var(--red); border-radius:6px; padding:8px 12px; color:var(--red); font-size:13px; margin-top:12px }
.form-footer { display:flex; justify-content:flex-end; gap:8px; margin-top:16px; padding-top:16px; border-top:1px solid var(--border) }
</style>
