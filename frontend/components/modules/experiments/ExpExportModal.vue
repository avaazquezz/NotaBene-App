<!-- ─────────────────────────────────────────────────────────────────────────────
  ExpExportModal — Scientific report export (PDF / Word)  — OLA 2
  Props : expId: string, expTitle: string
  Emits : close
────────────────────────────────────────────────────────────────────────────── -->
<template>
  <AppModal :open="true" :title="t('exp_export_modal_title')" width="520px" @close="emit('close')">
    <!-- ── Format tabs ────────────────────────────────────────────────────── -->
    <div class="exp-format-row">
      <button
        v-for="fmt in FORMATS"
        :key="fmt.value"
        class="exp-format-btn"
        :class="{ active: selectedFormat === fmt.value }"
        @click="selectedFormat = fmt.value"
      >
        <span class="exp-format-icon">{{ fmt.icon }}</span>
        {{ fmt.label }}
      </button>
    </div>

    <!-- ── Content checklist ─────────────────────────────────────────────── -->
    <div class="exp-section-label">{{ t('exp_export_content') }}</div>
    <div class="exp-checklist">
      <label v-for="item in CONTENT_ITEMS" :key="item.key" class="exp-check-item">
        <input type="checkbox" v-model="options[item.key as keyof ExportOptions]" />
        <span class="exp-check-text">{{ t(item.labelKey) }}</span>
        <span v-if="item.hint" class="exp-check-hint">{{ t(item.hint) }}</span>
      </label>
    </div>

    <!-- ── Options ───────────────────────────────────────────────────────── -->
    <div class="exp-section-label">{{ t('exp_export_options') }}</div>
    <div class="exp-options-grid">
      <label class="exp-toggle-row">
        <div class="exp-toggle-wrap">
          <input type="checkbox" v-model="options.high_quality" class="exp-toggle-input" />
          <span class="exp-toggle-slider"></span>
        </div>
        <span>{{ t('exp_export_hq_images') }}</span>
      </label>
      <label class="exp-toggle-row">
        <div class="exp-toggle-wrap">
          <input type="checkbox" v-model="options.include_toc" class="exp-toggle-input" />
          <span class="exp-toggle-slider"></span>
        </div>
        <span>{{ t('exp_export_toc') }}</span>
      </label>
    </div>

    <!-- ── Footer ────────────────────────────────────────────────────────── -->
    <template #footer>
      <AppButton variant="outline" @click="emit('close')">{{ t('general_cancel') }}</AppButton>
      <AppButton variant="blue" :loading="generating" @click="generate">
        {{ generating ? t('exp_export_generating') : t('exp_export_generate_btn') }}
      </AppButton>
    </template>
  </AppModal>
</template>

<script setup lang="ts">
// ─── Types ────────────────────────────────────────────────────────────────────
interface ExportOptions {
  include_general: boolean
  include_protocol: boolean
  include_results: boolean
  include_figures: boolean
  include_reagents: boolean
  include_animals: boolean
  include_notes: boolean
  include_history: boolean
  include_comments: boolean
  high_quality: boolean
  include_toc: boolean
}

// ─── Props / emits ────────────────────────────────────────────────────────────
const props = defineProps<{
  expId: string
  expTitle: string
}>()

const emit = defineEmits<{
  close: []
}>()

// ─── Composables ─────────────────────────────────────────────────────────────
const { t } = useI18n()
const toast = useToast()
const config = useRuntimeConfig()

// ─── State ────────────────────────────────────────────────────────────────────
type FormatValue = 'pdf' | 'word'
const selectedFormat = ref<FormatValue>('pdf')
const generating = ref(false)

const options = reactive<ExportOptions>({
  include_general: true,
  include_protocol: true,
  include_results: true,
  include_figures: true,
  include_reagents: true,
  include_animals: true,
  include_notes: true,
  include_history: false,
  include_comments: false,
  high_quality: true,
  include_toc: false,
})

// ─── Constants ────────────────────────────────────────────────────────────────
const FORMATS: Array<{ value: FormatValue; icon: string; label: string }> = [
  { value: 'pdf',  icon: '🖨️', label: 'PDF' },
  { value: 'word', icon: '📄', label: 'Word (.docx)' },
]

const CONTENT_ITEMS: Array<{
  key: keyof ExportOptions
  labelKey: string
  hint?: string
  default: boolean
}> = [
  { key: 'include_general',  labelKey: 'exp_export_include_general',  default: true },
  { key: 'include_protocol', labelKey: 'exp_export_include_protocol', default: true },
  { key: 'include_results',  labelKey: 'exp_export_include_results',  default: true },
  { key: 'include_figures',  labelKey: 'exp_export_include_figures',  default: true },
  { key: 'include_reagents', labelKey: 'exp_export_include_reagents', default: true },
  { key: 'include_animals',  labelKey: 'exp_export_include_animals',  default: true },
  { key: 'include_notes',    labelKey: 'exp_export_include_notes',    default: true },
  { key: 'include_history',  labelKey: 'exp_export_include_history',  default: false, hint: 'exp_export_optional_hint' },
  { key: 'include_comments', labelKey: 'exp_export_include_comments', default: false, hint: 'exp_export_optional_hint' },
]

