<script setup lang="ts">
import type { InventoryBatch } from '~/types'

const props = defineProps<{
  open: boolean
  itemId: string
  editBatch?: InventoryBatch | null
}>()

const emit = defineEmits<{
  close: []
  saved: []
}>()

const { t } = useI18n()
const store = useInventoryStore()
const toast = useToast()

const isEdit = computed(() => !!props.editBatch)

const form = reactive({
  lot_number: '',
  batch_number: '',
  quantity: 0,
  date_reception: '',
  date_ouverture: '',
  date_expiry: '',
  conditions: '',
  location: '',
  notes: '',
})

const submitting = ref(false)
const error = ref('')

function resetForm() {
  form.lot_number = props.editBatch?.lot_number || ''
  form.batch_number = props.editBatch?.batch_number || ''
  form.quantity = props.editBatch?.quantity ?? 0
  form.date_reception = props.editBatch?.date_reception || ''
  form.date_ouverture = props.editBatch?.date_ouverture || ''
  form.date_expiry = props.editBatch?.date_expiry || ''
  form.conditions = props.editBatch?.conditions || ''
  form.location = props.editBatch?.location || ''
  form.notes = props.editBatch?.notes || ''
  error.value = ''
}

async function onSubmit() {
  submitting.value = true
  error.value = ''
  try {
    const payload: Record<string, unknown> = {
      lot_number: form.lot_number || null,
      batch_number: form.batch_number || null,
      quantity: form.quantity,
      date_reception: form.date_reception || null,
      date_ouverture: form.date_ouverture || null,
      date_expiry: form.date_expiry || null,
      conditions: form.conditions || null,
      location: form.location || null,
      notes: form.notes || null,
    }
    if (isEdit.value && props.editBatch) {
      await store.updateBatch(props.editBatch.id, payload)
      toast.success(t('inv_batch_updated'))
    } else {
      await store.createBatch(props.itemId, payload)
      toast.success(t('inv_batch_added'))
    }
    emit('saved')
    emit('close')
  } catch (e: any) {
    error.value = e?.data?.detail || t('inv_error_generic')
  } finally {
    submitting.value = false
  }
}

function onClose() {
  resetForm()
  emit('close')
}

watch(() => props.open, (val) => {
  if (val) resetForm()
})
</script>

<template>
  <AppModal
    :open="open"
    :title="isEdit ? t('inv_batch_title') : t('inv_batch_add')"
    width="520px"
    @close="onClose"
  >
    <form @submit.prevent="onSubmit" class="batch-form">
      <div class="form-grid">
        <div class="form-group">
          <label>{{ t('inv_batch_lot_number') }}</label>
          <input v-model="form.lot_number" type="text" class="input" />
        </div>

        <div class="form-group">
          <label>{{ t('inv_batch_batch_number') }}</label>
          <input v-model="form.batch_number" type="text" class="input" />
        </div>

        <div class="form-group">
          <label>{{ t('inv_batch_qty') }}</label>
          <input v-model.number="form.quantity" type="number" min="0" class="input" />
        </div>

        <div class="form-group">
          <label>{{ t('inv_date_reception') }}</label>
          <input v-model="form.date_reception" type="date" class="input" />
        </div>

        <div class="form-group">
          <label>{{ t('inv_date_ouverture') }}</label>
          <input v-model="form.date_ouverture" type="date" class="input" />
        </div>

        <div class="form-group">
          <label>{{ t('inv_batch_expiry') }}</label>
          <input v-model="form.date_expiry" type="date" class="input" />
        </div>

        <div class="form-group">
          <label>{{ t('inv_conditions') }}</label>
          <input v-model="form.conditions" type="text" class="input" :placeholder="t('inv_conditions_placeholder')" />
        </div>

        <div class="form-group">
          <label>{{ t('inv_location') }}</label>
          <input v-model="form.location" type="text" class="input" :placeholder="t('inv_location_placeholder')" />
        </div>

        <div class="form-group full-width">
          <label>{{ t('inv_notes') }}</label>
          <textarea v-model="form.notes" class="input" rows="2" :placeholder="t('inv_notes_placeholder')"></textarea>
        </div>
      </div>

      <div v-if="error" class="form-error">{{ error }}</div>
    </form>

    <template #footer>
      <button class="btn btn-ghost" @click="onClose">{{ t('general_cancel') }}</button>
      <button class="btn btn-blue" :disabled="submitting" @click="onSubmit">
        {{ submitting ? t('general_loading') : isEdit ? t('general_save') : t('inv_batch_add') }}
      </button>
    </template>
  </AppModal>
</template>

<style scoped>
.batch-form { padding: 0; }
.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}
.form-group { display: flex; flex-direction: column; gap: 5px; }
.form-group.full-width { grid-column: 1 / -1; }
.form-group label {
  font-size: 12px;
  color: var(--text2);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}
.input {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 8px 10px;
  color: var(--text);
  font-size: 13px;
  font-family: inherit;
  transition: border-color .15s;
}
.input:focus { outline: none; border-color: var(--cyan); }
textarea.input { resize: vertical; min-height: 60px; }
.form-error {
  margin-top: 12px;
  padding: 8px 12px;
  background: rgba(239,68,68,0.1);
  color: var(--red, #ef4444);
  border-radius: 6px;
  font-size: 12px;
}
.btn-ghost {
  background: transparent;
  color: var(--text2);
  border: 1px solid var(--border);
}
</style>
