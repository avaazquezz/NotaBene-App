<script setup lang="ts">
// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — InvModal.vue
// Create / Edit inventory item form inside AppModal
// ─────────────────────────────────────────────────────────────────────────────
import type { InventoryItem, InventoryBatch } from '~/types'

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

// ── Batch & Experiments state (8B / 8D) ─────────────────────────────────────

const batches = ref<InventoryBatch[]>([])
const loadingBatches = ref(false)
const showExhausted = ref(false)
const showBatchesSection = ref(false)
const showBatchModal = ref(false)
const editingBatch = ref<InventoryBatch | null>(null)
const { confirm: confirmDialog } = useConfirm()
const toast = useToast()

const linkedExperiments = ref<any[]>([])
const loadingLinkedExp = ref(false)
const showLinkedExpSection = ref(false)

const STATUS_LABELS = computed<Record<string, string>>(() => ({
  'En cours': t('status_in_progress'),
  'Terminée': t('status_completed'),
  'Suspendue': t('status_suspended'),
  'Planifiée': t('status_planned'),
}))

function batchStatusBadge(status: string): string {
  const m: Record<string, string> = {
    'Neuf': 'badge-grey',
    'Ouvert': 'badge-blue',
    'Agotado': 'badge-red',
    'Expiré': 'badge-red',
    'Proche péremption': 'badge-orange',
  }
  return m[status] ?? 'badge-grey'
}

function batchStatusLabel(status: string): string {
  const m: Record<string, string> = {
    'Neuf': t('inv_status_new'),
    'Ouvert': t('inv_status_open'),
    'Agotado': t('inv_batch_status_agotado'),
    'Expiré': t('inv_status_expired'),
    'Proche péremption': t('inv_status_near_expiry'),
  }
  return m[status] ?? status
}

async function loadBatches() {
  if (!props.editItem) return
  loadingBatches.value = true
  try {
    batches.value = await store.fetchBatches(props.editItem.id, showExhausted.value)
  } finally {
    loadingBatches.value = false
  }
}

async function toggleBatchesSection() {
  showBatchesSection.value = !showBatchesSection.value
  if (showBatchesSection.value && batches.value.length === 0) {
    await loadBatches()
  }
}

async function toggleShowExhausted() {
  showExhausted.value = !showExhausted.value
  await loadBatches()
}

function openAddBatch() {
  editingBatch.value = null
  showBatchModal.value = true
}

function openEditBatch(batch: InventoryBatch) {
  editingBatch.value = batch
  showBatchModal.value = true
}

async function onBatchSaved() {
  showBatchModal.value = false
  await loadBatches()
}

async function confirmDeleteBatch(batch: InventoryBatch) {
  const ok = await confirmDialog({
    title: t('inv_batch_delete_confirm'),
    message: `${t('inv_batch_lot_number')}: ${batch.lot_number || '—'}`,
    confirmLabel: t('general_delete'),
    cancelLabel: t('general_cancel'),
    variant: 'danger',
  })
  if (!ok) return
  try {
    await store.deleteBatch(batch.id)
    toast.success(t('inv_batch_deleted'))
    await loadBatches()
  } catch (e: any) {
    toast.error(t('inv_error_generic'))
  }
}

const totalActiveBatches = computed(() =>
  batches.value.filter(b => b.status !== 'Agotado').reduce((sum, b) => sum + b.quantity, 0)
)

async function toggleLinkedExpSection() {
  showLinkedExpSection.value = !showLinkedExpSection.value
  if (showLinkedExpSection.value && linkedExperiments.value.length === 0 && props.editItem) {
    loadingLinkedExp.value = true
    try {
      linkedExperiments.value = await store.fetchLinkedExperiments(props.editItem.id)
    } finally {
      loadingLinkedExp.value = false
    }
  }
}

function goToExperiment(expId: string) {
  navigateTo(`/experiments/${expId}`)
  emit('close')
}

