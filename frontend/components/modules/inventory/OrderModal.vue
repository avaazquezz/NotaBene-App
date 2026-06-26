<script setup lang="ts">
// NotaBene — OrderModal.vue
import type { Order } from '~/types'

const props = defineProps<{
  open: boolean
  editOrder?: Order | null
  invItems?: { id: string; name: string }[]
}>()

const emit = defineEmits<{
  close: []
  saved: [order: Order]
}>()

const { t } = useI18n()
const store = useInventoryStore()

const isEdit = computed(() => !!props.editOrder)

const ORDER_STATUSES = computed(() => [
  { value: 'a_commander', label: t('order_status_to_order') },
  { value: 'en_cours', label: t('order_status_in_progress') },
  { value: 'recu', label: t('order_status_received') },
  { value: 'retard', label: t('order_status_delayed') },
  { value: 'annule', label: t('order_status_cancelled') },
])

const form = reactive({
  product_name: props.editOrder?.product_name || '',
  inventory_id: props.editOrder?.inventory_id || '',
  supplier: props.editOrder?.supplier || '',
  reference: props.editOrder?.reference || '',
  quantity: props.editOrder?.quantity ?? 1,
  unit: props.editOrder?.unit || '',
  unit_price: props.editOrder?.unit_price ?? null as number | null,
  status: props.editOrder?.status || 'a_commander',
  urgency: props.editOrder?.urgency || '',
  responsible: props.editOrder?.responsible || '',
  order_date: props.editOrder?.order_date || '',
  delivery_date: props.editOrder?.delivery_date || '',
  link: props.editOrder?.link || '',
  notes: props.editOrder?.notes || '',
})

const submitting = ref(false)
const error = ref('')

function resetForm() {
  form.product_name = ''
  form.inventory_id = ''
  form.supplier = ''
  form.reference = ''
  form.quantity = 1
  form.unit = ''
  form.unit_price = null
  form.status = 'a_commander'
  form.urgency = ''
  form.responsible = ''
  form.order_date = ''
  form.delivery_date = ''
  form.link = ''
  form.notes = ''
  error.value = ''
}

async function onSubmit() {
  if (!form.product_name.trim()) {
    error.value = t('inv_error_name_required')
    return
  }
  submitting.value = true
  error.value = ''
  try {
    const payload: Record<string, unknown> = {
      product_name: form.product_name.trim(),
      inventory_id: form.inventory_id || null,
      supplier: form.supplier || null,
      reference: form.reference || null,
      quantity: form.quantity,
      unit: form.unit || null,
      unit_price: form.unit_price,
      status: form.status,
      urgency: form.urgency || null,
      responsible: form.responsible || null,
      order_date: form.order_date || null,
      delivery_date: form.delivery_date || null,
      link: form.link || null,
      notes: form.notes || null,
    }

    let order: Order
    if (isEdit.value && props.editOrder) {
      order = await store.updateOrder(props.editOrder.id, payload)
    } else {
      order = await store.createOrder(payload)
    }
    emit('saved', order)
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
  if (val && props.editOrder) {
    form.product_name = props.editOrder.product_name || ''
    form.inventory_id = props.editOrder.inventory_id || ''
    form.supplier = props.editOrder.supplier || ''
    form.reference = props.editOrder.reference || ''
    form.quantity = props.editOrder.quantity
    form.unit = props.editOrder.unit || ''
    form.unit_price = props.editOrder.unit_price ?? null
    form.status = props.editOrder.status
    form.urgency = props.editOrder.urgency || ''
    form.responsible = props.editOrder.responsible || ''
    form.order_date = props.editOrder.order_date || ''
    form.delivery_date = props.editOrder.delivery_date || ''
    form.link = props.editOrder.link || ''
    form.notes = props.editOrder.notes || ''
  } else if (val) {
    resetForm()
  }
})
</script>

<template>
  <AppModal
    :open="open"
    :title="isEdit ? t('order_edit_title') : t('order_add_title')"
    width="600px"
    @close="onClose"
  >
    <form @submit.prevent="onSubmit" class="order-form">
      <div class="form-grid">
        <div class="form-group full-width">
          <label>{{ t('order_product_name') }} *</label>
          <input v-model="form.product_name" type="text" class="input" :placeholder="t('order_product_placeholder')" />
        </div>

        <div v-if="invItems?.length" class="form-group">
          <label>{{ t('order_link_inventory') }}</label>
          <select v-model="form.inventory_id" class="input">
            <option value="">— {{ t('order_no_link') }} —</option>
            <option v-for="inv in invItems" :key="inv.id" :value="inv.id">{{ inv.name }}</option>
          </select>
        </div>

        <div class="form-group">
          <label>{{ t('order_supplier') }}</label>
          <input v-model="form.supplier" type="text" class="input" />
        </div>

        <div class="form-group">
          <label>{{ t('order_reference') }}</label>
          <input v-model="form.reference" type="text" class="input" />
        </div>

        <div class="form-group">
          <label>{{ t('inv_quantity') }}</label>
          <input v-model.number="form.quantity" type="number" min="0" class="input" />
        </div>

        <div class="form-group">
          <label>{{ t('inv_unit') }}</label>
          <input v-model="form.unit" type="text" class="input" />
        </div>

        <div class="form-group">
          <label>{{ t('order_unit_price') }}</label>
          <input v-model.number="form.unit_price" type="number" step="0.01" min="0" class="input" />
        </div>

        <div class="form-group">
          <label>{{ t('order_status') }}</label>
          <select v-model="form.status" class="input">
            <option v-for="s in ORDER_STATUSES" :key="s.value" :value="s.value">{{ s.label }}</option>
          </select>
        </div>

        <div class="form-group">
          <label>{{ t('order_urgency') }}</label>
          <select v-model="form.urgency" class="input">
            <option value="">—</option>
            <option value="low">Basse</option>
            <option value="medium">Moyenne</option>
            <option value="high">Haute</option>
          </select>
        </div>

        <div class="form-group">
          <label>{{ t('order_responsible') }}</label>
          <input v-model="form.responsible" type="text" class="input" />
        </div>

        <div class="form-group">
          <label>{{ t('order_date') }}</label>
          <input v-model="form.order_date" type="date" class="input" />
        </div>

        <div class="form-group">
          <label>{{ t('order_delivery_date') }}</label>
          <input v-model="form.delivery_date" type="date" class="input" />
        </div>

        <div class="form-group">
          <label>{{ t('order_link') }}</label>
          <input v-model="form.link" type="url" class="input" placeholder="https://..." />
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
        {{ submitting ? t('general_loading') : isEdit ? t('general_save') : t('general_create') }}
      </button>
    </template>
  </AppModal>
</template>

<style scoped>
.order-form { padding: 0; }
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
