<!-- ─────────────────────────────────────────────────────────────────────────────
  ExpAnimalTable — Animals used (link from registry or manual entry)
────────────────────────────────────────────────────────────────────────────── -->
<template>
  <div class="anim-section">
    <!-- Toolbar -->
    <div class="anim-toolbar">
      <div class="anim-toolbar__left">
        <button class="btn btn-blue btn-sm" @click="showPicker = true">🐭 {{ t('exp_anim_from_registry') }}</button>
        <button class="btn btn-outline btn-sm" @click="addManual">{{ t('exp_anim_manual') }}</button>
      </div>
      <div class="anim-toolbar__right">
        <transition name="fade">
          <span v-if="dirty" class="unsaved-pill">● {{ t('exp_anim_unsaved') }}</span>
        </transition>
        <button class="btn btn-blue btn-sm" :disabled="!dirty" @click="doSave">{{ t('exp_anim_save') }}</button>
      </div>
    </div>

    <!-- Table card -->
    <div class="table-card">
      <table class="anim-table">
        <thead>
          <tr>
            <th class="th-id">{{ t('exp_anim_col_id') }}</th>
            <th class="th-role">{{ t('exp_anim_col_role') }}</th>
            <th class="th-date">{{ t('exp_anim_col_date') }}</th>
            <th class="th-note">{{ t('exp_anim_col_note') }}</th>
            <th class="th-del"></th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="(a, i) in localAnimals"
            :key="i"
            class="anim-row"
            :class="{ 'anim-row--linked': a.registry_id }"
          >
            <!-- ID -->
            <td class="td-id">
              <div class="id-cell">
                <span v-if="a.registry_id" class="link-chip" title="Vinculado al registro">🔗 Reg.</span>
                <input v-model="a.animal_id" class="ghost-input fw" placeholder="ID e.g. MOUSE-001" @input="markDirty" />
              </div>
            </td>
            <!-- Role -->
            <td class="td-role">
              <select v-model="a.role" class="ghost-select" @change="onRoleChange(a)">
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
            <!-- Date -->
            <td class="td-date">
              <input v-model="a.use_date" type="date" class="ghost-input" @input="markDirty" />
            </td>
            <!-- Note -->
            <td class="td-note">
              <input v-model="a.note" class="ghost-input fw" :placeholder="t('exp_anim_note_ph')" @input="markDirty" />
            </td>
            <!-- Delete -->
            <td class="td-del">
              <button class="del-btn" @click="removeAnimal(i)" :title="t('general_delete')">✕</button>
            </td>
          </tr>
        </tbody>
      </table>

      <!-- Empty state -->
      <div v-if="!localAnimals.length" class="empty-state">
        <span class="empty-icon">🐭</span>
        <p>{{ t('exp_anim_empty') }}</p>
        <button class="btn btn-outline btn-sm" @click="showPicker = true">{{ t('exp_anim_from_registry') }}</button>
      </div>
    </div>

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
    if (!confirm(t('exp_anim_eutha_confirm'))) a.role = ''
  }
}

function addManual() {
  localAnimals.value.push({ animal_id: '', role: '', use_date: new Date().toISOString().slice(0, 10), note: '' })
  dirty.value = true
}

