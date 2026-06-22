<!-- ─────────────────────────────────────────────────────────────────────────────
  ExpReagentTable — Products used (BOM table)
────────────────────────────────────────────────────────────────────────────── -->
<template>
  <div>
    <div style="display:flex;gap:8px;margin-bottom:12px">
      <button class="btn btn-outline btn-sm" @click="addManual">{{ t('exp_anim_manual') }}</button>
      <button class="btn btn-blue btn-sm" @click="doSave" :disabled="!dirty">{{ t('exp_anim_save') }}</button>
      <span v-if="dirty" style="color:var(--orange);font-size:12px;align-self:center">{{ t('exp_anim_unsaved') }}</span>
    </div>

    <table>
      <thead>
        <tr>
          <th>{{ t('exp_reagent_col_name') }}</th><th>Réf</th><th>Lot</th><th>{{ t('exp_reagent_col_supplier') }}</th>
          <th>{{ t('exp_reagent_col_qty') }}</th><th>{{ t('exp_reagent_col_unit') }}</th><th>Dilution</th><th>Canal</th>
          <th>Conditions</th><th>{{ t('exp_reagent_col_expiry') }}</th><th></th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="(p, i) in products" :key="i">
          <td><input v-model="p.name" class="inline-input" @input="markDirty" /></td>
          <td><input v-model="p.reference" class="inline-input" @input="markDirty" /></td>
          <td><input v-model="p.lot" class="inline-input" @input="markDirty" /></td>
          <td><input v-model="p.supplier" class="inline-input" @input="markDirty" /></td>
          <td><input v-model="p.qty" class="inline-input" style="width:60px" @input="markDirty" /></td>
          <td><input v-model="p.unit" class="inline-input" style="width:60px" @input="markDirty" /></td>
          <td><input v-model="p.dilution" class="inline-input" style="width:80px" @input="markDirty" /></td>
          <td>
            <select v-model="p.channel" class="inline-select" @change="markDirty">
              <option value="">—</option>
              <option value="488">488</option>
              <option value="555">555</option>
              <option value="647">647</option>
              <option value="405">405</option>
            </select>
          </td>
          <td><input v-model="p.conditions" class="inline-input" @input="markDirty" /></td>
          <td><input v-model="p.date_expiry" type="date" class="inline-input" @input="markDirty" /></td>
          <td><button class="icon-btn" @click="removeProduct(i)">🗑️</button></td>
        </tr>
        <tr v-if="!products.length">
          <td colspan="11">
            <div class="empty" style="padding:16px"><p>{{ t('exp_no_reagents') }}</p></div>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup lang="ts">
import type { Product } from '~/types'
const { t } = useI18n()

const props = defineProps<{
  products: Product[]
  expId: string
}>()

const emit = defineEmits<{
  save: [products: Product[]]
}>()

const dirty = ref(false)
const localProducts = ref<Product[]>([])

// Deep clone on mount
watch(() => props.products, (val) => {
  localProducts.value = JSON.parse(JSON.stringify(val || []))
  dirty.value = false
}, { immediate: true })

function markDirty() { dirty.value = true }

function addManual() {
  localProducts.value.push({
    name: '', reference: '', lot: '', supplier: '',
    qty: '', unit: '', dilution: '', channel: '', conditions: '', date_expiry: '',
  })
  dirty.value = true
}

function removeProduct(i: number) {
  localProducts.value.splice(i, 1)
  dirty.value = true
}

function doSave() {
  emit('save', localProducts.value)
  dirty.value = false
}
</script>

<style scoped>
.inline-input {
  width: 100%; padding: 4px 6px; border: 1.5px solid var(--border); border-radius: 4px;
  background: rgba(0,0,0,.3); color: var(--text); font-size: 12px; box-sizing: border-box;
}
.inline-select {
  width: 100%; padding: 4px 6px; border: 1.5px solid var(--border); border-radius: 4px;
  background: rgba(0,0,0,.3); color: var(--text); font-size: 12px;
}
</style>
