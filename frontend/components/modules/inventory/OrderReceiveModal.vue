<script setup lang="ts">
// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — OrderReceiveModal.vue
// Mark an order as received — confirm qty, lot, expiry, location
// ─────────────────────────────────────────────────────────────────────────────
import type { Order } from '~/types'

const props = defineProps<{
  open: boolean
  order: Order | null
}>()

const emit = defineEmits<{
  close: []
  received: []
}>()

const { t } = useI18n()
const store = useInventoryStore()

const form = reactive({
  quantity: 0,
  lot: '',
  expiry: '',
  location: '',
})

const submitting = ref(false)
const error = ref('')

function resetForm() {
  form.quantity = props.order?.quantity ?? 0
  form.lot = ''
  form.expiry = ''
  form.location = ''
  error.value = ''
}

async function onSubmit() {
  if (!props.order) return
  submitting.value = true
  error.value = ''
  try {
    const payload: Record<string, unknown> = {
      quantity: form.quantity || null,
      lot: form.lot || null,
      expiry: form.expiry || null,
      location: form.location || null,
    }
    await store.receiveOrder(props.order.id, payload)
    emit('received')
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
  if (val && props.order) {
    form.quantity = props.order.quantity
    form.lot = ''
    form.expiry = ''
    form.location = ''
  }
})
</script>

<template>
  <AppModal
    :open="open"
    :title="t('order_receive_title')"
    width="480px"
    @close="onClose"
  >
    <div v-if="order" class="receive-info">
      <p><strong>{{ order.product_name }}</strong></p>
      <p class="receive-meta">
        {{ order.supplier || '—' }} · Réf: {{ order.reference || '—' }}
      </p>
    </div>

    <!-- Banner informativo sobre batch (8C) -->
    <div v-if="order?.inventory_id" class="batch-info-banner">
      📦 {{ t('order_receive_batch_info') }}
    </div>

    <form @submit.prevent="onSubmit" class="receive-form">
      <div class="form-grid">
        <div class="form-group">
          <label>{{ t('order_receive_qty') }}</label>
          <input v-model.number="form.quantity" type="number" min="0" class="input" />
        </div>

        <div class="form-group">
          <label>{{ t('inv_lot') }}</label>
          <input v-model="form.lot" type="text" class="input" />
        </div>

        <div class="form-group">
          <label>{{ t('order_receive_expiry') }}</label>
          <input v-model="form.expiry" type="date" class="input" />
        </div>

        <div class="form-group">
          <label>{{ t('order_receive_location') }}</label>
          <input v-model="form.location" type="text" class="input" :placeholder="t('inv_location_placeholder')" />
        </div>
      </div>

      <div v-if="error" class="form-error">{{ error }}</div>
    </form>

    <template #footer>
      <button class="btn btn-ghost" @click="onClose">{{ t('general_cancel') }}</button>
      <button class="btn btn-green" :disabled="submitting" @click="onSubmit">
        {{ submitting ? t('general_loading') : t('order_receive_confirm') }}
      </button>
    </template>
  </AppModal>
</template>

<style scoped>
.receive-info {
  background: var(--surface);
  border-radius: 8px;
  padding: 12px;
  margin-bottom: 16px;
}
.receive-meta { color: var(--text2); font-size: 12px; margin-top: 4px; }
.receive-form { padding: 0; }
.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}
.form-group { display: flex; flex-direction: column; gap: 5px; }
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
.btn-green {
  background: linear-gradient(135deg, #00b85c, #00e676);
  color: #fff;
}
.btn-green:hover { filter: brightness(1.1); }
.batch-info-banner {
  background: rgba(6,182,212,0.08);
  border: 1px solid var(--cyan, #06b6d4);
  border-radius: 6px;
  padding: 8px 12px;
  font-size: 12px;
  color: var(--cyan, #06b6d4);
  margin-bottom: 16px;
}
</style>
