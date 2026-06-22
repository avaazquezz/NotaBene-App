<!-- ─────────────────────────────────────────────────────────────────────────────
  ExpAnimalTable — Animals used (link from registry or manual entry)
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
          <th>{{ t('exp_anim_col_id') }}</th>
          <th>{{ t('exp_anim_col_role') }}</th>
          <th>{{ t('exp_anim_col_date') }}</th>
          <th>{{ t('exp_anim_col_note') }}</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="(a, i) in localAnimals" :key="i">
          <td><input v-model="a.animal_id" class="inline-input" placeholder="ID e.g. MOUSE-001" @input="markDirty" /></td>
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
  </div>
</template>

<script setup lang="ts">
import type { AnimalUsed } from '~/types'
const { t } = useI18n()

const props = defineProps<{
  animals: AnimalUsed[]
  expId: string
}>()

const emit = defineEmits<{
  save: [animals: AnimalUsed[]]
}>()

const dirty = ref(false)
const localAnimals = ref<AnimalUsed[]>([])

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
.inline-select {
  width: 100%; padding: 4px 6px; border: 1.5px solid var(--border); border-radius: 4px;
  background: rgba(0,0,0,.3); color: var(--text); font-size: 12px;
}
</style>
