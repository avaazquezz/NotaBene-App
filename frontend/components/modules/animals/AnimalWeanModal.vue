<script setup lang="ts">
import type { Animal } from '~/types'

const props = defineProps<{ animal: Animal }>()
const emit = defineEmits<{ close: []; saved: [] }>()

const { t } = useI18n()
const store = useAnimalsStore()
const toast = useToast()

const today = new Date().toISOString().slice(0, 10)

const form = reactive({
  animal_id: props.animal.animal_id || '',
  cage: props.animal.cage || '',
  sex: props.animal.sex || '',
  genotype: props.animal.genotype || '',
  wean_date: today,
  notes: '',
})

const saving = ref(false)

const ageInDays = computed(() => {
  if (!props.animal.birth_date) return null
  const birth = new Date(props.animal.birth_date)
  const diff = Math.floor((Date.now() - birth.getTime()) / 86_400_000)
  return diff >= 0 ? diff : null
})

const formattedBirth = computed(() => {
  if (!props.animal.birth_date) return null
  return new Date(props.animal.birth_date).toLocaleDateString('es-ES', { day: '2-digit', month: 'short', year: 'numeric' })
})

const speciesLabel = computed(() => {
  const map: Record<string, string> = { Souris: 'Ratón', Rat: 'Rata', Zebrafish: 'Pez cebra', Lapin: 'Conejo' }
  return map[props.animal.species || ''] ?? props.animal.species ?? '—'
})

