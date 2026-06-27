<script setup lang="ts">
import type { Protocol } from '~/types'
const { t } = useI18n()

const props = defineProps<{ open: boolean; editProtocol: Protocol | null }>()
const emit = defineEmits<{ close: []; saved: [p: Protocol] }>()
const store = useProtocolsStore()

const CATEGORIES = [
  'Western Blot', 'ELISA', 'PCR', 'qPCR', 'RT-PCR',
  'Immunofluorescence', 'IHC', 'FACS / Flow cytometry',
  'Immunoprécipitation', 'Microscopie', 'Culture cellulaire',
  'Procédure animale', 'Chirurgie', 'Génotypage',
  'Extraction ADN/ARN', 'Séquençage', 'Clonage', 'CRISPR', 'Autre',
]

const form = reactive({
  name: '', category: '' as string | null, description: '',
  steps: '', reagents: '', conditions: '', tags: [] as string[],
  // OLA-1 new fields
  recommended_reagents: [] as string[],
  recommended_antibodies: [] as string[],
  experimental_conditions: '',
  linked_files: [] as string[],
})
const tagInput = ref('')
const newReagentInput = ref('')
const newAntibodyInput = ref('')
const newFileInput = ref('')
const saving = ref(false); const error = ref('')
const activeTab = ref<'general' | 'steps' | 'reagents' | 'extras'>('general')

watch(() => props.open, v => {
  if (!v) return
  activeTab.value = 'general'; error.value = ''
  if (props.editProtocol) {
    Object.assign(form, {
      name: props.editProtocol.name,
      category: props.editProtocol.category || '',
      description: props.editProtocol.description || '',
      steps: props.editProtocol.steps || '',
      reagents: props.editProtocol.reagents || '',
      conditions: props.editProtocol.conditions || '',
      tags: [...(props.editProtocol.tags || [])],
      recommended_reagents: [...(props.editProtocol.recommended_reagents || [])],
      recommended_antibodies: [...(props.editProtocol.recommended_antibodies || [])],
      experimental_conditions: props.editProtocol.experimental_conditions || '',
      linked_files: [...(props.editProtocol.linked_files || [])],
    })
  } else {
    Object.assign(form, {
      name: '', category: '', description: '', steps: '', reagents: '', conditions: '', tags: [],
      recommended_reagents: [], recommended_antibodies: [],
      experimental_conditions: '', linked_files: [],
    })
  }
})

function addTag() {
  const tag = tagInput.value.trim().toLowerCase()
  if (tag && !form.tags.includes(tag) && form.tags.length < 20) {
    form.tags.push(tag); tagInput.value = ''
  }
}

function removeTag(tag: string) {
  form.tags = form.tags.filter(x => x !== tag)
}

function onTagKeydown(e: KeyboardEvent) {
  if (e.key === 'Enter' || e.key === ',') { e.preventDefault(); addTag() }
}

function addListItem(list: string[], input: Ref<string>) {
  const val = input.value.trim()
  if (val && !list.includes(val)) {
    list.push(val)
    input.value = ''
  }
}

function removeListItem(list: string[], item: string) {
  const idx = list.indexOf(item)
  if (idx !== -1) list.splice(idx, 1)
}

async function save() {
  if (!form.name.trim()) { error.value = t('prot_name_required'); return }
  saving.value = true; error.value = ''
  try {
    const payload = {
      name: form.name.trim(),
      category: form.category || null,
      description: form.description || null,
      steps: form.steps || null,
      reagents: form.reagents || null,
      conditions: form.conditions || null,
      tags: form.tags,
      recommended_reagents: form.recommended_reagents,
      recommended_antibodies: form.recommended_antibodies,
      experimental_conditions: form.experimental_conditions || null,
      linked_files: form.linked_files,
    }
    let saved: Protocol
    if (props.editProtocol) saved = await store.updateProtocol(props.editProtocol.id, payload)
    else saved = await store.createProtocol(payload)
    emit('saved', saved)
  } catch (e: any) {
    error.value = e?.data?.detail || e?.message || t('prot_save_error')
  } finally { saving.value = false }
}
</script>

