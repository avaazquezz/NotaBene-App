<!-- ─────────────────────────────────────────────────────────────────────────────
  InventoryPickerModal — Select inventory item to link to experiment reagent
  OLA-1 Tarea 2
────────────────────────────────────────────────────────────────────────────── -->
<template>
  <AppModal :open="open" :title="t('inv_picker_title')" width="860px" @close="$emit('close')">
    <div class="picker-body">
      <!-- Search -->
      <div class="search-wrap">
        <span class="search-icon">🔍</span>
        <input
          v-model="search"
          class="search-input"
          :placeholder="t('inv_picker_search')"
          autofocus
        />
        <button v-if="search" class="clear-btn" @click="search = ''">×</button>
      </div>

      <!-- Loading -->
      <div v-if="loading" class="loading-state">{{ t('inv_picker_loading') }}</div>

      <!-- Table -->
      <div v-else class="table-wrap">
        <table class="inv-table">
          <thead>
            <tr>
              <th>{{ t('inv_picker_col_name') }}</th>
              <th>{{ t('inv_picker_col_cat') }}</th>
              <th>{{ t('inv_picker_col_supplier') }}</th>
              <th>{{ t('inv_picker_col_ref') }}</th>
              <th>{{ t('inv_picker_col_lot') }}</th>
              <th>{{ t('inv_picker_col_qty') }}</th>
              <th>{{ t('inv_picker_col_expiry') }}</th>
              <th>{{ t('inv_picker_col_loc') }}</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="!filteredItems.length">
              <td colspan="9" class="empty-cell">{{ t('inv_picker_empty') }}</td>
            </tr>
            <tr
              v-for="item in filteredItems"
              :key="item.id"
              class="item-row"
              :class="{ selected: selectedId === item.id }"
              @click="selectItem(item)"
            >
              <td class="col-name">{{ item.name }}</td>
              <td>{{ item.category || '—' }}</td>
              <td>{{ item.supplier || '—' }}</td>
              <td>{{ item.reference || '—' }}</td>
              <td>{{ item.lot || item.batch || '—' }}</td>
              <td>{{ item.quantity }} {{ item.unit || '' }}</td>
              <td>{{ item.date_expiry ? formatDate(item.date_expiry) : '—' }}</td>
              <td>{{ item.location || '—' }}</td>
              <td>
                <button class="btn btn-sm btn-blue" @click.stop="confirmItem(item)">
                  {{ t('inv_picker_select') }}
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Quantity input for selected item -->
      <div v-if="selectedItem" class="qty-section">
        <div class="qty-label">
          <strong>{{ selectedItem.name }}</strong> — {{ t('inv_picker_use_qty_label') }}
        </div>
        <div class="qty-row">
          <input
            v-model="usedQty"
            type="text"
            class="qty-input"
            :placeholder="`ex: 5 ${selectedItem.unit || 'µL'}`"
          />
          <AppButton variant="blue" :loading="false" @click="emitSelected">
            {{ t('inv_picker_confirm') }}
          </AppButton>
        </div>
      </div>
    </div>
  </AppModal>
</template>

<script setup lang="ts">
import type { InventoryItem } from '~/types'
const { t } = useI18n()
const { fmtDate } = useI18nDate()

const props = defineProps<{
  open: boolean
}>()

const emit = defineEmits<{
  close: []
  select: [item: InventoryItem & { used_qty: string }]
}>()

const { $api } = useNuxtApp()
const search = ref('')
const loading = ref(false)
const items = ref<InventoryItem[]>([])
const selectedId = ref<string | null>(null)
const selectedItem = ref<InventoryItem | null>(null)
const usedQty = ref('')

const filteredItems = computed(() => {
  if (!search.value.trim()) return items.value
  const q = search.value.toLowerCase()
  return items.value.filter(i =>
    [i.name, i.supplier, i.reference, i.lot, i.batch, i.category, i.location]
      .some(v => v?.toLowerCase().includes(q))
  )
})

watch(() => props.open, async (v) => {
  if (v) {
    selectedId.value = null
    selectedItem.value = null
    usedQty.value = ''
    search.value = ''
    await loadInventory()
  }
})

async function loadInventory() {
  loading.value = true
  try {
    const res = await ($api as any)('/api/inventory?limit=200')
    items.value = res.items || res || []
  } catch {
    items.value = []
  } finally {
    loading.value = false
  }
}

function selectItem(item: InventoryItem) {
  selectedId.value = item.id
  selectedItem.value = item
  usedQty.value = ''
}

function confirmItem(item: InventoryItem) {
  selectedId.value = item.id
  selectedItem.value = item
}

function emitSelected() {
  if (!selectedItem.value) return
  emit('select', { ...selectedItem.value, used_qty: usedQty.value })
}

function formatDate(d: string) {
  return fmtDate(d)
}
</script>

<style scoped>
.picker-body { display: flex; flex-direction: column; gap: 14px; }
.search-wrap {
  display: flex; align-items: center; gap: 8px;
  background: var(--surface2); border: 1.5px solid var(--border2); border-radius: 8px;
  padding: 8px 14px;
}
.search-wrap:focus-within { border-color: var(--cyan); }
.search-icon { color: var(--muted); font-size: 14px; flex-shrink: 0; }
.search-input {
  background: transparent; border: none; color: var(--text); width: 100%;
  outline: none; font-size: 13px; font-family: inherit;
}
.search-input::placeholder { color: var(--muted); }
.clear-btn {
  background: transparent; border: none; color: var(--muted);
  cursor: pointer; font-size: 16px; line-height: 1; padding: 0;
}
.loading-state { text-align: center; color: var(--muted); padding: 32px; }
.table-wrap { max-height: 380px; overflow-y: auto; border: 1px solid var(--border); border-radius: 8px; }
.inv-table { width: 100%; border-collapse: collapse; font-size: 12px; }
.inv-table th {
  background: var(--surface2); padding: 8px 10px; text-align: left;
  font-size: 11px; font-weight: 700; color: var(--text2); text-transform: uppercase;
  letter-spacing: .4px; border-bottom: 1px solid var(--border); white-space: nowrap;
  position: sticky; top: 0; z-index: 1;
}
.inv-table td { padding: 8px 10px; border-bottom: 1px solid var(--border); color: var(--text); }
.item-row { cursor: pointer; transition: background .12s; }
.item-row:hover td { background: var(--surface); }
.item-row.selected td { background: var(--cyan-dim); }
.col-name { font-weight: 600; }
.empty-cell { text-align: center; color: var(--muted); padding: 24px !important; }
.qty-section {
  background: var(--surface); border: 1.5px solid var(--cyan); border-radius: 8px;
  padding: 14px 16px; display: flex; flex-direction: column; gap: 10px;
}
.qty-label { font-size: 13px; color: var(--text2); }
.qty-row { display: flex; gap: 10px; align-items: center; }
.qty-input {
  flex: 1; background: var(--surface2); border: 1px solid var(--border);
  border-radius: 6px; padding: 8px 10px; color: var(--text); font-size: 13px;
  font-family: inherit;
}
.qty-input:focus { outline: none; border-color: var(--cyan); }
</style>
