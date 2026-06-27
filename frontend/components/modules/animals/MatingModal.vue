<script setup lang="ts">
import type { Animal } from '~/types'
import type { Mating } from '~/stores/animals'
const { t } = useI18n()
const props = defineProps<{ open: boolean; editMating: Mating | null }>()
const emit = defineEmits<{ close: []; saved: []; declareLitter: [mating: Mating] }>()
const store = useAnimalsStore()

const form = reactive({
  male: '', female: '', cage: '', start_date: '', status: 'Actif', notes: '',
  male_animal_id: null as string | null,
  female_animal_id: null as string | null,
})
const saving = ref(false); const error = ref('')

// Búsqueda de animales con debounce
const maleSearch = ref('')
const femaleSearch = ref('')
const maleResults = ref<Animal[]>([])
const femaleResults = ref<Animal[]>([])
const maleWarning = ref('')
const femaleWarning = ref('')

function checkCompatibility(a: Animal | null, which: 'male' | 'female') {
  if (!a) return
  const warns: string[] = []
  if (a.status !== 'Vivant') warns.push(t('mating_compat_not_alive', { status: a.status }))
  if (!['Disponible', 'Genotype confirme', 'Reserve', 'En experience'].includes(a.tracking_status)) {
    warns.push(t('mating_compat_tracking', { ts: a.tracking_status }))
  }
  const expectedSex = which === 'male' ? 'Mâle' : 'Femelle'
  if (a.sex && a.sex !== expectedSex) warns.push(t('mating_compat_sex'))
  if (which === 'male') maleWarning.value = warns.join(' · ')
  else femaleWarning.value = warns.join(' · ')
}

let maleTimer: ReturnType<typeof setTimeout> | null = null
let femaleTimer: ReturnType<typeof setTimeout> | null = null

async function searchAnimals(q: string, which: 'male' | 'female') {
  if (!q.trim()) {
    if (which === 'male') maleResults.value = []
    else femaleResults.value = []
    return
  }
  // Usa los animales ya cargados en el store para búsqueda rápida
  const results = store.animals.filter(a =>
    (a.animal_id?.toLowerCase().includes(q.toLowerCase()) ||
     a.tmp_id?.toLowerCase().includes(q.toLowerCase()) ||
     a.genotype?.toLowerCase().includes(q.toLowerCase()))
  ).slice(0, 5)
  if (which === 'male') maleResults.value = results
  else femaleResults.value = results
}

function onMaleSearch(q: string) {
  maleSearch.value = q
  form.male = q
  if (maleTimer) clearTimeout(maleTimer)
  maleTimer = setTimeout(() => searchAnimals(q, 'male'), 200)
}

function onFemaleSearch(q: string) {
  femaleSearch.value = q
  form.female = q
  if (femaleTimer) clearTimeout(femaleTimer)
  femaleTimer = setTimeout(() => searchAnimals(q, 'female'), 200)
}

function selectAnimal(a: Animal, which: 'male' | 'female') {
  const label = a.animal_id || a.tmp_id || a.id.slice(0, 8)
  if (which === 'male') {
    form.male = label
    form.male_animal_id = a.id
    maleSearch.value = label
    maleResults.value = []
    maleWarning.value = ''
    checkCompatibility(a, 'male')
  } else {
    form.female = label
    form.female_animal_id = a.id
    femaleSearch.value = label
    femaleResults.value = []
    femaleWarning.value = ''
    checkCompatibility(a, 'female')
  }
}

watch(() => props.open, v => {
  if (!v) return
  error.value = ''
  maleWarning.value = ''
  femaleWarning.value = ''
  maleResults.value = []
  femaleResults.value = []
  if (props.editMating) {
    Object.assign(form, {
      male: props.editMating.male, female: props.editMating.female,
      cage: props.editMating.cage || '', start_date: props.editMating.start_date || '',
      status: props.editMating.status, notes: props.editMating.notes || '',
      male_animal_id: props.editMating.male_animal_id || null,
      female_animal_id: props.editMating.female_animal_id || null,
    })
    maleSearch.value = props.editMating.male
    femaleSearch.value = props.editMating.female
  } else {
    Object.assign(form, { male: '', female: '', cage: '', start_date: '', status: 'Actif', notes: '', male_animal_id: null, female_animal_id: null })
    maleSearch.value = ''
    femaleSearch.value = ''
  }
})

