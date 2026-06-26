<script setup lang="ts">
import { nextTick } from 'vue'
import type { Animal } from '~/types'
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

// Lista de crías
const litterpups = ref<Animal[]>([])
const loadingPups = ref(false)
const addingPup = ref(false)

async function loadPups() {
  if (!props.editLitter?.id) return
  loadingPups.value = true
  try {
    const full = await store.fetchLitter(props.editLitter.id)
    litterpups.value = full.animals || []
  } finally {
    loadingPups.value = false
  }
}

async function addPup() {
  if (!props.editLitter?.id) return
  addingPup.value = true
  try {
    const newPup = await store.createAnimal({
      species: props.editLitter.species || 'Souris',
      status: 'Vivant',
      tracking_status: 'Nouveau-ne',
      litter_id: props.editLitter.id,
      lineage: props.editLitter.lineage || undefined,
      colony: props.editLitter.colony || undefined,
      generation: props.editLitter.generation || undefined,
      cage: props.editLitter.cage || undefined,
      birth_date: props.editLitter.dob || undefined,
    })
    litterpups.value.push(newPup)
    form.count = litterpups.value.length
  } finally {
    addingPup.value = false
  }
}

watch(() => props.open, v => {
  if (!v) return
  error.value = ''
  litterpups.value = []
  if (props.editLitter) {
    Object.assign(form, {
      dob: props.editLitter.dob || '', dob_approx: props.editLitter.dob_approx,
      count: props.editLitter.count, cage: props.editLitter.cage || '',
      species: props.editLitter.species || 'Souris', lineage: props.editLitter.lineage || '',
      colony: props.editLitter.colony || '', generation: props.editLitter.generation || '',
      notes: props.editLitter.notes || ''
    })
    nextTick(() => loadPups())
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

    <!-- Crías de la camada -->
    <div v-if="editLitter" class="pups-section">
      <div class="pups-header">
        <span class="pups-title">🐭 {{ t('litter_pups') }} ({{ litterpups.length }})</span>
        <button type="button" class="btn btn-sm btn-blue" :disabled="addingPup" @click="addPup">
          {{ addingPup ? '…' : t('litter_add_pup') }}
        </button>
      </div>
      <div v-if="loadingPups" class="pups-loading">{{ t('general_loading') }}</div>
      <div v-else-if="!litterpups.length" class="pups-empty">{{ t('litter_no_pups') }}</div>
      <div v-else class="pups-list">
        <div v-for="p in litterpups" :key="p.id" class="pup-row">
          <span class="pup-id">{{ p.animal_id || p.tmp_id || p.id.slice(0, 6) }}</span>
          <span class="pup-sex text-muted">{{ p.sex || '—' }}</span>
          <span class="pup-geno text-muted">{{ p.genotype || '—' }}</span>
          <span class="pup-ts"><AppBadge variant="grey">{{ p.tracking_status }}</AppBadge></span>
        </div>
      </div>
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
.pups-section { margin-top: 16px; padding-top: 16px; border-top: 1px solid var(--border); }
.pups-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
.pups-title { font-size: 13px; font-weight: 600; color: var(--text); }
.pups-empty, .pups-loading { text-align: center; color: var(--muted); font-size: 12px; padding: 16px; }
.pups-list { display: flex; flex-direction: column; gap: 4px; max-height: 150px; overflow-y: auto; }
.pup-row { display: flex; gap: 10px; align-items: center; font-size: 12px; padding: 4px 8px; background: var(--surface2); border-radius: 6px; }
.pup-id { font-weight: 600; color: var(--text); min-width: 60px; }
.pup-sex, .pup-geno { flex: 1; }
.text-muted { color: var(--text2); }
</style>
