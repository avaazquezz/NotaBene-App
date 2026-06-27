<!-- ─────────────────────────────────────────────────────────────────────────────
  ExpReagentTable — Reactivos y elementos usados (OLA-1 Tarea 2)
  Supports: inventory linking with snapshot, manual entry, extended types
────────────────────────────────────────────────────────────────────────────── -->
<template>
  <div class="reagent-section">
    <h3 class="section-title">{{ t('exp_reagents_section_title') }}</h3>

    <!-- Toolbar -->
    <div class="toolbar">
      <button class="btn btn-outline btn-sm" @click="showPicker = true">
        {{ t('exp_reagent_from_inv') }}
      </button>
      <button class="btn btn-outline btn-sm" @click="addManual">
        {{ t('exp_reagent_manual') }}
      </button>
      <AppButton variant="blue" size="sm" :loading="saving" :disabled="!dirty" @click="doSave">
        {{ t('exp_reagent_save') }}
      </AppButton>
      <span v-if="dirty" class="unsaved-label">{{ t('exp_reagent_unsaved') }}</span>
    </div>

    <!-- Table -->
    <div class="table-wrap">
      <table class="reagent-table">
        <thead>
          <tr>
            <th>{{ t('exp_reagent_col_type') }}</th>
            <th>{{ t('exp_reagent_col_name') }}</th>
            <th>{{ t('exp_reagent_col_ref') }}</th>
            <th>{{ t('exp_reagent_col_lot') }}</th>
            <th>{{ t('exp_reagent_col_supplier') }}</th>
            <th>{{ t('exp_reagent_col_qty') }}</th>
            <th>{{ t('exp_reagent_col_unit') }}</th>
            <th>Dilution</th>
            <th>{{ t('exp_reagent_col_location') }}</th>
            <th>{{ t('exp_reagent_col_expiry') }}</th>
            <th>{{ t('exp_reagent_col_comment') }}</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(p, i) in localProducts" :key="i" :class="{ 'from-inv': !!p.inventory_item_id }">
            <!-- Type -->
            <td>
              <select v-model="p.type" class="inline-select" @change="markDirty">
                <option value="">—</option>
                <option v-for="tp in REAGENT_TYPES" :key="tp.value" :value="tp.value">{{ tp.label }}</option>
              </select>
            </td>
            <!-- Name -->
            <td>
              <div class="name-cell">
                <span v-if="p.inventory_item_id" class="inv-badge" :title="t('exp_reagent_snapshot_label')">📦</span>
                <input v-model="p.name" class="inline-input" @input="markDirty" />
              </div>
            </td>
            <!-- Reference -->
            <td><input v-model="p.reference" class="inline-input" @input="markDirty" /></td>
            <!-- Lot -->
            <td><input v-model="p.lot" class="inline-input" @input="markDirty" /></td>
            <!-- Supplier -->
            <td><input v-model="p.supplier" class="inline-input" @input="markDirty" /></td>
            <!-- Qty -->
            <td><input v-model="p.qty" class="inline-input" style="width:60px" @input="markDirty" /></td>
            <!-- Unit -->
            <td><input v-model="p.unit" class="inline-input" style="width:60px" @input="markDirty" /></td>
            <!-- Dilution -->
            <td><input v-model="p.dilution" class="inline-input" style="width:80px" @input="markDirty" /></td>
            <!-- Location -->
            <td><input v-model="p.location" class="inline-input" @input="markDirty" /></td>
            <!-- Expiry -->
            <td><input v-model="p.date_expiry" type="date" class="inline-input" @input="markDirty" /></td>
            <!-- Comment -->
            <td><input v-model="p.comment" class="inline-input" @input="markDirty" /></td>
            <!-- Delete -->
            <td><button class="icon-btn" @click="removeProduct(i)">🗑️</button></td>
          </tr>
          <tr v-if="!localProducts.length">
            <td colspan="12">
              <div class="empty-row">{{ t('exp_no_reagents') }}</div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Inventory Picker Modal -->
    <InventoryPickerModal
      :open="showPicker"
      @close="showPicker = false"
      @select="onInventorySelect"
    />
  </div>
</template>

<script setup lang="ts">
import type { Product, InventoryItem } from '~/types'
const { t } = useI18n()

const props = defineProps<{
  products: Product[]
  expId: string
}>()

const emit = defineEmits<{
  save: [products: Product[]]
}>()

const dirty = ref(false)
const saving = ref(false)
const showPicker = ref(false)
const localProducts = ref<Product[]>([])

