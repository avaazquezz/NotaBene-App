<!-- ─────────────────────────────────────────────────────────────────────────────
  ExpFileTable — Files table with upload, download, delete, category edit
────────────────────────────────────────────────────────────────────────────── -->
<template>
  <div>
    <!-- Upload zone with drag & drop -->
    <label
      class="upload-zone"
      :class="{ 'upload-zone--drag': isDragging }"
      @dragover.prevent="isDragging = true"
      @dragenter.prevent="isDragging = true"
      @dragleave.prevent="isDragging = false"
      @drop.prevent="onDrop"
    >
      <input type="file" multiple hidden @change="onFilesSelected" />
      <span>{{ isDragging ? t('exp_drop_now') : t('exp_upload_hint') }}</span>
      <small style="color:var(--muted)">xlsx, xls, docx, doc, pdf, png, jpg, jpeg, csv, txt</small>
    </label>

    <!-- Table -->
    <table v-if="files.length">
      <thead>
        <tr>
          <th>{{ t('exp_file_col_name') }}</th><th>Type</th><th>{{ t('exp_file_col_cat') }}</th><th>{{ t('exp_anim_col_date') }}</th><th>Actions</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="f in files" :key="f.id">
          <td>
            <div style="font-weight:600">{{ f.filename }}</div>
            <small style="color:var(--muted)">{{ formatSize(f.size_bytes) }}</small>
          </td>
          <td><span class="badge badge-grey">{{ extBadge(f.filename) }}</span></td>
          <td>
            <select
              :value="f.category"
              class="inline-select"
              @change="e => $emit('category', f.id, (e.target as HTMLSelectElement).value)"
            >
              <option v-for="c in CATEGORIES" :key="c" :value="c">{{ c }}</option>
            </select>
          </td>
          <td>{{ formatDate(f.created_at) }}</td>
          <td>
            <div style="display:flex;gap:4px">
              <button v-if="isImage(f)" class="icon-btn" @click="previewFile = f" :title="t('admin_action_view')">👁</button>
              <button class="icon-btn" @click="downloadFile(f)" :title="t('general_download')">⬇</button>
              <button class="icon-btn" @click="$emit('delete', f.id)" :title="t('general_delete')">🗑</button>
            </div>
          </td>
        </tr>
      </tbody>
    </table>

    <div v-else class="empty" style="padding:24px">
      <p>{{ t('exp_no_files') }}</p>
    </div>

    <!-- Preview lightbox -->
    <div v-if="previewFile" class="modal-backdrop" @click.self="previewFile = null">
      <div class="preview-box">
        <button class="btn btn-outline btn-sm" style="position:absolute;top:8px;right:8px" @click="previewFile = null">✕</button>
        <img v-if="isImage(previewFile) && previewFile.url" :src="previewFile.url" :alt="previewFile.filename" style="max-width:90vw;max-height:80vh" />
        <div v-else>
          <p>{{ previewFile.filename }}</p>
          <button class="btn btn-blue btn-sm" @click="downloadFile(previewFile)">{{ t('general_download') }}</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { ExpFile } from '~/types'
const { t } = useI18n()

const props = defineProps<{
  files: ExpFile[]
  expId: string
}>()

const emit = defineEmits<{
  upload: [file: File]
  delete: [fileId: string]
  category: [fileId: string, category: string]
}>()

const CATEGORIES = [
  'Photo', 'Gel/Blot', 'Graphique', 'Fichier brut',
  'Protocole', 'Résultat', 'Calcul', 'Image', 'Autre',
]

const previewFile = ref<ExpFile | null>(null)
const isDragging = ref(false)

function onFilesSelected(e: Event) {
  const input = e.target as HTMLInputElement
  if (input.files) {
    for (const file of Array.from(input.files)) {
      emit('upload', file)
    }
  }
}

function onDrop(e: DragEvent) {
  isDragging.value = false
  const files = e.dataTransfer?.files
  if (files) {
    for (const file of Array.from(files)) {
      emit('upload', file)
    }
  }
}

async function downloadFile(f: ExpFile) {
  if (f.url) {
    window.open(f.url, '_blank')
  }
}

function isImage(f: ExpFile) {
  const imgExts = ['.png', '.jpg', '.jpeg', '.gif', '.webp']
  return imgExts.some(ext => f.filename.toLowerCase().endsWith(ext))
}

function extBadge(filename: string) {
  const ext = filename.split('.').pop()?.toUpperCase() || '—'
  return ext
}

function formatSize(bytes: number | null) {
  if (!bytes) return ''
  if (bytes < 1024) return `${bytes} o`
  if (bytes < 1048576) return `${(bytes / 1024).toFixed(1)} Ko`
  return `${(bytes / 1048576).toFixed(1)} Mo`
}

function formatDate(d: string | undefined) {
  if (!d) return ''
  return new Date(d).toLocaleDateString()
}
</script>

<style scoped>
.upload-zone {
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  padding: 32px; border: 2px dashed var(--border); border-radius: 10px;
  cursor: pointer; color: var(--muted); transition: .15s; margin-bottom: 16px; gap: 6px;
}
.upload-zone:hover { border-color: var(--cyan); color: var(--cyan); }
.upload-zone--drag {
  border-color: var(--cyan); color: var(--cyan);
  background: var(--cyan-dim); transform: scale(1.01);
}

.inline-select {
  padding: 4px 6px; border: 1.5px solid var(--border); border-radius: 4px;
  background: rgba(0,0,0,.3); color: var(--text); font-size: 12px;
}

.preview-box {
  position: relative; background: var(--surface2); border: 1px solid var(--border2);
  border-radius: 12px; padding: 20px; max-width: 95vw;
}
</style>
