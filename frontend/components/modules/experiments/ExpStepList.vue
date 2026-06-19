<!-- ─────────────────────────────────────────────────────────────────────────────
  ExpStepList — Protocol steps with live checkboxes (WS sync)
────────────────────────────────────────────────────────────────────────────── -->
<template>
  <div class="step-list">
    <div v-for="step in steps" :key="step.id" class="step-item" :class="{ completed: step.completed }">
      <label class="step-checkbox">
        <input type="checkbox" :checked="step.completed" @change="$emit('toggle', step.id)" />
        <span class="checkmark"></span>
      </label>
      <span class="step-desc">{{ step.description }}</span>
      <span v-if="step.completed && step.completed_by_name" class="step-completed-by">
        ✓ complété par {{ step.completed_by_name }}
      </span>
      <button class="icon-btn" @click="$emit('delete', step.id)" title="Supprimer">🗑️</button>
    </div>

    <div class="add-step-row">
      <input
        v-model="newStepText"
        placeholder="Nouvelle étape…"
        @keydown.enter="doAdd"
      />
      <button class="btn btn-outline btn-sm" @click="doAdd" :disabled="!newStepText.trim()">+</button>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { ExpStep } from '~/types'

defineProps<{
  steps: ExpStep[]
  expId: string
}>()

const emit = defineEmits<{
  toggle: [stepId: string]
  delete: [stepId: string]
  add: [description: string]
}>()

const newStepText = ref('')

function doAdd() {
  if (!newStepText.value.trim()) return
  emit('add', newStepText.value.trim())
  newStepText.value = ''
}
</script>

<style scoped>
.step-list { display: flex; flex-direction: column; gap: 8px; }
.step-item {
  display: flex; align-items: center; gap: 10px;
  padding: 8px 12px; background: var(--surface); border: 1px solid var(--border);
  border-radius: 8px; transition: .15s;
}
.step-item.completed { opacity: .6; background: rgba(0,230,118,.06); }

.step-checkbox { position: relative; cursor: pointer; }
.step-checkbox input { position: absolute; opacity: 0; width: 18px; height: 18px; cursor: pointer; }
.checkmark {
  display: inline-block; width: 18px; height: 18px;
  border: 2px solid var(--border2); border-radius: 4px; transition: .15s;
}
.step-checkbox input:checked + .checkmark {
  background: var(--green); border-color: var(--green);
}
.step-checkbox input:checked + .checkmark::after {
  content: '✓'; position: absolute; color: #000; font-weight: 800; font-size: 12px;
  left: 3px; top: -1px;
}

.step-desc { flex: 1; font-size: 13px; }
.step-completed-by { font-size: 11px; color: var(--green); white-space: nowrap; }

.add-step-row { display: flex; gap: 8px; margin-top: 8px; }
.add-step-row input {
  flex: 1; padding: 8px 12px; border: 1.5px solid var(--border); border-radius: 8px;
  background: rgba(0,0,0,.3); color: var(--text); font-size: 13px;
}
</style>
