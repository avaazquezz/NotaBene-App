<!--
  ─────────────────────────────────────────────────────────────────────────────
  NotaBene — AdminAnnouncementModal.vue
  Modal for creating/editing announcements: title, message, level, target, expiry
  ─────────────────────────────────────────────────────────────────────────────
-->
<script setup lang="ts">
import type { Announcement, AnnouncementCreatePayload } from '~/types'

const props = defineProps<{
  open: boolean
  editAnnouncement?: Announcement | null
}>()

const emit = defineEmits<{
  close: []
  save: [payload: AnnouncementCreatePayload]
}>()

const title = ref('')
const message = ref('')
const level = ref<'info' | 'warning' | 'critical'>('info')
const target = ref<'all' | 'teams'>('all')
const expiresAt = ref('')

watchEffect(() => {
  if (props.editAnnouncement) {
    title.value = props.editAnnouncement.title
    message.value = props.editAnnouncement.message
    level.value = props.editAnnouncement.level
    target.value = props.editAnnouncement.target
    expiresAt.value = props.editAnnouncement.expires_at ? props.editAnnouncement.expires_at.substring(0, 10) : ''
  } else {
    title.value = ''
    message.value = ''
    level.value = 'info'
    target.value = 'all'
    expiresAt.value = ''
  }
})

function handleSave() {
  if (!title.value.trim() || !message.value.trim()) return
  emit('save', {
    title: title.value.trim(),
    message: message.value.trim(),
    level: level.value,
    target: target.value,
    expires_at: expiresAt.value || null,
  })
}

const isEditing = computed(() => !!props.editAnnouncement)

function onBackdropClick(e: MouseEvent) {
  if ((e.target as HTMLElement).classList.contains('modal-backdrop')) {
    emit('close')
  }
}
</script>

<template>
  <Teleport to="body">
    <div v-if="open" class="modal-backdrop" @click="onBackdropClick">
      <div class="modal" style="width: 520px">
        <h2>{{ isEditing ? "Modifier l'annonce" : "Créer une annonce" }}</h2>
        <div class="modal-body">
          <div class="form-group">
            <label>Titre</label>
            <input v-model="title" placeholder="Titre de l'annonce..." />
          </div>
          <div class="form-group">
            <label>Message</label>
            <textarea v-model="message" rows="3" placeholder="Message à afficher..." />
          </div>
          <div class="form-group">
            <label>Niveau</label>
            <select v-model="level">
              <option value="info">Info</option>
              <option value="warning">Avertissement</option>
              <option value="critical">Critique</option>
            </select>
          </div>
          <div class="form-group">
            <label>Cible</label>
            <select v-model="target">
              <option value="all">Tous les utilisateurs</option>
              <option value="teams">Équipes spécifiques</option>
            </select>
          </div>
          <div class="form-group">
            <label>Expiration (optionnel)</label>
            <input type="date" v-model="expiresAt" />
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-outline" @click="emit('close')">Annuler</button>
          <button
            class="btn btn-blue"
            :disabled="!title.trim() || !message.trim()"
            @click="handleSave"
          >
            {{ isEditing ? 'Enregistrer' : 'Créer' }}
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
/* styles via main.css modal classes */
</style>
