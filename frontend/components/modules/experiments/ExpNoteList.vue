<!-- ─────────────────────────────────────────────────────────────────────────────
  ExpNoteList — Notes list with type badges
────────────────────────────────────────────────────────────────────────────── -->
<template>
  <div class="note-list">
    <div v-if="!notes.length" class="empty" style="padding:24px">
      <p>{{ t('exp_no_notes') }}</p>
    </div>
    <div v-for="note in notes" :key="note.id" class="note-card">
      <div class="note-header">
        <span class="note-author">{{ note.author_name }}</span>
        <span class="badge" :class="typeBadge(note.note_type)">{{ note.note_type }}</span>
        <span class="note-time">{{ formatTime(note.created_at) }}</span>
        <button class="note-delete" @click="emit('delete', note.id)" :title="t('general_delete')">✕</button>
      </div>
      <div class="note-text">{{ note.text }}</div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { ExpNote } from '~/types'
const { t } = useI18n()

defineProps<{ notes: ExpNote[] }>()
const emit = defineEmits<{ delete: [noteId: string] }>()

function typeBadge(noteType: string) {
  const m: Record<string, string> = {
    observation: 'badge-blue', resultat: 'badge-green',
    incident: 'badge-yellow', ecart: 'badge-red',
    essai_rate: 'badge-purple',
  }
  return m[noteType] || 'badge-grey'
}

function formatTime(d: string | undefined) {
  if (!d) return ''
  return new Date(d).toLocaleString()
}
</script>

<style scoped>
.note-list { display: flex; flex-direction: column; gap: 10px; }
.note-card {
  padding: 12px 14px; background: var(--surface); border: 1px solid var(--border);
  border-radius: 8px;
}
.note-header {
  display: flex; align-items: center; gap: 8px; margin-bottom: 6px;
}
.note-author { font-weight: 600; font-size: 12px; }
.note-time { font-size: 11px; color: var(--muted); margin-left: auto; }
.note-delete {
  background: none; border: none; cursor: pointer; color: var(--muted);
  font-size: 11px; padding: 2px 4px; border-radius: 4px; line-height: 1;
  opacity: 0; transition: opacity .15s, color .15s;
}
.note-card:hover .note-delete { opacity: 1; }
.note-delete:hover { color: var(--red); }
.note-text { font-size: 13px; line-height: 1.5; color: var(--text); white-space: pre-wrap; }
</style>
