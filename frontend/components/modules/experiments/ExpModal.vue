<!-- ─────────────────────────────────────────────────────────────────────────────
  ExpModal — Create / Edit Experiment
  Full form with PDF import, antibodies, tags, steps builder, template loader
────────────────────────────────────────────────────────────────────────────── -->
<template>
  <div class="modal-backdrop" @click.self="$emit('close')">
    <div class="modal" style="width: 700px; max-height: 90vh; overflow-y: auto;">
      <h2>{{ isEdit ? t('exp_form_edit_title') : t('exp_form_new_title') }}</h2>

      <!-- PDF Import (create only) -->
      <div v-if="!isEdit" class="pdf-drop" @click="triggerFile">
        <span>{{ t('exp_form_pdf_drop') }}</span>
        <input ref="fileInput" type="file" accept=".pdf" hidden @change="onPdfImport" />
      </div>

      <!-- Title -->
      <div class="form-group">
        <label>{{ t('exp_form_title_label') }}</label>
        <input v-model="form.title" :placeholder="t('exp_form_title_ph')" />
      </div>

      <!-- Project -->
      <div class="form-group">
        <label>{{ t('exp_projects_title') }}</label>
        <input v-model="form.project_name" :placeholder="t('exp_form_project_ph')" list="project-list" />
        <datalist id="project-list">
          <option v-for="p in projects" :key="p.id" :value="p.name" />
        </datalist>
      </div>

      <!-- Type -->
      <div class="form-group">
        <label>{{ t('exp_form_type_label') }}</label>
        <select v-model="form.type">
          <option value="">—</option>
          <option v-for="expType in EXP_TYPES" :key="expType" :value="expType">{{ expType }}</option>
        </select>
        <button
          v-if="form.type && hasTemplate"
          class="btn btn-outline btn-sm"
          style="margin-top:6px"
          @click="loadTemplate"
        >
          {{ t('exp_form_load_template', { type: form.type }) }}
        </button>
      </div>

      <!-- Tags -->
      <div class="form-group">
        <label>{{ t('exp_form_tags_label') }}</label>
        <div class="chip-input">
          <span v-for="(tag, i) in form.tags" :key="i" class="chip">
            {{ tag }} <button @click="removeTag(i)">×</button>
          </span>
          <input
            ref="tagInput"
            v-model="tagDraft"
            :placeholder="t('exp_form_tag_ph')"
            @keydown.enter.prevent="addTag"
            @keydown.backspace="onTagBackspace"
          />
        </div>
      </div>

      <!-- Goal / Readout / Description -->
      <div class="form-group">
        <label>{{ t('exp_detail_objective') }}</label>
        <input v-model="form.goal" :placeholder="t('exp_form_goal_ph')" />
      </div>
      <div class="form-group">
        <label>{{ t('exp_detail_readout') }}</label>
        <input v-model="form.readout" :placeholder="t('exp_form_readout_ph')" />
      </div>
      <div class="form-group">
        <label>{{ t('exp_form_desc_label') }}</label>
        <textarea v-model="form.description" rows="3" :placeholder="t('proj_desc_ph')"></textarea>
      </div>

      <!-- Status -->
      <div class="form-group">
        <label>{{ t('exp_form_status_label') }}</label>
        <select v-model="form.status">
          <option value="Planifiée">{{ t('status_planned') }}</option>
          <option value="En cours">{{ t('status_in_progress') }}</option>
          <option value="Terminée">{{ t('status_completed') }}</option>
          <option value="Suspendue">{{ t('status_suspended') }}</option>
        </select>
      </div>

      <!-- Protocol mode toggle -->
      <div class="form-group">
        <label>{{ t('exp_form_protocol_label') }}</label>
        <div style="display:flex; gap:8px; margin-bottom:8px">
          <button
            class="btn btn-sm"
            :class="protocolMode === 'steps' ? 'btn-blue' : 'btn-outline'"
            @click="protocolMode = 'steps'"
          >{{ t('exp_form_steps_btn') }}</button>
          <button
            class="btn btn-sm"
            :class="protocolMode === 'text' ? 'btn-blue' : 'btn-outline'"
            @click="protocolMode = 'text'"
          >{{ t('exp_form_text_btn') }}</button>
        </div>

        <!-- Step builder -->
        <div v-if="protocolMode === 'steps'">
          <div v-for="(step, i) in form.steps" :key="i" class="step-row">
            <span class="step-num">{{ i + 1 }}</span>
            <input v-model="step.description" :placeholder="t('exp_form_step_ph')" />
            <button class="icon-btn" @click="removeStep(i)" :title="t('general_delete')">🗑️</button>
          </div>
          <button class="btn btn-outline btn-sm" style="margin-top:8px" @click="addStep">{{ t('exp_form_add_step') }}</button>
        </div>

        <!-- Text mode -->
        <textarea
          v-else
          v-model="form.protocol_text"
          rows="6"
          :placeholder="t('exp_form_protocol_ph')"
        ></textarea>
      </div>

      <!-- Antibody table (IF/WB/Whole Mount) -->
      <div v-if="showAntibodyTable" class="form-group">
        <label>{{ t('exp_detail_antibodies') }}</label>
        <table style="margin-bottom:8px">
          <thead>
            <tr>
              <th>{{ t('exp_form_ab_type') }}</th>
              <th>{{ t('exp_ab_col_name') }}</th>
              <th>{{ t('exp_ab_col_supplier') }}</th>
              <th>{{ t('exp_ab_col_species') }}</th>
              <th>{{ t('exp_ab_col_dilution') }}</th>
              <th>{{ t('exp_ab_col_channel') }}</th>
              <th>{{ t('exp_ab_col_conditions') }}</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(ab, i) in form.antibodies" :key="i">
              <td>
                <select v-model="ab.type" class="inline-select">
                  <option value="Primaire">{{ t('exp_form_ab_primary') }}</option>
                  <option value="Secondaire">{{ t('exp_form_ab_secondary') }}</option>
                </select>
              </td>
              <td><input v-model="ab.name" class="inline-input" /></td>
              <td><input v-model="ab.supplier" class="inline-input" /></td>
              <td><input v-model="ab.species" class="inline-input" /></td>
              <td><input v-model="ab.dilution" class="inline-input" /></td>
              <td>
                <select v-model="ab.channel" class="inline-select">
                  <option value="">—</option>
                  <option value="488">488</option>
                  <option value="555">555</option>
                  <option value="647">647</option>
                  <option value="405">405</option>
                </select>
              </td>
              <td><input v-model="ab.conditions" class="inline-input" /></td>
              <td><button class="icon-btn" @click="removeAntibody(i)">🗑️</button></td>
            </tr>
          </tbody>
        </table>
        <button class="btn btn-outline btn-sm" @click="addAntibody">{{ t('exp_form_add_ab') }}</button>
      </div>

      <!-- Footer -->
      <div class="modal-footer">
        <button class="btn btn-outline" @click="$emit('close')">{{ t('general_cancel') }}</button>
        <button class="btn btn-blue" :disabled="!form.title" @click="doSave">
          {{ isEdit ? t('general_save') : t('general_create') }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { Experiment, Project } from '~/types'

const props = defineProps<{
  experiment?: Experiment | null
}>()

const emit = defineEmits<{
  close: []
  saved: [exp: Experiment]
}>()

const { t } = useI18n()
const store = useExperimentsStore()
const fileInput = ref<HTMLInputElement | null>(null)
const tagInput = ref<HTMLInputElement | null>(null)

const isEdit = computed(() => !!props.experiment)
const projects = computed(() => store.projects)

const EXP_TYPES = [
  'Immunofluorescence / IF', 'Western Blot', 'RT-qPCR', 'PCR / Génotypage',
  'RNAscope / FISH', 'Culture cellulaire', 'Dissection / Collecte tissus',
  'Histologie / Coupes', 'Whole Mount', 'ELISA', 'FACS / Flow Cytometry',
  'Sequencage', 'Chirurgie', 'Comportement', 'Autre…',
]

// Template protocol steps per type
const TEMPLATES: Record<string, { steps: string[]; goal: string; readout: string }> = {
  'Immunofluorescence / IF': {
    steps: ['Blocage (1h, RT)', '1° Ab O/N 4°C', 'PBS lavage ×3 (10 min)', '2° Ab 1h RT, obscurité', 'PBS lavage ×3 (10 min)', 'Montage (DAPI)'],
    goal: 'Localisation de la protéine cible par immunofluorescence.',
    readout: 'Intensité de fluorescence, localisation subcellulaire.',
  },
  'Western Blot': {
    steps: ['Préparation du gel', 'Migration', 'Transfert sur membrane', 'Blocage (1h, RT)', '1° Ab O/N 4°C', 'Lavage TBST ×3', '2° Ab 1h RT', 'Lavage TBST ×3', 'Révélation ECL', 'Imagerie'],
    goal: 'Détection et quantification de la protéine cible.',
    readout: 'Bandes à la taille attendue, quantification relative.',
  },
  'RT-qPCR': {
    steps: ['Extraction ARN', 'Dosage ARN', 'Reverse transcription', 'qPCR master mix', 'Cyclage qPCR', 'Analyse ΔΔCt'],
    goal: 'Quantification de l\'expression génique.',
    readout: 'Fold change (2^-ΔΔCt).',
  },
  'PCR / Génotypage': {
    steps: ['Extraction ADN', 'PCR mix', 'Cyclage PCR', 'Électrophorèse sur gel', 'Imagerie gel'],
    goal: 'Génotypage des animaux.',
    readout: 'Bandes aux tailles attendues (WT, HET, KO).',
  },
  'Whole Mount': {
    steps: ['Fixation', 'Perméabilisation', 'Blocage', '1° Ab O/N 4°C', 'Lavage', '2° Ab 1h RT', 'Lavage', 'Montage'],
    goal: 'Visualisation 3D de la protéine cible.',
    readout: 'Motif d\'expression spatiale.',
  },
  'Culture cellulaire': {
    steps: ['Ensemencement cellules', 'Traitement', 'Fixation', 'Coloration/Marquage'],
    goal: 'Analyse de la réponse cellulaire au traitement.',
    readout: 'Viabilité, morphologie, expression.',
  },
  'Dissection / Collecte tissus': {
    steps: ['Anesthésie', 'Dissection', 'Collecte tissus', 'Processing (fixation/congélation)'],
    goal: 'Collecte de tissus pour analyses.',
    readout: 'Masse tissulaire, qualité histologique.',
  },
}

const hasTemplate = computed(() => form.value.type && TEMPLATES[form.value.type])

const ANTIBODY_TYPES = ['Immunofluorescence / IF', 'Western Blot', 'Whole Mount']
const showAntibodyTable = computed(() => ANTIBODY_TYPES.includes(form.value.type || ''))

// Form state
interface FormState {
  title: string; project_id: string | null; project_name: string; type: string
  goal: string; readout: string; description: string; status: string
  protocol_text: string; tags: string[]; antibodies: any[]; steps: any[]
}
const form = ref<FormState>({
  title: '', project_id: null, project_name: '', type: '',
  goal: '', readout: '', description: '', status: 'Planifiée',
  protocol_text: '', tags: [], antibodies: [], steps: [],
})

// Init from existing experiment
if (props.experiment) {
  form.value = {
    title: props.experiment.title,
    project_id: props.experiment.project_id,
    project_name: props.experiment.project_name || '',
    type: props.experiment.type || '',
    goal: props.experiment.goal || '',
    readout: props.experiment.readout || '',
    description: props.experiment.description || '',
    status: props.experiment.status,
    protocol_text: props.experiment.protocol_text || '',
    tags: [...(props.experiment.tags || [])],
    antibodies: (props.experiment.antibodies || []).map((a: any) => ({ ...a })),
    steps: (props.experiment.steps || []).map(s => ({ description: s.description })),
  }
}

const protocolMode = ref(form.value.steps?.length ? 'steps' : 'text')
const tagDraft = ref('')

// ── Tags ─────────────────────────────────────────────────────────────────────
function addTag() {
  const tagText = tagDraft.value.trim()
  if (tagText && !form.value.tags.includes(tagText)) {
    form.value.tags.push(tagText)
  }
  tagDraft.value = ''
}

function removeTag(i: number) { form.value.tags.splice(i, 1) }

function onTagBackspace() {
  if (!tagDraft.value && form.value.tags.length) {
    form.value.tags.pop()
  }
}

// ── Steps ────────────────────────────────────────────────────────────────────
function addStep() {
  form.value.steps.push({ description: '' })
}

function removeStep(i: number) { form.value.steps.splice(i, 1) }

// ── Antibodies ───────────────────────────────────────────────────────────────
function addAntibody() {
  form.value.antibodies.push({
    type: 'Primaire', name: '', supplier: '', species: '',
    dilution: '', channel: '', conditions: '',
  })
}

function removeAntibody(i: number) { form.value.antibodies.splice(i, 1) }

// ── Template ─────────────────────────────────────────────────────────────────
function loadTemplate() {
  const tmpl = TEMPLATES[form.value.type]
  if (!tmpl) return
  protocolMode.value = 'steps'
  form.value.steps = tmpl.steps.map(s => ({ description: s }))
  if (!form.value.goal) form.value.goal = tmpl.goal
  if (!form.value.readout) form.value.readout = tmpl.readout
}

// ── PDF Import ───────────────────────────────────────────────────────────────
function triggerFile() { fileInput.value?.click() }

async function onPdfImport(e: Event) {
  const file = (e.target as HTMLInputElement).files?.[0]
  if (!file) return

  const name = file.name.replace(/\.pdf$/i, '').replace(/[_-]/g, ' ')
  form.value.title = name

  const lower = name.toLowerCase()
  for (const expType of EXP_TYPES) {
    if (lower.includes(expType.toLowerCase())) {
      form.value.type = expType
      break
    }
  }

  const text = await file.text()
  if (text.includes('eLabFTW')) {
    const lines = text.split(/\n|\r\n/)
    for (const line of lines) {
      if (/^Goal:?\s/i.test(line)) form.value.goal = line.replace(/^Goal:?\s*/i, '')
      if (/^Objectif:?\s/i.test(line)) form.value.goal = line.replace(/^Objectif:?\s*/i, '')
      if (/^Read-?out:?\s/i.test(line)) form.value.readout = line.replace(/^Read-?out:?\s*/i, '')
      if (/^Tags:?\s/i.test(line)) {
        const tagList = line.replace(/^Tags:?\s*/i, '').split(/[,;]/)
        form.value.tags = tagList.map(x => x.trim()).filter(Boolean)
      }
    }
  }

  const stepLines = text.split(/\n|\r\n/).filter((l: string) => /^\d+[\.\)]\s/.test(l))
  if (stepLines.length) {
    protocolMode.value = 'steps'
    form.value.steps = stepLines.map((l: string) => ({
      description: l.replace(/^\d+[\.\)]\s*/, '').trim(),
    }))
  }
}

