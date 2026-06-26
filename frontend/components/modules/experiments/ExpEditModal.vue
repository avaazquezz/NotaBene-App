<!-- ─────────────────────────────────────────────────────────────────────────────
  ExpEditModal — Full experiment edit modal (OLA-1 Tarea 1)
  Edits: title, project, type, tags, goal, readout, description, status
────────────────────────────────────────────────────────────────────────────── -->
<template>
  <AppModal :open="open" :title="t('exp_edit_modal_title')" width="700px" @close="$emit('close')">
    <form @submit.prevent="doSave">
      <div class="edit-grid">
        <!-- Title -->
        <div class="field field-full">
          <label>{{ t('exp_form_title_label') }}</label>
          <input v-model="form.title" class="input" :placeholder="t('exp_form_title_ph')" />
        </div>

        <!-- Project -->
        <div class="field">
          <label>{{ t('exp_form_project_label') }}</label>
          <select v-model="form.project_id" class="input">
            <option value="">— {{ t('exp_form_project_ph') }} —</option>
            <option v-for="p in store.projects" :key="p.id" :value="p.id">{{ p.name }}</option>
          </select>
        </div>

        <!-- Type -->
        <div class="field">
          <label>{{ t('exp_form_type_label') }}</label>
          <select v-model="form.type" class="input">
            <option value="">—</option>
            <option v-for="tp in EXP_TYPES" :key="tp">{{ tp }}</option>
          </select>
        </div>

        <!-- Status -->
        <div class="field">
          <label>{{ t('exp_form_status_label') }}</label>
          <select v-model="form.status" class="input">
            <option v-for="s in STATUS_OPTIONS" :key="s.value" :value="s.value">{{ s.label }}</option>
          </select>
        </div>

        <!-- Goal -->
        <div class="field field-full">
          <label>{{ t('exp_form_objective_label') }}</label>
          <input v-model="form.goal" class="input" :placeholder="t('exp_form_objective_ph')" />
        </div>

        <!-- Readout -->
        <div class="field field-full">
          <label>{{ t('exp_form_readout_label') }}</label>
          <input v-model="form.readout" class="input" :placeholder="t('exp_form_readout_ph')" />
        </div>

        <!-- Description -->
        <div class="field field-full">
          <label>{{ t('exp_form_desc_label') }}</label>
          <textarea v-model="form.description" class="input textarea" rows="4"
            :placeholder="t('exp_form_desc_ph')" />
        </div>

        <!-- Tags -->
        <div class="field field-full">
          <label>{{ t('exp_form_tags_label') }}</label>
          <div class="tags-wrap">
            <div class="tags-chips">
              <span v-for="tag in form.tags" :key="tag" class="tag-chip">
                {{ tag }}
                <button type="button" class="tag-rm" @click="removeTag(tag)">×</button>
              </span>
            </div>
            <input
              v-model="tagInput"
              class="tag-input"
              :placeholder="t('exp_form_tag_ph')"
              @keydown.enter.prevent="addTag"
              @keydown.,.prevent="addTag"
              @blur="addTag"
            />
          </div>
        </div>
      </div>

      <div v-if="error" class="form-error">{{ error }}</div>

      <div class="form-footer">
        <button type="button" class="btn btn-ghost" @click="$emit('close')">{{ t('general_cancel') }}</button>
        <AppButton type="submit" variant="blue" :loading="saving">
          {{ t('general_save') }}
        </AppButton>
      </div>
    </form>
  </AppModal>
</template>

<script setup lang="ts">
import type { Experiment } from '~/types'

const props = defineProps<{
  open: boolean
  experiment: Experiment | null
}>()

const emit = defineEmits<{
  close: []
  saved: [exp: Experiment]
}>()

const { t } = useI18n()
const store = useExperimentsStore()
const toast = useToast()

const EXP_TYPES = [
  'Western Blot', 'ELISA', 'PCR', 'qPCR', 'RT-PCR',
  'Immunofluorescence', 'IHC', 'FACS / Flow cytometry',
  'Immunoprécipitation', 'Microscopie', 'Culture cellulaire',
  'Procédure animale', 'Chirurgie', 'Génotypage',
  'Extraction ADN/ARN', 'Séquençage', 'Clonage', 'CRISPR', 'Autre',
]

const STATUS_OPTIONS = computed(() => [
  { value: 'Planifiée', label: t('status_planned') },
  { value: 'En cours',  label: t('status_in_progress') },
  { value: 'Terminée',  label: t('status_completed') },
  { value: 'Suspendue', label: t('status_suspended') },
])

