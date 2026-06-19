<script setup lang="ts">
import type { Mating } from '~/stores/animals'
const props = defineProps<{ open: boolean; editMating: Mating | null }>()
const emit = defineEmits<{ close: []; saved: [] }>()
const store = useAnimalsStore()

const form = reactive({
  male: '', female: '', cage: '', start_date: '', status: 'Actif', notes: ''
})
const saving = ref(false); const error = ref('')

watch(() => props.open, v => {
  if (!v) return
  error.value = ''
  if (props.editMating) {
    Object.assign(form, {
      male: props.editMating.male, female: props.editMating.female,
      cage: props.editMating.cage || '', start_date: props.editMating.start_date || '',
      status: props.editMating.status, notes: props.editMating.notes || ''
    })
  } else {
    Object.assign(form, { male: '', female: '', cage: '', start_date: '', status: 'Actif', notes: '' })
  }
})

async function save() {
  if (!form.male.trim() || !form.female.trim()) { error.value = 'Mâle et femelle requis.'; return }
  saving.value = true; error.value = ''
  try {
    if (props.editMating) await store.updateMating(props.editMating.id, form)
    else await store.createMating(form)
    emit('saved')
  } catch (e: any) {
    error.value = e?.data?.detail || e?.message || 'Erreur'
  } finally { saving.value = false }
}
</script>

<template>
<AppModal :open="open" :title="editMating ? 'Modifier l\'accouplement' : 'Nouvel accouplement'" width="520px" @close="$emit('close')">
  <form @submit.prevent="save">
    <div class="form-grid-2">
      <div class="field">
        <label>Mâle ♂ *</label>
        <input v-model="form.male" class="input" placeholder="ID ou description" required />
      </div>
      <div class="field">
        <label>Femelle ♀ *</label>
        <input v-model="form.female" class="input" placeholder="ID ou description" required />
      </div>
      <div class="field">
        <label>Cage</label>
        <input v-model="form.cage" class="input" />
      </div>
      <div class="field">
        <label>Date de début</label>
        <input v-model="form.start_date" type="date" class="input" />
      </div>
      <div class="field">
        <label>Statut</label>
        <select v-model="form.status" class="input">
          <option>Actif</option>
          <option>Portée obtenue</option>
          <option>Sans succès</option>
          <option>Terminé</option>
        </select>
      </div>
    </div>
    <div class="field" style="margin-top:12px">
      <label>Notes</label>
      <textarea v-model="form.notes" class="input textarea" rows="3" />
    </div>
    <div v-if="error" class="form-error">{{ error }}</div>
    <div class="form-footer">
      <button type="button" class="btn btn-ghost" @click="$emit('close')">Annuler</button>
      <button type="submit" class="btn btn-blue" :disabled="saving">
        {{ saving ? '…' : (editMating ? 'Modifier' : 'Créer') }}
      </button>
    </div>
  </form>
</AppModal>
</template>

<style scoped>
.form-grid-2 { display:grid; grid-template-columns:1fr 1fr; gap:12px }
.field { display:flex; flex-direction:column; gap:4px }
label { font-size:12px; color:var(--text2); font-weight:600 }
.input { background:var(--surface2); border:1px solid var(--border); border-radius:6px; padding:8px 10px; color:var(--text); font-size:13px; font-family:inherit; width:100%; box-sizing:border-box }
.input:focus { outline:none; border-color:var(--cyan) }
.textarea { resize:vertical; min-height:70px }
.form-error { background:rgba(255,59,59,.1); border:1px solid var(--red); border-radius:6px; padding:8px 12px; color:var(--red); font-size:13px; margin-top:10px }
.form-footer { display:flex; justify-content:flex-end; gap:8px; margin-top:16px; padding-top:16px; border-top:1px solid var(--border) }
</style>