// ── Save ─────────────────────────────────────────────────────────────────────
async function doSave() {
  const payload: any = {
    title: form.value.title,
    type: form.value.type || null,
    goal: form.value.goal || null,
    readout: form.value.readout || null,
    description: form.value.description || null,
    status: form.value.status,
    tags: form.value.tags,
    antibodies: form.value.antibodies,
  }

  const projectName = form.value.project_name.trim()
  if (projectName) {
    const proj = store.projects.find(p => p.name.toLowerCase() === projectName.toLowerCase())
    if (proj) {
      payload.project_id = proj.id
      payload.project_name = proj.name
    } else {
      payload.project_name = projectName
    }
  }

  if (protocolMode.value === 'steps') {
    payload.steps = form.value.steps.filter((s: any) => s.description.trim())
  } else {
    payload.protocol_text = form.value.protocol_text || null
  }

  let result: Experiment
  if (isEdit.value && props.experiment) {
    const patchPayload = { ...payload }
    delete patchPayload.steps
    delete patchPayload.protocol_text
    result = await store.updateExperiment(props.experiment.id, patchPayload)
  } else {
    result = await store.createExperiment(payload)
  }

  emit('saved', result)
}
</script>

<style scoped>
.pdf-drop {
  border: 2px dashed var(--border); border-radius: 10px; padding: 20px;
  text-align: center; cursor: pointer; color: var(--muted); margin-bottom: 16px;
  transition: .15s;
}
.pdf-drop:hover { border-color: var(--cyan); color: var(--cyan); }