<template>
<AppModal :open="open" :title="editProtocol ? t('prot_modal_edit') : t('prot_modal_new')" width="720px" @close="$emit('close')">
  <div class="modal-tabs">
    <button v-for="tab in (['general', 'steps', 'reagents', 'extras'] as const)" :key="tab"
      :class="['mtab', { active: activeTab === tab }]"
      @click="activeTab = tab">
      {{ tab === 'general' ? t('prot_tab_general') : tab === 'steps' ? t('prot_tab_steps') : tab === 'reagents' ? t('prot_tab_reagents') : t('prot_tab_extras') }}
    </button>
  </div>

  <form @submit.prevent="save">
    <!-- Général -->
    <div v-show="activeTab === 'general'" class="tab-pane">
      <div class="field field-full">
        <label>{{ t('prot_label_name') }} <span class="required">*</span></label>
        <input v-model="form.name" class="input" placeholder="ex: Western Blot Anti-tubuline" autofocus />
      </div>
      <div class="field">
        <label>{{ t('prot_label_cat') }}</label>
        <select v-model="form.category" class="input">
          <option value="">{{ t('prot_label_no_cat') }}</option>
          <option v-for="c in CATEGORIES" :key="c">{{ c }}</option>
        </select>
      </div>
      <div class="field field-full">
        <label>{{ t('exp_form_desc_label') }}</label>
        <textarea v-model="form.description" class="input textarea" rows="4"
          placeholder="Objectif, contexte, conditions générales…" />
      </div>
      <div class="field field-full">
        <label>Tags</label>
        <div class="tags-input-wrap">
          <div class="tags-list">
            <span v-for="tag in form.tags" :key="tag" class="tag-chip">
              {{ tag }}
              <button type="button" class="tag-rm" @click="removeTag(tag)">×</button>
            </span>
          </div>
          <input v-model="tagInput" class="tag-input" :placeholder="t('prot_tag_ph')"
            @keydown="onTagKeydown" @blur="addTag" />
        </div>
        <div class="field-hint">{{ t('prot_tag_hint') }}</div>
      </div>
    </div>

    <!-- Étapes -->
    <div v-show="activeTab === 'steps'" class="tab-pane">
      <div class="field field-full">
        <label>{{ t('prot_steps_label') }}</label>
        <div class="field-hint" style="margin-bottom:8px">{{ t('prot_steps_hint') }}</div>
        <textarea v-model="form.steps" class="input textarea steps-area" rows="16"
          placeholder="1. Lyse les cellules (RIPA buffer, 30 min sur glace)&#10;2. Centrifugation 12 000g, 10 min, 4°C&#10;3. Dosage protéique (Bradford)&#10;4. SDS-PAGE (12%)&#10;5. Transfert semi-sec sur membrane PVDF&#10;6. Blocking 5% lait / TBST, 1h RT&#10;7. Anticorps primaire O/N 4°C&#10;8. Lavages TBST (3 × 10 min)&#10;9. Anticorps secondaire HRP, 1h RT&#10;10. Révélation ECL" />
        <div class="step-count-hint">
          {{ t('prot_steps_count', { n: form.steps.split('\n').filter(l => l.trim()).length }) }}
        </div>
      </div>
    </div>

    <!-- Réactifs -->
    <div v-show="activeTab === 'reagents'" class="tab-pane">
      <div class="field field-full">
        <label>{{ t('prot_reagents_label') }}</label>
        <textarea v-model="form.reagents" class="input textarea" rows="7"
          placeholder="RIPA buffer (Sigma R0278)&#10;PVDF membrane&#10;PageRuler Prestained Protein Ladder&#10;Laemmli Sample Buffer 4x&#10;…" />
      </div>
      <div class="field field-full">
        <label>{{ t('prot_conditions_label') }}</label>
        <textarea v-model="form.conditions" class="input textarea" rows="5"
          placeholder="Températures, durées, concentrations critiques…&#10;ex: Anticorps primaire 1:1000 dans 5% BSA/TBST, incubation O/N à 4°C" />
      </div>
    </div>

    <!-- Extras (OLA-1) -->
    <div v-show="activeTab === 'extras'" class="tab-pane">
      <!-- Recommended reagents -->
      <div class="field field-full">
        <label>{{ t('prot_recommended_reagents_label') }}</label>
        <div class="list-editor">
          <div class="list-chips">
            <span v-for="item in form.recommended_reagents" :key="item" class="list-chip">
              {{ item }}
              <button type="button" class="chip-rm" @click="removeListItem(form.recommended_reagents, item)">×</button>
            </span>
          </div>
          <div class="list-input-row">
            <input v-model="newReagentInput" class="input" :placeholder="t('prot_recommended_reagents_ph')"
              @keydown.enter.prevent="addListItem(form.recommended_reagents, newReagentInput)" />
            <button type="button" class="btn btn-sm btn-outline" @click="addListItem(form.recommended_reagents, newReagentInput)">
              {{ t('prot_add_item_btn') }}
            </button>
          </div>
        </div>
      </div>
      <!-- Recommended antibodies -->
      <div class="field field-full">
        <label>{{ t('prot_recommended_antibodies_label') }}</label>
        <div class="list-editor">
          <div class="list-chips">
            <span v-for="item in form.recommended_antibodies" :key="item" class="list-chip">
              {{ item }}
              <button type="button" class="chip-rm" @click="removeListItem(form.recommended_antibodies, item)">×</button>
            </span>
          </div>
          <div class="list-input-row">
            <input v-model="newAntibodyInput" class="input" :placeholder="t('prot_recommended_antibodies_ph')"
              @keydown.enter.prevent="addListItem(form.recommended_antibodies, newAntibodyInput)" />
            <button type="button" class="btn btn-sm btn-outline" @click="addListItem(form.recommended_antibodies, newAntibodyInput)">
              {{ t('prot_add_item_btn') }}
            </button>
          </div>
        </div>
      </div>
      <!-- Experimental conditions -->
      <div class="field field-full">
        <label>{{ t('prot_experimental_conditions_label') }}</label>
        <textarea v-model="form.experimental_conditions" class="input textarea" rows="5"
          :placeholder="t('prot_experimental_conditions_ph')" />
      </div>
      <!-- Linked files / URLs -->
      <div class="field field-full">
        <label>{{ t('prot_linked_files_label') }}</label>
        <div class="list-editor">
          <div class="list-chips">
            <span v-for="item in form.linked_files" :key="item" class="list-chip">
              {{ item }}
              <button type="button" class="chip-rm" @click="removeListItem(form.linked_files, item)">×</button>
            </span>
          </div>
          <div class="list-input-row">
            <input v-model="newFileInput" class="input" :placeholder="t('prot_linked_files_ph')"
              @keydown.enter.prevent="addListItem(form.linked_files, newFileInput)" />
            <button type="button" class="btn btn-sm btn-outline" @click="addListItem(form.linked_files, newFileInput)">
              {{ t('prot_add_item_btn') }}
            </button>
          </div>
        </div>
      </div>
    </div>

    <div v-if="error" class="form-error">{{ error }}</div>
    <div class="form-footer">
      <button type="button" class="btn btn-ghost" @click="$emit('close')">{{ t('general_cancel') }}</button>
      <button type="submit" class="btn btn-blue" :disabled="saving">
        {{ saving ? t('prot_saving') : editProtocol ? t('general_edit') : t('prot_create_btn') }}
      </button>
    </div>
  </form>