interface EditForm {
  title: string
  project_id: string
  type: string
  status: string
  goal: string
  readout: string
  description: string
  tags: string[]
}

const form = reactive<EditForm>({
  title: '',
  project_id: '',
  type: '',
  status: 'Planifiée',
  goal: '',
  readout: '',
  description: '',
  tags: [],
})

const tagInput = ref('')
const saving = ref(false)
const error = ref('')

// Populate on open
watch(() => props.open, (v) => {
  if (!v || !props.experiment) return
  error.value = ''
  const e = props.experiment
  Object.assign(form, {
    title: e.title || '',
    project_id: e.project_id || '',
    type: e.type || '',
    status: e.status || 'Planifiée',
    goal: e.goal || '',
    readout: e.readout || '',
    description: e.description || '',
    tags: [...(e.tags || [])],
  })
  tagInput.value = ''
})

// Load projects if not loaded
onMounted(async () => {
  if (!store.projects.length) {
    await store.fetchProjects()
  }
})

watch(() => props.open, async (v) => {
  if (v && !store.projects.length) {
    await store.fetchProjects()
  }
})

function addTag() {
  const t = tagInput.value.trim().toLowerCase()
  if (t && !form.tags.includes(t) && form.tags.length < 20) {
    form.tags.push(t)
    tagInput.value = ''
  }
}

function removeTag(tag: string) {
  form.tags = form.tags.filter(x => x !== tag)
}

async function doSave() {
  if (!form.title.trim()) {
    error.value = t('exp_form_title_label') + ' ' + t('auth_error_required')
    return
  }
  if (!props.experiment) return

  saving.value = true
  error.value = ''
  try {
    // Find project name from store
    const project = store.projects.find(p => p.id === form.project_id)
    const payload: Partial<Experiment> = {
      title: form.title.trim(),
      project_id: form.project_id || null,
      project_name: project?.name || null,
      type: form.type || null,
      status: form.status,
      goal: form.goal || null,
      readout: form.readout || null,
      description: form.description || null,
      tags: form.tags,
    }
    const updated = await store.updateExperiment(props.experiment.id, payload)
    toast.success(t('exp_edit_saved'))
    emit('saved', updated)
  } catch (e: any) {
    error.value = e?.data?.detail || t('exp_edit_error')
    toast.error(error.value)
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.edit-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}
.field { display: flex; flex-direction: column; gap: 5px; }
.field-full { grid-column: 1 / -1; }
label { font-size: 12px; color: var(--text2); font-weight: 600; letter-spacing: .2px; }
.input {
  background: var(--surface2); border: 1px solid var(--border); border-radius: 8px;
  padding: 9px 12px; color: var(--text); font-size: 13px; font-family: inherit;
  width: 100%; box-sizing: border-box; transition: border-color .15s;
}
.input:focus { outline: none; border-color: var(--cyan); }
.textarea { resize: vertical; min-height: 80px; line-height: 1.6; }
.tags-wrap {
  background: var(--surface2); border: 1px solid var(--border); border-radius: 8px;
  padding: 6px 8px; display: flex; flex-wrap: wrap; gap: 6px; min-height: 40px;
  align-items: center; cursor: text;
}
.tags-wrap:focus-within { border-color: var(--cyan); }
.tags-chips { display: flex; flex-wrap: wrap; gap: 4px; }
.tag-chip {
  background: var(--cyan-dim); color: var(--cyan); border-radius: 12px;
  padding: 2px 8px; font-size: 12px; display: flex; align-items: center; gap: 4px;
}
.tag-rm {
  background: transparent; border: none; color: var(--cyan);
  cursor: pointer; font-size: 14px; line-height: 1; padding: 0 2px;
}
.tag-input {
  background: transparent; border: none; outline: none; color: var(--text);
  font-size: 13px; font-family: inherit; min-width: 100px; flex: 1;
}
.form-error {
  background: rgba(255,59,59,.1); border: 1px solid var(--red);
  border-radius: 6px; padding: 8px 12px; color: var(--red); font-size: 13px; margin-top: 10px;
}
.form-footer {
  display: flex; justify-content: flex-end; gap: 8px;
  margin-top: 16px; padding-top: 16px; border-top: 1px solid var(--border);
}
@media (max-width: 600px) {
  .edit-grid { grid-template-columns: 1fr; }
  .field-full { grid-column: 1; }
}
</style>