// ─── Generate & download ──────────────────────────────────────────────────────
async function generate() {
  if (generating.value) return
  generating.value = true

  const endpoint = selectedFormat.value === 'pdf'
    ? `/api/experiments/${props.expId}/export/pdf`
    : `/api/experiments/${props.expId}/export/word`

  try {
    // Get auth token from auth store
    const authStore = useAuthStore()
    const token = authStore.accessToken

    const isLocalhost =
      typeof window !== 'undefined' &&
      (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1')

    const baseURL = isLocalhost
      ? 'http://localhost:8000'
      : config.public.apiBase

    const response = await fetch(`${baseURL}${endpoint}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify({ ...options }),
    })

    if (!response.ok) {
      let detail = t('exp_export_error')
      try {
        const err = await response.json()
        detail = err.detail || detail
      } catch { /* ignore */ }
      throw new Error(detail)
    }

    // Get filename from Content-Disposition header
    const disposition = response.headers.get('Content-Disposition') || ''
    const match = disposition.match(/filename[^;=\n]*=([^;\n]*)/)
    const ext = selectedFormat.value === 'pdf' ? 'pdf' : 'docx'
    const rawTitle = props.expTitle.replace(/[/\\:*?"<>|]/g, '').replace(/\s+/g, '_').slice(0, 60)
    const date = new Date().toISOString().slice(0, 10).replace(/-/g, '')
    const defaultFilename = `NotaBene_${rawTitle}_${date}.${ext}`
    const filename = match ? match[1].replace(/['"]/g, '').trim() : defaultFilename

    // Trigger browser download
    const blob = await response.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)

    toast.success(t('exp_export_success', { filename }))
    emit('close')
  } catch (err: any) {
    toast.error(err?.message || t('exp_export_error'))
  } finally {
    generating.value = false
  }
}
</script>

<style scoped>
/* ── Format tabs ─────────────────────────────────────────────────────────── */
.exp-format-row {
  display: flex;
  gap: 10px;
  margin-bottom: 20px;
}
.exp-format-btn {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 12px 16px;
  border: 2px solid var(--border, #2a3050);
  border-radius: 10px;
  background: transparent;
  color: var(--text2, #a0aec0);
  cursor: pointer;
  font-size: 14px;
  font-weight: 600;
  font-family: inherit;
  transition: all 0.15s;
}
.exp-format-btn:hover {
  border-color: var(--cyan, #00d4ff);
  color: var(--text, #e2e8f0);
}
.exp-format-btn.active {
  border-color: var(--cyan, #00d4ff);
  background: rgba(0, 212, 255, 0.08);
  color: var(--cyan, #00d4ff);
}
.exp-format-icon { font-size: 16px; }

/* ── Section label ───────────────────────────────────────────────────────── */
.exp-section-label {
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  color: var(--muted, #718096);
  margin-bottom: 10px;
  margin-top: 4px;
}

/* ── Checklist ───────────────────────────────────────────────────────────── */
.exp-checklist {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 20px;
}
.exp-check-item {
  display: flex;
  align-items: center;
  gap: 10px;
  cursor: pointer;
  padding: 7px 10px;
  border-radius: 7px;
  transition: background 0.12s;
}
.exp-check-item:hover { background: rgba(255,255,255,0.04); }
.exp-check-item input[type=checkbox] { cursor: pointer; width: 15px; height: 15px; }
.exp-check-text { font-size: 13px; color: var(--text, #e2e8f0); flex: 1; }
.exp-check-hint {
  font-size: 10px;
  color: var(--muted, #718096);
  background: rgba(255,255,255,0.06);
  padding: 2px 6px;
  border-radius: 4px;
}

/* ── Options grid ────────────────────────────────────────────────────────── */
.exp-options-grid {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 8px;
}
.exp-toggle-row {
  display: flex;
  align-items: center;
  gap: 12px;
  cursor: pointer;
  padding: 7px 10px;
  border-radius: 7px;
  font-size: 13px;
  color: var(--text, #e2e8f0);
  transition: background 0.12s;
}
.exp-toggle-row:hover { background: rgba(255,255,255,0.04); }

/* CSS toggle switch */
.exp-toggle-wrap {
  position: relative;
  display: inline-block;
  width: 36px;
  height: 20px;
  flex-shrink: 0;
}
.exp-toggle-input {
  position: absolute;
  opacity: 0;
  width: 0;
  height: 0;
}
.exp-toggle-slider {
  position: absolute;
  inset: 0;
  background: var(--border, #2a3050);
  border-radius: 999px;
  transition: background 0.2s;
  cursor: pointer;
}
.exp-toggle-slider::before {
  content: '';
  position: absolute;
  left: 3px;
  top: 3px;
  width: 14px;
  height: 14px;
  background: #fff;
  border-radius: 50%;
  transition: transform 0.2s;
}
.exp-toggle-input:checked + .exp-toggle-slider { background: var(--cyan, #00d4ff); }
.exp-toggle-input:checked + .exp-toggle-slider::before { transform: translateX(16px); }
</style>
