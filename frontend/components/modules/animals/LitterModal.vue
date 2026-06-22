<script setup lang="ts">
import type { Litter } from '~/stores/animals'
const { t } = useI18n()
const props = defineProps<{ open: boolean; editLitter: Litter | null }>()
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

const form = reactive({
  dob: '', dob_approx: false, count: 0, cage: '', species: 'Souris',
  lineage: '', colony: '', generation: '', notes: ''
})
const saving = ref(false); const error = ref('')

watch(() => props.open, v => {
  if (!v) return
  error.value = ''
  if (props.editLitter) {
    Object.assign(form, {
      dob: props.editLitter.dob || '', dob_approx: props.editLitter.dob_approx,
      count: props.editLitter.count, cage: props.editLitter.cage || '',
      species: props.editLitter.species || 'Souris', lineage: props.editLitter.lineage || '',
      colony: props.editLitter.colony || '', generation: props.editLitter.generation || '',
      notes: props.editLitter.notes || ''
    })
  } else {
    Object.assign(form, { dob: '', dob_approx: false, count: 0, cage: '', species: 'Souris', lineage: '', colony: '', generation: '', notes: '' })
  }
})

async function save() {
  saving.value = true; error.value = ''
  try {
    const payload = { ...form, count: Number(form.count) }
    if (props.editLitter) await store.updateLitter(props.editLitter.id, payload)
    else await store.createLitter(payload)
    emit('saved')
  } catch (e: any) {
    error.value = e?.data?.detail || e?.message || t('general_error')
  } finally { saving.value = false }
}
</script>

<template>
<AppModal :open="open" :title="editLitter ? t('litter_title_edit') : t('litter_title_new')" width="540px" @close="$emit('close')">
  <form @submit.prevent="save">
    <div class="form-grid-2">
      <div class="field">
        <label>{{ t('litter_dob') }}</label>
        <div style="display:flex;align-items:center;gap:8px">
          <input v-model="form.dob" type="date" class="input" style="flex:1" />
          <label class="chk-label"><input v-model="form.dob_approx" type="checkbox" /> ~approx</label>
        </div>
      </div>
      <div class="field">
        <label>{{ t('litter_count') }}</label>
        <input v-model.number="form.count" type="number" min="0" class="input" />
      </div>
      <div class="field">
        <label>{{ t('litter_species') }}</label>
        <select v-model="form.species" class="input">
          <option v-for="sp in speciesOptions" :key="sp.value" :value="sp.value">{{ sp.label }}</option>
        </select>
      </div>
      <div class="field">
        <label>{{ t('litter_cage') }}</label>
        <input v-model="form.cage" class="input" />
      </div>
      <div class="field">
        <label>{{ t('litter_lineage') }}</label>
        <input v-model="form.lineage" class="input" />
      </div>
      <div class="field">
        <label>{{ t('litter_colony') }}</label>
        <input v-model="form.colony" class="input" />
      </div>
      <div class="field">
        <label>{{ t('litter_generation') }}</label>
        <input v-model="form.generation" class="input" placeholder="ex: F2" />
      </div>
    </div>
    <div class="field" style="margin-top:12px">
      <label>{{ t('litter_notes') }}</label>
      <textarea v-model="form.notes" class="input textarea" rows="2" />
    </div>
    <div v-if="error" class="form-error">{{ error }}</div>
    <div class="form-footer">
      <button type="button" class="btn btn-ghost" @click="$emit('close')">{{ t('general_cancel') }}</button>
      <button type="submit" class="btn btn-blue" :disabled="saving">
        {{ saving ? '…' : (editLitter ? t('general_edit') : t('general_create')) }}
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
.textarea { resize:vertical; min-height:60px }
.chk-label { display:flex; align-items:center; gap:4px; font-size:12px; color:var(--text2); white-space:nowrap; cursor:pointer }
.form-error { background:rgba(255,59,59,.1); border:1px solid var(--red); border-radius:6px; padding:8px 12px; color:var(--red); font-size:13px; margin-top:10px }
.form-footer { display:flex; justify-content:flex-end; gap:8px; margin-top:16px; padding-top:16px; border-top:1px solid var(--border) }
</style>
