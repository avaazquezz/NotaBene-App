<!--
  ─────────────────────────────────────────────────────────────────────────────
  NotaBene — AdminAnnouncementModal.vue
  Modal for creating/editing announcements: title, message, level, target, expiry
  ─────────────────────────────────────────────────────────────────────────────
-->
<script setup lang="ts">
import type { Announcement, AnnouncementCreatePayload } from '~/types'
const { t } = useI18n()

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
        <h2>{{ isEditing ? t('admin_announcement_edit') : t('admin_announcement_create') }}</h2>
        <div class="modal-body">
          <div class="form-group">
            <label>{{ t('admin_announcement_title') }}</label>
            <input v-model="title" :placeholder="t('admin_ann_title_ph')" />
          </div>
          <div class="form-group">
            <label>{{ t('admin_announcement_message') }}</label>
            <textarea v-model="message" rows="3" :placeholder="t('admin_ann_msg_ph')" />
          </div>
          <div class="form-group">
            <label>{{ t('admin_announcement_level') }}</label>
            <select v-model="level">
              <option value="info">Info</option>
              <option value="warning">{{ t('admin_ann_warning') }}</option>
              <option value="critical">{{ t('admin_ann_critical') }}</option>
            </select>
          </div>
          <div class="form-group">
            <label>{{ t('admin_announcement_target') }}</label>
            <select v-model="target">
              <option value="all">{{ t('admin_announcement_target_all') }}</option>
              <option value="teams">{{ t('admin_announcement_target_teams') }}</option>
            </select>
          </div>
          <div class="form-group">
            <label>{{ t('admin_announcement_expiry') }}</label>
            <input type="date" v-model="expiresAt" />
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-outline" @click="emit('close')">{{ t('general_cancel') }}</button>
          <button
            class="btn btn-blue"
            :disabled="!title.trim() || !message.trim()"
            @click="handleSave"
          >
            {{ isEditing ? t('general_save') : t('general_create') }}
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
/* styles via main.css modal classes */
</style>