const REAGENT_TYPES = computed(() => [
  { value: 'primary_ab',   label: t('exp_reagent_type_primary_ab') },
  { value: 'secondary_ab', label: t('exp_reagent_type_secondary_ab') },
  { value: 'reagent',      label: t('exp_reagent_type_reagent') },
  { value: 'kit',          label: t('exp_reagent_type_kit') },
  { value: 'buffer',       label: t('exp_reagent_type_buffer') },
  { value: 'enzyme',       label: t('exp_reagent_type_enzyme') },
  { value: 'probe',        label: t('exp_reagent_type_probe') },
  { value: 'solvent',      label: t('exp_reagent_type_solvent') },
  { value: 'consumable',   label: t('exp_reagent_type_consumable') },
  { value: 'other',        label: t('exp_reagent_type_other') },
])

watch(() => props.products, (val) => {
  localProducts.value = JSON.parse(JSON.stringify(val || []))
  dirty.value = false
}, { immediate: true })

function markDirty() { dirty.value = true }

function addManual() {
  localProducts.value.push({
    inventory_item_id: null,
    type: '',
    name: '', reference: '', lot: '', supplier: '',
    qty: '', unit: '', dilution: '', channel: '', conditions: '',
    comment: '', date_expiry: '', location: '',
    used_at: new Date().toISOString().slice(0, 10),
  })
  dirty.value = true
}

function removeProduct(i: number) {
  localProducts.value.splice(i, 1)
  dirty.value = true
}

function onInventorySelect(item: InventoryItem & { used_qty: string }) {
  // Build immutable snapshot of the inventory item
  const snapshot: Product = {
    inventory_item_id: item.id,
    type: categoryToType(item.category),
    name: item.name,
    reference: item.reference || '',
    lot: item.lot || item.batch || '',
    supplier: item.supplier || '',
    qty: item.used_qty || '',
    unit: item.unit || '',
    dilution: '',
    channel: '',
    conditions: item.conditions || '',
    comment: '',
    date_expiry: item.date_expiry || '',
    location: item.location || '',
    used_at: new Date().toISOString().slice(0, 10),
  }
  localProducts.value.push(snapshot)
  dirty.value = true
  showPicker.value = false
}

function categoryToType(category: string | null): string {
  if (!category) return 'other'
  const c = category.toLowerCase()
  if (c.includes('anticorps') || c.includes('antibody') || c.includes('anticuerpo')) {
    return 'primary_ab'
  }
  if (c.includes('kit')) return 'kit'
  if (c.includes('tampon') || c.includes('buffer')) return 'buffer'
  if (c.includes('enzyme') || c.includes('enzima')) return 'enzyme'
  if (c.includes('solvant') || c.includes('solvent')) return 'solvent'
  if (c.includes('consommable') || c.includes('consumable')) return 'consumable'
  return 'reagent'
}

function doSave() {
  emit('save', localProducts.value)
  dirty.value = false
}
</script>

<style scoped>
.reagent-section { display: flex; flex-direction: column; gap: 12px; }
.section-title { font-size: 15px; font-weight: 700; color: var(--cyan); margin: 0; }
.toolbar { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
.unsaved-label { color: var(--orange); font-size: 12px; align-self: center; }
.table-wrap { overflow-x: auto; border: 1px solid var(--border); border-radius: 8px; }
.reagent-table { width: 100%; border-collapse: collapse; font-size: 12px; min-width: 900px; }
.reagent-table th {
  background: var(--surface2); padding: 8px 8px; text-align: left;
  font-size: 11px; font-weight: 700; color: var(--text2); text-transform: uppercase;
  letter-spacing: .3px; border-bottom: 1px solid var(--border); white-space: nowrap;
}
.reagent-table td { padding: 5px 6px; border-bottom: 1px solid var(--border); vertical-align: middle; }
.reagent-table tr:last-child td { border-bottom: none; }
.reagent-table tr.from-inv td { background: rgba(0, 212, 255, 0.04); }
.name-cell { display: flex; align-items: center; gap: 4px; }
.inv-badge { font-size: 13px; cursor: help; flex-shrink: 0; }
.inline-input {
  width: 100%; padding: 4px 6px; border: 1.5px solid var(--border); border-radius: 4px;
  background: rgba(0,0,0,.3); color: var(--text); font-size: 12px; box-sizing: border-box;
}
.inline-input:focus { outline: none; border-color: var(--cyan); }
.inline-select {
  width: 100%; padding: 4px 6px; border: 1.5px solid var(--border); border-radius: 4px;
  background: rgba(0,0,0,.3); color: var(--text); font-size: 12px;
}
.inline-select:focus { outline: none; border-color: var(--cyan); }
.icon-btn { background: transparent; border: none; cursor: pointer; font-size: 14px; padding: 2px; }
.icon-btn:hover { opacity: .7; }
.empty-row { text-align: center; color: var(--muted); padding: 20px; font-size: 13px; }
</style>