async function save() {
  if (!form.male.trim() || !form.female.trim()) { error.value = t('mating_val_error'); return }
  saving.value = true; error.value = ''
  const payload = { ...form, start_date: form.start_date || null }
  try {
    if (props.editMating) await store.updateMating(props.editMating.id, payload)
    else await store.createMating(payload)
    emit('saved')
  } catch (e: any) {
    error.value = e?.data?.detail || e?.message || t('general_error')
  } finally { saving.value = false }
}
</script>

<template>
<AppModal :open="open" :title="editMating ? t('mating_title_edit') : t('mating_title_new')" width="520px" @close="$emit('close')">
  <form @submit.prevent="save">
    <div class="form-grid-2">
      <div class="field">
        <label>{{ t('mating_male') }}</label>
        <div class="animal-search">
          <input :value="form.male" class="input" :placeholder="t('mating_id_ph')"
            @input="onMaleSearch(($event.target as HTMLInputElement).value)" required />
          <div v-if="maleResults.length" class="anim-dropdown">
            <div v-for="a in maleResults" :key="a.id" class="anim-option" @click="selectAnimal(a, 'male')">
              <strong>{{ a.animal_id || a.tmp_id }}</strong>
              <span class="text-muted">{{ a.species }} · {{ a.genotype || '—' }}</span>
            </div>
          </div>
        </div>
        <div v-if="maleWarning" class="compat-warning">⚠️ {{ maleWarning }}</div>
      </div>
      <div class="field">
        <label>{{ t('mating_female') }}</label>
        <div class="animal-search">
          <input :value="form.female" class="input" :placeholder="t('mating_id_ph')"
            @input="onFemaleSearch(($event.target as HTMLInputElement).value)" required />
          <div v-if="femaleResults.length" class="anim-dropdown">
            <div v-for="a in femaleResults" :key="a.id" class="anim-option" @click="selectAnimal(a, 'female')">
              <strong>{{ a.animal_id || a.tmp_id }}</strong>
              <span class="text-muted">{{ a.species }} · {{ a.genotype || '—' }}</span>
            </div>
          </div>
        </div>
        <div v-if="femaleWarning" class="compat-warning">⚠️ {{ femaleWarning }}</div>
      </div>
      <div class="field">
        <label>{{ t('anim_field_cage') }}</label>
        <input v-model="form.cage" class="input" />
      </div>
      <div class="field">
        <label>{{ t('mating_start') }}</label>
        <input v-model="form.start_date" type="date" class="input" />
      </div>
      <div class="field">
        <label>{{ t('anim_field_status') }}</label>
        <select v-model="form.status" class="input">
          <option value="Actif">{{ t('mating_st_active') }}</option>
          <option value="Portée obtenue">{{ t('mating_st_litter') }}</option>
          <option value="Sans succès">{{ t('mating_st_failed') }}</option>
          <option value="Terminé">{{ t('mating_st_done') }}</option>
        </select>
      </div>
    </div>
    <div class="field" style="margin-top:12px">
      <label>{{ t('anim_field_notes') }}</label>
      <textarea v-model="form.notes" class="input textarea" rows="3" />
    </div>
    <div v-if="error" class="form-error">{{ error }}</div>
    <div class="form-footer">
      <button v-if="editMating" type="button" class="btn btn-ghost" style="margin-right:auto" @click="$emit('declareLitter', editMating)">
        🪺 {{ t('mating_declare_litter') }}
      </button>
      <button type="button" class="btn btn-ghost" @click="$emit('close')">{{ t('general_cancel') }}</button>
      <button type="submit" class="btn btn-blue" :disabled="saving">
        {{ saving ? '…' : (editMating ? t('general_edit') : t('general_create')) }}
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
.animal-search { position: relative; }
.anim-dropdown {
  position: absolute; top: 100%; left: 0; right: 0; z-index: 50;
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 8px; max-height: 150px; overflow-y: auto;
  box-shadow: 0 4px 12px rgba(0,0,0,.15);
}
.anim-option {
  display: flex; gap: 8px; align-items: center;
  padding: 7px 12px; cursor: pointer; font-size: 12px;
}
.anim-option:hover { background: var(--surface2); }
.compat-warning {
  font-size: 11px; color: var(--orange, #f59e0b);
  margin-top: 3px; padding: 4px 8px;
  background: rgba(245,158,11,0.1); border-radius: 4px;
}
.text-muted { color: var(--text2); font-size: 11px; margin-left: 4px; }
</style>
