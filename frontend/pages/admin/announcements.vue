<!--
  ─────────────────────────────────────────────────────────────────────────────
  NotaBene — Admin Announcements
  Active/inactive announcement cards, create/edit modal
  ─────────────────────────────────────────────────────────────────────────────
-->
<script setup lang="ts">
import { useAdminStore } from '~/stores/admin'
import type { Announcement, AnnouncementCreatePayload } from '~/types'

definePageMeta({ middleware: ['admin'], layout: 'admin' })

const store = useAdminStore()
const { t } = useI18n()

const modalOpen = ref(false)
const editingAnnouncement = ref<Announcement | null>(null)

function openCreate() {
  editingAnnouncement.value = null
  modalOpen.value = true
}

function openEdit(ann: Announcement) {
  editingAnnouncement.value = ann
  modalOpen.value = true
}

function closeModal() {
  modalOpen.value = false
  editingAnnouncement.value = null
}

async function handleSave(payload: AnnouncementCreatePayload) {
  try {
    if (editingAnnouncement.value) {
      await store.updateAnnouncement(editingAnnouncement.value.id, payload)
    } else {
      await store.createAnnouncement(payload)
    }
    closeModal()
  } catch { /* handled */ }
}

async function toggleActive(ann: Announcement) {
  await store.updateAnnouncement(ann.id, { is_active: !ann.is_active } as any)
}

async function handleDelete(ann: Announcement) {
  await store.deleteAnnouncement(ann.id)
}

const levelIcon = (l: string) => {
  const map: Record<string, string> = { info: 'ℹ️', warning: '⚠️', critical: '🚨' }
  return map[l] || '📢'
}

const levelClass = (l: string) => {
  const map: Record<string, string> = { info: 'ann-card-info', warning: 'ann-card-warning', critical: 'ann-card-critical' }
  return map[l] || ''
}

onMounted(() => {
  store.fetchAnnouncements()
})
</script>

<template>
  <div class="admin-page">
    <div class="page-header">
      <div>
        <h1 class="page-title">{{ t('admin_announcements') }}</h1>
        <p class="page-subtitle">{{ t('admin_announcements_subtitle') }}</p>
      </div>
      <button class="btn btn-orange" @click="openCreate">+ {{ t('admin_announcement_create') }}</button>
    </div>

    <!-- Announcement cards -->
    <div v-if="store.announcements.length > 0" class="ann-grid">
      <div
        v-for="ann in store.announcements"
        :key="ann.id"
        class="ann-card"
        :class="[levelClass(ann.level), { 'ann-inactive': !ann.is_active }]"
      >
        <div class="ann-card-header">
          <span class="ann-card-icon">{{ levelIcon(ann.level) }}</span>
          <span class="ann-card-level" :class="`ann-level-${ann.level}`">
            {{ ann.level === 'info' ? 'Info' : ann.level === 'warning' ? t('admin_ann_warning') : t('admin_ann_critical') }}
          </span>
          <span v-if="!ann.is_active" class="badge badge-grey">{{ t('admin_announcement_inactive') }}</span>
          <span v-else class="badge badge-green">{{ t('admin_announcement_active') }}</span>
        </div>
        <h4 class="ann-card-title">{{ ann.title }}</h4>
        <p class="ann-card-msg">{{ ann.message }}</p>
        <div class="ann-card-meta">
          <span>{{ t('admin_ann_target_label') }}: {{ ann.target === 'all' ? t('admin_announcement_target_all') : t('admin_announcement_target_teams') }}</span>
          <span v-if="ann.expires_at">{{ t('admin_ann_expires_label') }}: {{ new Date(ann.expires_at).toLocaleDateString() }}</span>
        </div>
        <div class="ann-card-actions">
          <button class="icon-btn" :title="t('general_edit')" @click="openEdit(ann)">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
              <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
            </svg>
          </button>
          <button class="icon-btn" :title="ann.is_active ? t('admin_announcement_deactivate') : t('admin_announcement_activate')" @click="toggleActive(ann)">
            <svg v-if="ann.is_active" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <circle cx="12" cy="12" r="10" /><line x1="4.93" y1="4.93" x2="19.07" y2="19.07" />
            </svg>
            <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <polyline points="1 4 1 10 7 10" /><path d="M3.51 15a9 9 0 1 0 2.13-9.36L1 10" />
            </svg>
          </button>
          <button class="icon-btn admin-icon-red" :title="t('general_delete')" @click="handleDelete(ann)">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <polyline points="3 6 5 6 21 6" /><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
            </svg>
          </button>
        </div>
      </div>
    </div>

    <div v-else class="empty">
      <h3>{{ t('admin_announcement_none') }}</h3>
      <p>{{ t('admin_ann_empty_desc') }}</p>
    </div>

    <!-- Create/Edit Modal -->
    <AdminAnnouncementModal
      :open="modalOpen"
      :editAnnouncement="editingAnnouncement"
      @close="closeModal"
      @save="handleSave"
    />
  </div>
</template>

<style scoped>
.admin-page { display: flex; flex-direction: column; gap: 24px; }
.btn-orange {
  background: var(--orange); color: #000; border: none;
  padding: 8px 16px; border-radius: 8px; font-weight: 700; cursor: pointer; font-size: 13px;
}
.btn-orange:hover { opacity: 0.85; }

.ann-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 16px;
}
.ann-card {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 14px; padding: 20px;
  display: flex; flex-direction: column; gap: 10px;
  transition: 0.2s;
}
.ann-card.ann-inactive { opacity: 0.5; }
.ann-card-info { border-left: 4px solid var(--cyan); }
.ann-card-warning { border-left: 4px solid var(--orange); }
.ann-card-critical { border-left: 4px solid var(--red); }

.ann-card-header { display: flex; align-items: center; gap: 8px; }
.ann-card-icon { font-size: 18px; }
.ann-card-level { font-size: 11px; font-weight: 700; text-transform: uppercase; }
.ann-level-info { color: var(--cyan); }
.ann-level-warning { color: var(--orange); }
.ann-level-critical { color: var(--red); }
.ann-card-title { font-size: 16px; font-weight: 700; color: #fff; margin: 0; }
.ann-card-msg { font-size: 13px; color: var(--text2); line-height: 1.5; margin: 0; }
.ann-card-meta { display: flex; gap: 16px; font-size: 12px; color: var(--muted); }
.ann-card-actions { display: flex; gap: 4px; margin-top: auto; padding-top: 8px; border-top: 1px solid var(--border); }
.admin-icon-red:hover { color: var(--red); background: var(--red-l); }
</style>