function onPickerSelected(animals: Animal[]) {
  const today = new Date().toISOString().slice(0, 10)
  for (const a of animals) {
    const displayId = a.animal_id || a.tmp_id || a.id.slice(0, 8)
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
.anim-section { display: flex; flex-direction: column; gap: 14px; }

/* Toolbar */
.anim-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}
.anim-toolbar__left { display: flex; gap: 8px; align-items: center; }
.anim-toolbar__right { display: flex; gap: 8px; align-items: center; }

.unsaved-pill {
  font-size: 11px;
  font-weight: 600;
  color: var(--orange, #f97316);
  background: rgba(249,115,22,.1);
  border: 1px solid rgba(249,115,22,.25);
  border-radius: 20px;
  padding: 3px 10px;
}
.fade-enter-active, .fade-leave-active { transition: opacity .2s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }

/* Table card */
.table-card {
  border: 1px solid var(--border);
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 1px 4px rgba(0,0,0,.15);
}

.anim-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}

/* Headers */
.anim-table thead {
  background: var(--surface2);
  border-bottom: 1px solid var(--border);
}
.anim-table th {
  padding: 10px 14px;
  text-align: left;
  font-size: 10.5px;
  font-weight: 700;
  color: var(--text2);
  text-transform: uppercase;
  letter-spacing: .06em;
  white-space: nowrap;
}
.th-id   { width: 220px; }
.th-role { width: 200px; }
.th-date { width: 140px; }
.th-note { }
.th-del  { width: 36px; }

/* Rows */
.anim-row {
  border-bottom: 1px solid var(--border);
  transition: background .12s;
}
.anim-row:last-child { border-bottom: none; }
.anim-row:hover { background: rgba(255,255,255,.03); }
.anim-row--linked {
  border-left: 3px solid var(--cyan);
}
.anim-row--linked td:first-child { padding-left: 11px; }

.anim-table td {
  padding: 8px 14px;
  vertical-align: middle;
}
.td-del { text-align: center; padding: 8px 8px; }

/* ID cell */
.id-cell { display: flex; align-items: center; gap: 8px; }
.link-chip {
  font-size: 10px;
  font-weight: 700;
  color: var(--cyan);
  background: rgba(6,182,212,.1);
  border: 1px solid rgba(6,182,212,.25);
  border-radius: 5px;
  padding: 2px 6px;
  white-space: nowrap;
  flex-shrink: 0;
}

/* Ghost inputs */
.ghost-input {
  background: transparent;
  border: 1.5px solid transparent;
  border-radius: 6px;
  padding: 5px 8px;
  color: var(--text);
  font-size: 13px;
  font-family: inherit;
  box-sizing: border-box;
  transition: border-color .15s, background .15s, box-shadow .15s;
  outline: none;
}
.ghost-input.fw { width: 100%; }
.ghost-input::placeholder { color: rgba(255,255,255,.2); }
.ghost-input:hover {
  border-color: var(--border);
  background: rgba(255,255,255,.04);
}
.ghost-input:focus {
  border-color: var(--cyan);
  background: rgba(6,182,212,.05);
  box-shadow: 0 0 0 2px rgba(6,182,212,.12);
}

/* Ghost select */
.ghost-select {
  width: 100%;
  background: transparent;
  border: 1.5px solid transparent;
  border-radius: 6px;
  padding: 5px 8px;
  color: var(--text);
  font-size: 13px;
  font-family: inherit;
  cursor: pointer;
  outline: none;
  transition: border-color .15s, background .15s;
  appearance: none;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='10' viewBox='0 0 10 10'%3E%3Cpath fill='%2364748b' d='M5 7L0 2h10z'/%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-position: right 8px center;
  padding-right: 24px;
}
.ghost-select:hover {
  border-color: var(--border);
  background-color: rgba(255,255,255,.04);
}
.ghost-select:focus {
  border-color: var(--cyan);
  background-color: rgba(6,182,212,.05);
}

/* Delete button */
.del-btn {
  width: 26px; height: 26px;
  background: transparent;
  border: none;
  border-radius: 6px;
  color: var(--muted);
  cursor: pointer;
  font-size: 12px;
  display: flex; align-items: center; justify-content: center;
  opacity: 0;
  transition: opacity .15s, background .15s, color .15s;
}
.anim-row:hover .del-btn { opacity: 1; }
.del-btn:hover {
  background: rgba(239,68,68,.15);
  color: #ef4444;
}

/* Empty state */
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 40px 20px;
  color: var(--muted);
  font-size: 13px;
}
.empty-icon { font-size: 32px; }
</style>
