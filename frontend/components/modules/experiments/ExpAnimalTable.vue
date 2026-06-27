<!-- ─────────────────────────────────────────────────────────────────────────────
  ExpAnimalTable — Animals used (link from registry or manual entry)
────────────────────────────────────────────────────────────────────────────── -->
<template>
  <div>
    <div style="display:flex;gap:8px;margin-bottom:12px;flex-wrap:wrap">
      <button class="btn btn-blue btn-sm" @click="showPicker = true">🐭 {{ t('exp_anim_from_registry') }}</button>
      <button class="btn btn-outline btn-sm" @click="addManual">{{ t('exp_anim_manual') }}</button>
      <button class="btn btn-blue btn-sm" @click="doSave" :disabled="!dirty">{{ t('exp_anim_save') }}</button>
      <span v-if="dirty" style="color:var(--orange);font-size:12px;align-self:center">{{ t('exp_anim_unsaved') }}</span>
    </div>

    <table>
      <thead>
        <tr>
          <th>{{ t('exp_anim_col_id') }}</th>
          <th>{{ t('exp_anim_col_role') }}</th>
          <th>{{ t('exp_anim_col_date') }}</th>
          <th>{{ t('exp_anim_col_note') }}</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="(a, i) in localAnimals" :key="i" :class="{ 'from-registry': a.registry_id }">
          <td>
            <div class="id-cell">
              <span v-if="a.registry_id" class="reg-badge" title="Vinculado al registro">🔗</span>
              <input v-model="a.animal_id" class="inline-input" placeholder="ID e.g. MOUSE-001" @input="markDirty" />
            </div>
          </td>
          <td>
            <select v-model="a.role" class="inline-select" @change="onRoleChange(a)">
              <option value="">—</option>
              <option value="Observation">{{ t('role_observation') }}</option>
              <option value="Expérience non terminale">{{ t('role_non_terminal') }}</option>
              <option value="Prélèvement">{{ t('role_sample') }}</option>
              <option value="Prélèvement terminal">{{ t('role_terminal_sample') }}</option>
              <option value="Expérience terminale/euthanasie">{{ t('role_terminal_exp') }}</option>
              <option value="Contrôle">{{ t('role_control') }}</option>
              <option value="Reproduction">{{ t('role_breeding') }}</option>
              <option value="Transfert">{{ t('role_transfer') }}</option>
            </select>
          </td>
          <td><input v-model="a.use_date" type="date" class="inline-input" @input="markDirty" /></td>
          <td><input v-model="a.note" class="inline-input" @input="markDirty" /></td>
          <td><button class="icon-btn" @click="removeAnimal(i)">🗑️</button></td>
        </tr>
        <tr v-if="!localAnimals.length">
          <td colspan="5">
            <div class="empty" style="padding:16px"><p>{{ t('exp_anim_empty') }}</p></div>
          </td>
        </tr>
      </tbody>
    </table>

    <AnimalPickerModal
      :open="showPicker"
      :title="t('exp_anim_picker_title')"
      :add-label="t('exp_anim_picker_add')"
      @close="showPicker = false"
      @selected="onPickerSelected"
    />
  </div>
</template>

<script setup lang="ts">
import type { AnimalUsed } from '~/types'
import type { Animal } from '~/types'
const { t } = useI18n()

const props = defineProps<{
  animals: AnimalUsed[]
  expId: string
}>()

const emit = defineEmits<{
  save: [animals: AnimalUsed[]]
}>()

const dirty = ref(false)
const showPicker = ref(false)
const localAnimals = ref<(AnimalUsed & { registry_id?: string })[]>([])

watch(() => props.animals, (val) => {
  localAnimals.value = JSON.parse(JSON.stringify(val || []))
  dirty.value = false
}, { immediate: true })

function markDirty() { dirty.value = true }

function onRoleChange(a: AnimalUsed) {
  markDirty()
  if (a.role.includes('Expérience terminale') || a.role.includes('euthanasie')) {
    if (!confirm(t('exp_anim_eutha_confirm'))) {
      a.role = ''
    }
  }
}

function addManual() {
  localAnimals.value.push({
    animal_id: '', role: '', use_date: new Date().toISOString().slice(0, 10), note: '',
  })
  dirty.value = true
}

function onPickerSelected(animals: Animal[]) {
  const today = new Date().toISOString().slice(0, 10)
  for (const a of animals) {
    const displayId = a.animal_id || a.tmp_id || a.id.slice(0, 8)
    // Avoid duplicates
    if (localAnimals.value.some(row => row.animal_id === displayId)) continue
    localAnimals.value.push({
      registry_id: a.id,
      animal_id: displayId,
      sex: a.sex || '',
      genotype: a.genotype || '',
      colony: a.colony || '',
      cage: a.cage || '',
      role: '',
      use_date: today,
      note: '',
    })
  }
  showPicker.value = false
  dirty.value = true
}

function removeAnimal(i: number) {
  localAnimals.value.splice(i, 1)
  dirty.value = true
}

function doSave() {
  emit('save', localAnimals.value)
  dirty.value = false
}
</script>

<style scoped>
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
.id-cell { display: flex; align-items: center; gap: 4px; }
.reg-badge { font-size: 12px; flex-shrink: 0; cursor: help; }
tr.from-registry td { background: rgba(6,182,212,.04); }
</style>
