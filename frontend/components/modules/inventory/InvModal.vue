<script setup lang="ts">
// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — InvModal.vue
// Create / Edit inventory item form inside AppModal
// ─────────────────────────────────────────────────────────────────────────────
import type { InventoryItem } from '~/types'

const props = defineProps<{
  open: boolean
  editItem?: InventoryItem | null
}>()

const emit = defineEmits<{
  close: []
  saved: [item: InventoryItem]
}>()

const { t } = useI18n()
const store = useInventoryStore()

const isEdit = computed(() => !!props.editItem)

const form = reactive({
  name: props.editItem?.name || '',
  category: props.editItem?.category || '',
  supplier: props.editItem?.supplier || '',
  reference: props.editItem?.reference || '',
  quantity: props.editItem?.quantity ?? 0,
  unit: props.editItem?.unit || '',
  threshold: props.editItem?.threshold ?? 2,
  location: props.editItem?.location || '',
  lot: props.editItem?.lot || '',
  batch: props.editItem?.batch || '',
  conditions: props.editItem?.conditions || '',
  date_reception: props.editItem?.date_reception || '',
  date_ouverture: props.editItem?.date_ouverture || '',
  date_expiry: props.editItem?.date_expiry || '',
  notes: props.editItem?.notes || '',
})

const submitting = ref(false)
const error = ref('')

function resetForm() {
  form.name = ''
  form.category = ''
  form.supplier = ''
  form.reference = ''
  form.quantity = 0
  form.unit = ''
  form.threshold = 2
  form.location = ''
  form.lot = ''
  form.batch = ''
  form.conditions = ''
  form.date_reception = ''
  form.date_ouverture = ''
  form.date_expiry = ''
  form.notes = ''
  error.value = ''
}

async function onSubmit() {
  if (!form.name.trim()) {
    error.value = t('inv_error_name_required')
    return
  }
  submitting.value = true
  error.value = ''
  try {
    const payload: Record<string, unknown> = {
      name: form.name.trim(),
      category: form.category || null,
      supplier: form.supplier || null,
      reference: form.reference || null,
      quantity: form.quantity,
      unit: form.unit || null,
      threshold: form.threshold,
      location: form.location || null,
      lot: form.lot || null,
      batch: form.batch || null,
      conditions: form.conditions || null,
      date_reception: form.date_reception || null,
      date_ouverture: form.date_ouverture || null,
      date_expiry: form.date_expiry || null,
      notes: form.notes || null,
    }

    let item: InventoryItem
    if (isEdit.value && props.editItem) {
      item = await store.updateItem(props.editItem.id, payload)
    } else {
      item = await store.createItem(payload)
    }
    emit('saved', item)
    resetForm()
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
  if (val && props.editItem) {
    form.name = props.editItem.name
    form.category = props.editItem.category || ''
    form.supplier = props.editItem.supplier || ''
    form.reference = props.editItem.reference || ''
    form.quantity = props.editItem.quantity
    form.unit = props.editItem.unit || ''
    form.threshold = props.editItem.threshold
    form.location = props.editItem.location || ''
    form.lot = props.editItem.lot || ''
    form.batch = props.editItem.batch || ''
    form.conditions = props.editItem.conditions || ''
    form.date_reception = props.editItem.date_reception || ''
    form.date_ouverture = props.editItem.date_ouverture || ''
    form.date_expiry = props.editItem.date_expiry || ''
    form.notes = props.editItem.notes || ''
  } else if (val) {
    resetForm()
  }
})
</script>

<template>
  <AppModal
    :open="open"
    :title="isEdit ? t('inv_edit_title') : t('inv_add_title')"
    width="600px"
    @close="onClose"
  >
    <form @submit.prevent="onSubmit" class="inv-form">
      <div class="form-grid">
        <div class="form-group full-width">
          <label>{{ t('inv_name') }} *</label>
          <input v-model="form.name" type="text" class="input" :placeholder="t('inv_name_placeholder')" />
        </div>

        <div class="form-group">
          <label>{{ t('inv_category') }}</label>
          <input v-model="form.category" type="text" class="input" :placeholder="t('inv_category_placeholder')" />
        </div>

        <div class="form-group">
          <label>{{ t('inv_location') }}</label>
          <input v-model="form.location" type="text" class="input" :placeholder="t('inv_location_placeholder')" />
        </div>

        <div class="form-group">
          <label>{{ t('inv_supplier') }}</label>
          <input v-model="form.supplier" type="text" class="input" :placeholder="t('inv_supplier_placeholder')" />
        </div>

        <div class="form-group">
          <label>{{ t('inv_reference') }}</label>
          <input v-model="form.reference" type="text" class="input" :placeholder="t('inv_ref_placeholder')" />
        </div>

        <div class="form-group">
          <label>{{ t('inv_quantity') }}</label>
          <input v-model.number="form.quantity" type="number" min="0" class="input" />
        </div>

        <div class="form-group">
          <label>{{ t('inv_unit') }}</label>
          <input v-model="form.unit" type="text" class="input" :placeholder="t('inv_unit_placeholder')" />
        </div>

        <div class="form-group">
          <label>{{ t('inv_threshold') }}</label>
          <input v-model.number="form.threshold" type="number" min="0" class="input" />
        </div>

        <div class="form-group">
          <label>{{ t('inv_lot') }}</label>
          <input v-model="form.lot" type="text" class="input" />
        </div>

        <div class="form-group">
          <label>{{ t('inv_batch') }}</label>
          <input v-model="form.batch" type="text" class="input" />
        </div>

        <div class="form-group">
          <label>{{ t('inv_conditions') }}</label>
          <input v-model="form.conditions" type="text" class="input" :placeholder="t('inv_conditions_placeholder')" />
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
          <label>{{ t('inv_date_expiry') }}</label>
          <input v-model="form.date_expiry" type="date" class="input" />
        </div>

        <div class="form-group full-width">
          <label>{{ t('inv_notes') }}</label>
          <textarea v-model="form.notes" class="input" rows="3" :placeholder="t('inv_notes_placeholder')"></textarea>
        </div>
      </div>

      <div v-if="error" class="form-error">{{ error }}</div>
    </form>

    <template #footer>
      <button class="btn btn-ghost" @click="onClose">{{ t('general_cancel') }}</button>
      <button class="btn btn-blue" :disabled="submitting" @click="onSubmit">
        {{ submitting ? t('general_loading') : isEdit ? t('general_save') : t('general_create') }}
      </button>
    </template>
  </AppModal>
</template>

<style scoped>
.inv-form { padding: 0; }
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
  background: var(--red-l);
  color: var(--red);
  border-radius: 6px;
  font-size: 12px;
}
.btn-ghost {
  background: transparent;
  color: var(--text2);
  border: 1px solid var(--border);
}
.btn-ghost:hover { border-color: var(--text2); color: var(--text); }
</style>