.chip-input {
  display: flex; flex-wrap: wrap; gap: 6px; align-items: center;
  padding: 8px; border: 1.5px solid var(--border); border-radius: 8px;
  background: rgba(0,0,0,.3); min-height: 38px;
}
.chip-input:focus-within { border-color: var(--cyan); }
.chip-input input {
  border: none; background: transparent; outline: none; color: var(--text);
  font-size: 13px; flex: 1; min-width: 80px; padding: 2px 4px;
}
.chip {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 3px 10px; border-radius: 20px; font-size: 11px; font-weight: 600;
  background: var(--cyan-dim); color: var(--cyan);
}
.chip button {
  background: none; border: none; cursor: pointer; color: var(--cyan);
  font-size: 14px; padding: 0; line-height: 1;
}

.step-row {
  display: flex; gap: 8px; align-items: center; margin-bottom: 6px;
}
.step-row input {
  flex: 1; padding: 6px 10px; border: 1.5px solid var(--border); border-radius: 6px;
  background: rgba(0,0,0,.3); color: var(--text); font-size: 13px;
}
.step-num {
  font-weight: 700; font-size: 12px; color: var(--cyan); min-width: 24px; text-align: center;
}

.inline-input {
  width: 100%; padding: 4px 6px; border: 1.5px solid var(--border); border-radius: 4px;
  background: rgba(0,0,0,.3); color: var(--text); font-size: 12px; box-sizing: border-box;
}
.inline-select {
  width: 100%; padding: 4px 6px; border: 1.5px solid var(--border); border-radius: 4px;
  background: rgba(0,0,0,.3); color: var(--text); font-size: 12px;
}
</style>