// Additional watch to clean up extra state when modal closes
watch(() => props.open, (val) => {
  if (!val) {
    batches.value = []
    linkedExperiments.value = []
    showBatchesSection.value = false
    showLinkedExpSection.value = false
    showExhausted.value = false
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

    <!-- ── Sección Lotes (solo en edición) ──────────────────────────── -->
    <div v-if="isEdit" class="section-collapsible">
      <button class="section-toggle" @click="toggleBatchesSection">
        <span>📦 {{ t('inv_tab_batches') }}</span>
        <span class="section-toggle-count">{{ totalActiveBatches }} unidades</span>
        <svg :class="['toggle-arrow', { open: showBatchesSection }]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><path d="M6 9l6 6 6-6"/></svg>
      </button>

      <div v-if="showBatchesSection" class="section-content">
        <div class="batches-header">
          <label class="toggle-label">
            <input type="checkbox" :checked="showExhausted" @change="toggleShowExhausted" />
            {{ t('inv_batch_show_exhausted') }}
          </label>
          <button class="btn btn-sm btn-outline" @click="openAddBatch">+ {{ t('inv_batch_add') }}</button>
        </div>

        <div v-if="loadingBatches" class="section-loading">{{ t('general_loading') }}</div>
        <div v-else-if="batches.length === 0" class="section-empty">{{ t('inv_batch_empty') }}</div>
        <table v-else class="batch-table">
          <thead>
            <tr>
              <th>{{ t('inv_batch_lot_number') }}</th>
              <th>{{ t('inv_batch_qty') }}</th>
              <th>{{ t('inv_batch_expiry') }}</th>
              <th>{{ t('inv_col_status') }}</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="b in batches" :key="b.id" :class="{ 'batch-exhausted': b.status === 'Agotado' }">
              <td>{{ b.lot_number || '—' }}<span v-if="b.batch_number" class="batch-num"> / {{ b.batch_number }}</span></td>
              <td>{{ b.quantity }}</td>
              <td>{{ b.date_expiry || '—' }}</td>
              <td><span class="badge" :class="batchStatusBadge(b.status)">{{ batchStatusLabel(b.status) }}</span></td>
              <td class="batch-actions">
                <button class="icon-btn" @click="openEditBatch(b)" :title="t('general_edit')">✏️</button>
                <button class="icon-btn" @click="confirmDeleteBatch(b)" :title="t('general_delete')">🗑️</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- ── Sección Experimentos Vinculados (8D) ─────────────────────── -->
    <div v-if="isEdit" class="section-collapsible">
      <button class="section-toggle" @click="toggleLinkedExpSection">
        <span>🔬 {{ t('inv_linked_experiments') }}</span>
        <svg :class="['toggle-arrow', { open: showLinkedExpSection }]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><path d="M6 9l6 6 6-6"/></svg>
      </button>

      <div v-if="showLinkedExpSection" class="section-content">
        <div v-if="loadingLinkedExp" class="section-loading">{{ t('general_loading') }}</div>
        <div v-else-if="linkedExperiments.length === 0" class="section-empty">{{ t('inv_no_linked_experiments') }}</div>
        <div v-else class="linked-exp-list">
          <div v-for="exp in linkedExperiments" :key="exp.id" class="linked-exp-item">
            <div class="linked-exp-title">{{ exp.title }}</div>
            <div class="linked-exp-meta">
              <span class="badge badge-grey" style="font-size:10px">{{ STATUS_LABELS[exp.status] ?? exp.status }}</span>
              <span class="linked-exp-date">{{ exp.created_at?.split('T')[0] || '—' }}</span>
            </div>
            <button class="btn btn-xs btn-outline" @click="goToExperiment(exp.id)">→</button>
          </div>
        </div>
      </div>
    </div>

    <!-- Modal de batch -->
    <InvBatchModal
      v-if="showBatchModal && props.editItem"
      :open="showBatchModal"
      :item-id="props.editItem.id"
      :edit-batch="editingBatch"
      @close="showBatchModal = false"
      @saved="onBatchSaved"
    />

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

/* Secciones colapsables en modal */
.section-collapsible {
  border-top: 1px solid var(--border);
  margin-top: 16px;
}

.section-toggle {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 8px;
  background: none;
  border: none;
  padding: 12px 0;
  cursor: pointer;
  font-size: 13px;
  font-weight: 600;
  color: var(--text);
  font-family: inherit;
  text-align: left;
}

.section-toggle:hover { color: var(--cyan); }

.section-toggle-count {
  font-size: 11px;
  color: var(--muted);
  font-weight: 400;
  margin-left: 4px;
}

.toggle-arrow {
  margin-left: auto;
  transition: transform 0.2s;
}
.toggle-arrow.open { transform: rotate(180deg); }

.section-content {
  padding-bottom: 12px;
}

.section-loading,
.section-empty {
  color: var(--muted);
  font-size: 12px;
  padding: 8px 0;
  text-align: center;
}

.batches-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}

.toggle-label {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--text2);
  cursor: pointer;
}

.batch-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12px;
}
.batch-table th {
  text-align: left;
  color: var(--muted);
  font-weight: 600;
  font-size: 10px;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  padding: 4px 8px 4px 0;
  border-bottom: 1px solid var(--border);
}
.batch-table td {
  padding: 6px 8px 6px 0;
  color: var(--text);
  border-bottom: 1px solid var(--border);
}
.batch-table tr:last-child td { border-bottom: none; }
.batch-exhausted td { opacity: 0.4; }
.batch-num { color: var(--muted); }
.batch-actions { display: flex; gap: 4px; }

.badge {
  display: inline-block;
  padding: 1px 7px;
  border-radius: 10px;
  font-size: 11px;
  font-weight: 700;
}
.badge-grey { background: var(--surface); color: var(--muted); }
.badge-blue { background: rgba(6,182,212,0.12); color: var(--cyan, #06b6d4); }
.badge-red { background: rgba(239,68,68,0.1); color: var(--red, #ef4444); }
.badge-orange { background: rgba(245,158,11,0.12); color: var(--orange, #f59e0b); }

.icon-btn {
  background: transparent;
  border: 1px solid var(--border);
  border-radius: 4px;
  padding: 2px 6px;
  font-size: 12px;
  cursor: pointer;
  transition: border-color .15s;
}
.icon-btn:hover { border-color: var(--cyan); }

.linked-exp-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.linked-exp-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 8px;
  background: var(--surface2, var(--surface));
  border-radius: 6px;
  font-size: 12px;
}

.linked-exp-title {
  flex: 1;
  font-weight: 500;
  color: var(--text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.linked-exp-meta {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}

.linked-exp-date {
  color: var(--muted);
  font-size: 11px;
}

.btn-xs {
  font-size: 11px;
  padding: 2px 8px;
}

.btn-sm {
  font-size: 12px;
  padding: 4px 10px;
}

.btn-outline {
  background: transparent;
  border: 1px solid var(--border);
  color: var(--text2);
  border-radius: 6px;
  cursor: pointer;
  font-family: inherit;
  transition: border-color .15s, color .15s;
}
.btn-outline:hover { border-color: var(--cyan); color: var(--cyan); }
</style>
