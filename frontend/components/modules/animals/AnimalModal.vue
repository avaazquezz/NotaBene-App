<script setup lang="ts">
import type { Animal } from '~/types'
const props = defineProps<{ open: boolean; editAnimal: Animal | null }>()
const emit = defineEmits<{ close: []; saved: [] }>()
const store = useAnimalsStore()

const species = ['Souris', 'Rat', 'Zebrafish', 'Lapin', 'Cobaye', 'Autre']
const statuses = ['Vivant', 'Euthanasié', 'Décédé', 'Transféré', 'Perdu', 'Exclu']
const trackings = ['Nouveau-né', 'À sevrer', 'ID à attribuer', 'Sevré', 'À génotyper',
  'Génotypage en cours', 'Génotype confirmé', 'Disponible', 'Réservé', 'En expérience', 'Suivi terminé']

const form = reactive({
  animal_id: '', tmp_id: '', species: 'Souris', sex: '', genotype: '', lineage: '',
  generation: '', colony: '', cage: '', project: '', birth_date: '', dob_approx: false,
  entry_date: '', father: '', mother: '', status: 'Vivant', tracking_status: 'Nouveau-né',
  usage: '', notes: ''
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
      notes: props.editAnimal.notes || ''
    })
  } else {
    Object.assign(form, {
      animal_id: '', tmp_id: '', species: 'Souris', sex: '', genotype: '', lineage: '',
      generation: '', colony: '', cage: '', project: '', birth_date: '', dob_approx: false,
      entry_date: '', father: '', mother: '', status: 'Vivant', tracking_status: 'Nouveau-né',
      usage: '', notes: ''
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
    error.value = e?.data?.detail || e?.message || 'Erreur'
  } finally { saving.value = false }
}
</script>

<template>
<AppModal :open="open" :title="editAnimal ? 'Modifier l\'animal' : 'Nouvel animal'" width="680px" @close="$emit('close')">
  <form @submit.prevent="save">
    <div class="form-grid-2">
      <div class="field">
        <label>ID animal</label>
        <input v-model="form.animal_id" class="input" placeholder="ex: 2024-001" />
      </div>
      <div class="field">
        <label>ID temporaire</label>
        <input v-model="form.tmp_id" class="input" placeholder="ex: T-001" />
      </div>
      <div class="field">
        <label>Espèce</label>
        <select v-model="form.species" class="input">
          <option v-for="s in species" :key="s">{{ s }}</option>
        </select>
      </div>
      <div class="field">
        <label>Sexe</label>
        <select v-model="form.sex" class="input">
          <option value="">—</option>
          <option>Mâle</option><option>Femelle</option><option>Inconnu</option>
        </select>
      </div>
      <div class="field field-full">
        <label>Génotype</label>
        <input v-model="form.genotype" class="input" placeholder="ex: Cre+/- Rosa26-lsl-YFP+/+" />
      </div>
      <div class="field">
        <label>Lignée</label>
        <input v-model="form.lineage" class="input" placeholder="ex: C57BL/6J" />
      </div>
      <div class="field">
        <label>Colonie</label>
        <input v-model="form.colony" class="input" />
      </div>
      <div class="field">
        <label>Génération</label>
        <input v-model="form.generation" class="input" placeholder="ex: F2" />
      </div>
      <div class="field">
        <label>Cage</label>
        <input v-model="form.cage" class="input" />
      </div>
      <div class="field">
        <label>Date de naissance</label>
        <div style="display:flex;align-items:center;gap:8px">
          <input v-model="form.birth_date" type="date" class="input" style="flex:1" />
          <label class="checkbox-label"><input v-model="form.dob_approx" type="checkbox" /> ~approx</label>
        </div>
      </div>
      <div class="field">
        <label>Père (ID)</label>
        <input v-model="form.father" class="input" />
      </div>
      <div class="field">
        <label>Mère (ID)</label>
        <input v-model="form.mother" class="input" />
      </div>
      <div class="field">
        <label>Statut</label>
        <select v-model="form.status" class="input">
          <option v-for="s in statuses" :key="s">{{ s }}</option>
        </select>
      </div>
      <div class="field">
        <label>Suivi</label>
        <select v-model="form.tracking_status" class="input">
          <option v-for="t in trackings" :key="t">{{ t }}</option>
        </select>
      </div>
      <div class="field">
        <label>Projet</label>
        <input v-model="form.project" class="input" />
      </div>
      <div class="field">
        <label>Usage</label>
        <input v-model="form.usage" class="input" placeholder="ex: Expérience IHC" />
      </div>
      <div class="field field-full">
        <label>Notes</label>
        <textarea v-model="form.notes" class="input textarea" rows="3" />
      </div>
    </div>
    <div v-if="error" class="form-error">{{ error }}</div>
    <div class="form-footer">
      <button type="button" class="btn btn-ghost" @click="$emit('close')">Annuler</button>
      <button type="submit" class="btn btn-blue" :disabled="saving">
        {{ saving ? 'Enregistrement…' : (editAnimal ? 'Modifier' : 'Créer') }}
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
