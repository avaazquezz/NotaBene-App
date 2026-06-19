<script setup lang="ts">
import type { Cohort } from '~/stores/animals'
const props = defineProps<{ open: boolean; editCohort: Cohort | null }>()
const emit = defineEmits<{ close: []; saved: [] }>()
const store = useAnimalsStore()

const form = reactive({
  name: '', project: '', type: '', goal: '', sex_criteria: '', geno_criteria: '', status: 'En cours'
})
const saving = ref(false); const error = ref('')

watch(() => props.open, v => {
  if (!v) return
  error.value = ''
  if (props.editCohort) {
    Object.assign(form, {
      name: props.editCohort.name, project: props.editCohort.project || '',
      type: props.editCohort.type || '', goal: props.editCohort.goal || '',
      sex_criteria: props.editCohort.sex_criteria || '', geno_criteria: props.editCohort.geno_criteria || '',
      status: props.editCohort.status
    })
  } else {
    Object.assign(form, { name: '', project: '', type: '', goal: '', sex_criteria: '', geno_criteria: '', status: 'En cours' })
  }
})

async function save() {
  if (!form.name.trim()) { error.value = 'Nom requis.'; return }
  saving.value = true; error.value = ''
  try {
    if (props.editCohort) await store.updateCohort(props.editCohort.id, form)
    else await store.createCohort(form)
    emit('saved')
  } catch (e: any) {
    error.value = e?.data?.detail || e?.message || 'Erreur'
  } finally { saving.value = false }
}
</script>

<template>
<AppModal :open="open" :title="editCohort ? 'Modifier la cohorte' : 'Nouvelle cohorte'" width="580px" @close="$emit('close')">
  <form @submit.prevent="save">
    <div class="form-grid-2">
      <div class="field field-full">
        <label>Nom de la cohorte *</label>
        <input v-model="form.name" class="input" placeholder="ex: Cohorte KO 2024-Q3" required />
      </div>
      <div class="field">
        <label>Projet</label>
        <input v-model="form.project" class="input" />
      </div>
      <div class="field">
        <label>Type d'expérience</label>
        <input v-model="form.type" class="input" placeholder="ex: Comportemental" />
      </div>
      <div class="field">
        <label>Critère sexe</label>
        <select v-model="form.sex_criteria" class="input">
          <option value="">Tous</option>
          <option>Mâle</option><option>Femelle</option><option>Mâles uniquement</option><option>Femelles uniquement</option>
        </select>
      </div>
      <div class="field">
        <label>Critère génotype</label>
        <input v-model="form.geno_criteria" class="input" placeholder="ex: Cre+/-" />
      </div>
      <div class="field">
        <label>Statut</label>
        <select v-model="form.status" class="input">
          <option>En cours</option><option>Planifiée</option><option>Terminée</option>
        </select>
      </div>
      <div class="field field-full">
        <label>Objectif / Description</label>
        <textarea v-model="form.goal" class="input textarea" rows="3" placeholder="Décrire l'objectif expérimental de cette cohorte…" />
      </div>
    </div>
    <div v-if="error" class="form-error">{{ error }}</div>
    <div class="form-footer">
      <button type="button" class="btn btn-ghost" @click="$emit('close')">Annuler</button>
      <button type="submit" class="btn btn-blue" :disabled="saving">
        {{ saving ? '…' : (editCohort ? 'Modifier' : 'Créer') }}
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
</style>