</AppModal>
</template>

<style scoped>
.modal-tabs { display:flex; gap:4px; border-bottom:1px solid var(--border); margin-bottom:20px }
.mtab { background:transparent; border:none; border-bottom:2px solid transparent; color:var(--text2); padding:8px 16px; cursor:pointer; font-size:13px; font-weight:600; font-family:inherit; transition:.15s }
.mtab:hover { color:var(--text) }
.mtab.active { color:var(--cyan); border-bottom-color:var(--cyan) }
.tab-pane { display:grid; grid-template-columns:1fr 1fr; gap:14px }
.field { display:flex; flex-direction:column; gap:5px }
.field-full { grid-column:1/-1 }
label { font-size:12px; color:var(--text2); font-weight:600; letter-spacing:.2px }
.required { color:var(--red) }
.input { background:var(--surface2); border:1px solid var(--border); border-radius:8px; padding:9px 12px; color:var(--text); font-size:13px; font-family:inherit; width:100%; box-sizing:border-box; transition:border-color .15s }
.input:focus { outline:none; border-color:var(--cyan); background:var(--surface3) }
.textarea { resize:vertical; min-height:80px; line-height:1.6 }
.steps-area { font-family:monospace; font-size:13px; line-height:1.7 }
.step-count-hint { font-size:11px; color:var(--muted); margin-top:4px; text-align:right }
.tags-input-wrap { background:var(--surface2); border:1px solid var(--border); border-radius:8px; padding:6px 8px; display:flex; flex-wrap:wrap; gap:6px; min-height:40px; align-items:center; cursor:text }
.tags-input-wrap:focus-within { border-color:var(--cyan) }
.tags-list { display:flex; flex-wrap:wrap; gap:4px }
.tag-chip { background:var(--cyan-dim); color:var(--cyan); border-radius:12px; padding:2px 8px; font-size:12px; display:flex; align-items:center; gap:4px }
.tag-rm { background:transparent; border:none; color:var(--cyan); cursor:pointer; font-size:14px; line-height:1; padding:0 2px }
.tag-input { background:transparent; border:none; outline:none; color:var(--text); font-size:13px; font-family:inherit; min-width:100px; flex:1 }
.field-hint { font-size:11px; color:var(--muted) }
.form-error { grid-column:1/-1; background:rgba(255,59,59,.1); border:1px solid var(--red); border-radius:6px; padding:8px 12px; color:var(--red); font-size:13px; margin-top:6px }
.form-footer { grid-column:1/-1; display:flex; justify-content:flex-end; gap:8px; margin-top:16px; padding-top:16px; border-top:1px solid var(--border) }
.list-editor { display:flex; flex-direction:column; gap:8px }
.list-chips { display:flex; flex-wrap:wrap; gap:4px }
.list-chip { background:var(--cyan-dim); color:var(--cyan); border-radius:12px; padding:3px 10px; font-size:12px; display:flex; align-items:center; gap:4px }
.chip-rm { background:transparent; border:none; color:var(--cyan); cursor:pointer; font-size:14px; line-height:1; padding:0 2px }
.list-input-row { display:flex; gap:8px }
.list-input-row .input { flex:1 }
</style>
