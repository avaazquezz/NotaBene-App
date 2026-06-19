<!-- ─────────────────────────────────────────────────────────────────────────────
  ExpAnimalTable — Animals used (link from registry or manual entry)
────────────────────────────────────────────────────────────────────────────── -->
<template>
  <div>
    <div style="display:flex;gap:8px;margin-bottom:12px">
      <button class="btn btn-outline btn-sm" @click="addManual">✏️ Saisie manuelle</button>
      <button class="btn btn-blue btn-sm" @click="doSave" :disabled="!dirty">💾 Sauvegarder</button>
      <span v-if="dirty" style="color:var(--orange);font-size:12px;align-self:center">Modifications non sauvegardées</span>
    </div>

    <table>
      <thead>
        <tr>
          <th>ID Animal</th><th>Rôle</th><th>Date utilisation</th>
          <th>Note</th><th></th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="(a, i) in animals" :key="i">
          <td><input v-model="a.animal_id" class="inline-input" placeholder="ID e.g. MOUSE-001" @input="markDirty" /></td>
          <td>
            <select v-model="a.role" class="inline-select" @change="onRoleChange(a)">
              <option value="">—</option>
              <option value="Observation">Observation</option>
              <option value="Expérience non terminale">Expérience non terminale</option>
              <option value="Prélèvement">Prélèvement</option>
              <option value="Prélèvement terminal">Prélèvement terminal</option>
              <option value="Expérience terminale/euthanasie">Expérience terminale/euthanasie</option>
              <option value="Contrôle">Contrôle</option>
              <option value="Reproduction">Reproduction</option>
              <option value="Transfert">Transfert</option>
            </select>
          </td>
          <td><input v-model="a.use_date" type="date" class="inline-input" @input="markDirty" /></td>
          <td><input v-model="a.note" class="inline-input" @input="markDirty" /></td>
          <td><button class="icon-btn" @click="removeAnimal(i)">🗑️</button></td>
        </tr>
        <tr v-if="!animals.length">
          <td colspan="5">
            <div class="empty" style="padding:16px"><p>Aucun animal enregistré.</p></div>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup lang="ts">
import type { AnimalUsed } from '~/types'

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
    if (!confirm('Ce rôle va marquer l\'animal comme Euthanasié. Confirmer ?')) {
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