async function onSave() {
  saving.value = true
  try {
    const payload: Record<string, unknown> = { tracking_status: 'Sevre' }
    if (form.animal_id.trim()) payload.animal_id = form.animal_id.trim()
    if (form.cage.trim()) payload.cage = form.cage.trim()
    if (form.sex) payload.sex = form.sex
    if (form.genotype.trim()) payload.genotype = form.genotype.trim()
    const noteParts: string[] = []
    if (form.wean_date) noteParts.push(`Fecha destete: ${form.wean_date}`)
    if (form.notes.trim()) noteParts.push(form.notes.trim())
    if (noteParts.length) {
      const prefix = `[Destete ${form.wean_date}] ${noteParts.join(' · ')}`
      payload.notes = props.animal.notes ? props.animal.notes + '\n' + prefix : prefix
    }
    await store.updateAnimal(props.animal.id, payload)
    toast.success(t('anim_wean_saved'))
    emit('saved')
  } catch (err: any) {
    toast.error(err?.data?.detail || t('general_save_error'))
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <AppModal :open="true" :title="t('anim_wean_title')" width="500px" @close="$emit('close')">

    <!-- Animal info banner -->
    <div class="wean-banner">
      <div class="wean-banner__icon">🐣</div>
      <div class="wean-banner__info">
        <div class="wean-banner__id">
          {{ animal.animal_id || animal.tmp_id || animal.id.slice(0, 8) }}
          <span v-if="animal.sex" class="wean-banner__sex">· {{ animal.sex }}</span>
        </div>
        <div class="wean-banner__meta">
          <span>{{ speciesLabel }}</span>
          <template v-if="formattedBirth">
            <span class="sep">·</span>
            <span>{{ formattedBirth }}</span>
          </template>
          <template v-if="ageInDays !== null">
            <span class="sep">·</span>
            <span class="wean-banner__age">{{ ageInDays }} {{ t('anim_wean_days') }}</span>
          </template>
        </div>
      </div>
    </div>

    <form class="wean-form" @submit.prevent="onSave">
      <!-- Row 1: ID + Cage -->
      <div class="wean-grid">
        <div class="field">
          <label>{{ t('anim_wean_definitive_id') }}</label>
          <input v-model="form.animal_id" type="text" class="input" :placeholder="t('anim_wean_id_placeholder')" />
        </div>
        <div class="field">
          <label>{{ t('anim_col_cage') }}</label>
          <input v-model="form.cage" type="text" class="input" :placeholder="t('anim_wean_cage_placeholder')" />
        </div>
      </div>

      <!-- Row 2: Genotype + Wean date -->
      <div class="wean-grid">
        <div class="field">
          <label>{{ t('anim_col_genotype') }}</label>
          <input v-model="form.genotype" type="text" class="input" :placeholder="t('anim_wean_geno_placeholder')" />
        </div>
        <div class="field">
          <label>{{ t('anim_wean_date') }}</label>
          <input v-model="form.wean_date" type="date" class="input" />
        </div>
      </div>

      <!-- Sex (only if missing) -->
      <div v-if="!animal.sex" class="field">
        <label>{{ t('anim_col_sex') }}</label>
        <select v-model="form.sex" class="input">
          <option value="">—</option>
          <option value="Mâle">{{ t('anim_sex_male') }}</option>
          <option value="Femelle">{{ t('anim_sex_female') }}</option>
          <option value="?">?</option>
        </select>
      </div>

      <!-- Note -->
      <div class="field">
        <label>{{ t('anim_wean_note') }}</label>
        <textarea v-model="form.notes" class="input" rows="2" :placeholder="t('anim_wean_note_placeholder')" />
      </div>

      <!-- Result summary -->
      <div class="wean-result">
        <span class="wean-result__label">{{ t('anim_wean_result') }}</span>
        <div class="wean-result__row">
          <span class="badge badge--yellow">{{ t('anim_ts_wean') }}</span>
          <span class="wean-result__arrow">→</span>
          <span class="badge badge--green">{{ t('anim_ts_weaned') }}</span>
        </div>
      </div>

      <div class="wean-actions">
        <button type="button" class="btn btn-ghost" @click="$emit('close')">{{ t('general_cancel') }}</button>
        <button type="submit" class="btn btn-blue" :disabled="saving">
          {{ saving ? t('general_saving') : t('anim_wean_btn') }}
        </button>
      </div>
    </form>
  </AppModal>
</template>

<style scoped>
/* Banner */
.wean-banner {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 14px 16px;
  background: linear-gradient(135deg, rgba(6,182,212,.12) 0%, rgba(6,182,212,.04) 100%);
  border: 1px solid rgba(6,182,212,.25);
  border-left: 4px solid var(--cyan);
  border-radius: 10px;
  margin-bottom: 20px;
}
.wean-banner__icon { font-size: 28px; line-height: 1; }
.wean-banner__id {
  font-size: 15px;
  font-weight: 700;
  color: var(--cyan);
  margin-bottom: 3px;
}
.wean-banner__sex { font-weight: 400; color: var(--text2); }
.wean-banner__meta {
  font-size: 12px;
  color: var(--text2);
  display: flex;
  align-items: center;
  gap: 5px;
}
.wean-banner__age { color: var(--orange, #f97316); font-weight: 600; }
.sep { opacity: .4; }

/* Form */
.wean-form { display: flex; flex-direction: column; gap: 16px; }
.wean-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.field { display: flex; flex-direction: column; gap: 6px; }
.field label {
  font-size: 11px;
  font-weight: 700;
  color: var(--text2);
  text-transform: uppercase;
  letter-spacing: .06em;
}

/* Inputs */
.field .input {
  width: 100%;
  box-sizing: border-box;
  height: 42px;
  padding: 0 14px;
  background: rgba(255,255,255,.04);
  border: 1.5px solid rgba(255,255,255,.10);
  border-radius: 10px;
  color: var(--text);
  font-size: 13.5px;
  font-family: inherit;
  transition: border-color .18s, box-shadow .18s, background .18s;
  outline: none;
}
.field .input::placeholder {
  color: rgba(255,255,255,.22);
  font-size: 13px;
}
.field .input:hover {
  border-color: rgba(255,255,255,.2);
  background: rgba(255,255,255,.06);
}
.field .input:focus {
  border-color: var(--cyan);
  background: rgba(6,182,212,.06);
  box-shadow: 0 0 0 3px rgba(6,182,212,.15);
}
.field textarea.input {
  height: auto;
  min-height: 72px;
  padding: 10px 14px;
  resize: vertical;
  line-height: 1.5;
}
.field select.input {
  cursor: pointer;
  appearance: none;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 12 12'%3E%3Cpath fill='%2394a3b8' d='M6 8L1 3h10z'/%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-position: right 12px center;
  padding-right: 32px;
}
.field input[type="date"].input {
  cursor: pointer;
  color-scheme: dark;
}

/* Result summary */
.wean-result {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 14px;
  background: rgba(0,0,0,.2);
  border: 1px solid var(--border);
  border-radius: 8px;
}
.wean-result__label { font-size: 11px; color: var(--text2); font-weight: 600; text-transform: uppercase; letter-spacing: .04em; flex-shrink: 0; }
.wean-result__row { display: flex; align-items: center; gap: 8px; }
.wean-result__arrow { color: var(--text2); font-size: 14px; }

.badge { padding: 2px 10px; border-radius: 20px; font-size: 11px; font-weight: 600; }
.badge--yellow { background: rgba(234,179,8,.18); color: #eab308; }
.badge--green  { background: rgba(34,197,94,.18); color: #22c55e; }

/* Actions */
.wean-actions { display: flex; justify-content: flex-end; gap: 10px; padding-top: 4px; }
</style>
