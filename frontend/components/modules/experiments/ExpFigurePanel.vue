<!-- ─────────────────────────────────────────────────────────────────────────────
  ExpFigurePanel — Scientific figures with layout/image management (OLA 2)
  Supports: single, side-by-side, triple, grid-2x2 layouts
  Upload: POST /api/files/upload  |  Emits: 'update' (figures: LocalFigure[])
────────────────────────────────────────────────────────────────────────────── -->
<template>
  <div class="fig-panel">
    <!-- Panel header -->
    <div class="fig-panel-header">
      <div class="fig-panel-title">
        <h3 class="fig-panel-heading">{{ t('fig_section_title') }}</h3>
        <span v-if="localFigures.length" class="fig-count-pill">{{ localFigures.length }}</span>
      </div>
      <AppButton v-if="!readonly" variant="outline" size="sm" @click="addFigure">
        {{ t('fig_add_btn') }}
      </AppButton>
    </div>

    <!-- Empty state -->
    <div v-if="!localFigures.length" class="fig-empty">
      <div class="fig-empty-icon">🔬</div>
      <p class="fig-empty-text">{{ t('exp_no_figures') }}</p>
      <AppButton v-if="!readonly" variant="outline" size="sm" @click="addFigure">
        {{ t('fig_add_first') }}
      </AppButton>
    </div>

    <!-- Figure list -->
    <div v-else class="fig-list">
      <div
        v-for="(fig, idx) in localFigures"
        :key="fig.id"
        class="fig-card"
      >
        <!-- Figure card top bar -->
        <div class="fig-card-top">
          <div class="fig-card-number">
            {{ t('fig_number', { n: idx + 1 }) }}
          </div>

          <div v-if="!readonly" class="fig-card-actions">
            <label class="fig-export-check">
              <input
                type="checkbox"
                v-model="fig.selected_for_export"
                @change="emitUpdate"
              />
              <span>{{ t('fig_export_label') }}</span>
            </label>
            <button
              class="fig-move-btn"
              :disabled="idx === 0"
              :title="t('fig_move_up')"
              @click="moveFigure(idx, -1)"
            >↑</button>
            <button
              class="fig-move-btn"
              :disabled="idx === localFigures.length - 1"
              :title="t('fig_move_down')"
              @click="moveFigure(idx, 1)"
            >↓</button>
            <button
              class="fig-delete-btn"
              :title="t('general_delete')"
              @click="removeFigure(idx)"
            >🗑</button>
          </div>

          <div v-else-if="fig.selected_for_export" class="fig-export-pill">
            📋 {{ t('fig_in_report') }}
          </div>
        </div>

        <!-- Title -->
        <input
          v-if="!readonly"
          v-model="fig.title"
          class="fig-title-input"
          :placeholder="t('fig_title_ph')"
          @input="emitUpdate"
        />
        <h4 v-else class="fig-title-display">{{ fig.title || t('fig_untitled') }}</h4>

        <!-- Layout selector (edit mode) -->
        <div v-if="!readonly" class="fig-layout-row">
          <span class="fig-layout-row-label">{{ t('fig_layout_label') }}:</span>
          <div class="fig-layout-options">
            <button
              v-for="opt in LAYOUT_OPTIONS"
              :key="opt.value"
              class="fig-layout-btn"
              :class="{ active: fig.layout === opt.value }"
              :title="t(opt.labelKey)"
              @click="setLayout(fig, opt.value)"
            >
              <span class="fig-layout-icon" v-html="opt.icon"></span>
              <span class="fig-layout-text">{{ t(opt.labelKey) }}</span>
            </button>
          </div>
        </div>

        <!-- Image slots grid -->
        <div class="fig-images" :class="`fig-images--${fig.layout}`">
          <div
            v-for="slotIdx in getSlotCount(fig.layout)"
            :key="slotIdx"
            class="fig-slot"
            :class="{
              'fig-slot--has-image': !!fig.images[slotIdx - 1]?.url,
              'fig-slot--uploading': !!uploadingSlots[`${fig.id}-${slotIdx - 1}`],
              'fig-slot--drag-over': dragOver === `${fig.id}-${slotIdx - 1}`,
            }"
            @dragover.prevent="dragOver = `${fig.id}-${slotIdx - 1}`"
            @dragleave.prevent="dragOver = ''"
            @drop.prevent="onDrop($event, fig, slotIdx - 1)"
          >
            <!-- Image displayed -->
            <template v-if="fig.images[slotIdx - 1]?.url">
              <img
                :src="fig.images[slotIdx - 1].url"
                class="fig-slot-img"
                :alt="fig.images[slotIdx - 1].sublabel || ''"
              />
              <div v-if="!readonly" class="fig-slot-remove-btn" @click.stop="removeImage(fig, slotIdx - 1)">
                ✕
              </div>
              <div class="fig-slot-bottom">
                <span v-if="getSlotCount(fig.layout) > 1" class="fig-sublabel">
                  {{ SUBLABELS[slotIdx - 1] }}
                </span>
                <input
                  v-if="!readonly && getSlotCount(fig.layout) > 1"
                  v-model="fig.images[slotIdx - 1].caption"
                  class="fig-img-caption"
                  :placeholder="t('fig_img_caption_ph')"
                  @input="emitUpdate"
                  @click.stop
                />
                <span
                  v-else-if="readonly && fig.images[slotIdx - 1].caption"
                  class="fig-img-caption-display"
                >
                  {{ fig.images[slotIdx - 1].caption }}
                </span>
              </div>
            </template>

            <!-- Upload zone -->
            <template v-else>
              <div class="fig-slot-upload" v-if="!readonly">
                <span v-if="getSlotCount(fig.layout) > 1" class="fig-slot-sublabel-empty">
                  {{ SUBLABELS[slotIdx - 1] }}
                </span>

                <div v-if="uploadingSlots[`${fig.id}-${slotIdx - 1}`]" class="fig-slot-spinner-wrap">
                  <span class="fig-slot-spinner"></span>
                  <span>{{ t('general_loading') }}</span>
                </div>

                <template v-else>
                  <div class="fig-slot-drop-icon">📷</div>
                  <div class="fig-slot-hint">{{ t('fig_img_drop_hint') }}</div>
                  <label class="fig-slot-browse">
                    {{ t('fig_img_browse') }}
                    <input
                      type="file"
                      accept="image/*"
                      class="fig-hidden-input"
                      @change="onFileSelect($event, fig, slotIdx - 1)"
                    />
                  </label>
                </template>
              </div>

              <!-- Readonly: empty slot -->
              <div v-else class="fig-slot-empty-ro">
                <span v-if="getSlotCount(fig.layout) > 1" class="fig-sublabel">
                  {{ SUBLABELS[slotIdx - 1] }}
                </span>
                <span class="fig-no-img-text">{{ t('fig_no_img') }}</span>
              </div>
            </template>
          </div>
        </div>

        <!-- Legend -->
        <div class="fig-field">
          <label class="fig-field-label">{{ t('fig_legend_label') }}</label>
          <textarea
            v-if="!readonly"
            v-model="fig.legend"
            rows="2"
            class="fig-textarea"
            :placeholder="t('fig_legend_ph')"
            @input="emitUpdate"
          ></textarea>
          <p v-else-if="fig.legend" class="fig-legend-display">
            <em>{{ t('fig_number', { n: idx + 1 }) }}. {{ fig.legend }}</em>
          </p>
        </div>

        <!-- Interpretation (optional) -->
        <div class="fig-field">
          <label class="fig-field-label">
            {{ t('fig_interpretation_label') }}
            <span class="fig-optional">{{ t('fig_optional') }}</span>
          </label>
          <textarea
            v-if="!readonly"
            v-model="fig.interpretation"
            rows="3"
            class="fig-textarea"
            :placeholder="t('fig_interpretation_ph')"
            @input="emitUpdate"
          ></textarea>
          <p v-else-if="fig.interpretation" class="fig-interpretation-display">
            {{ fig.interpretation }}
          </p>
        </div>
      </div>
    </div>

    <!-- Bottom "add" button when at least one figure exists -->
    <div v-if="localFigures.length && !readonly" class="fig-bottom-add">
      <AppButton variant="outline" size="sm" @click="addFigure">
        {{ t('fig_add_another') }}
      </AppButton>
    </div>
  </div>
</template>

<script setup lang="ts">
// ─── Local types ─────────────────────────────────────────────────────────────
interface LocalFigureImage {
  url: string
  minio_key?: string
  sublabel?: string
  caption?: string
}

type FigureLayout = 'single' | 'side-by-side' | 'triple' | 'grid-2x2'

interface LocalFigure {
  id: string
  order: number
  title: string
  legend: string
  interpretation: string
  layout: FigureLayout
  images: LocalFigureImage[]
  selected_for_export: boolean
}

// ─── Props / emits ───────────────────────────────────────────────────────────
const props = withDefaults(defineProps<{
  figures: any[]
  expId: string
  readonly?: boolean
}>(), {
  readonly: false,
})

const emit = defineEmits<{
  update: [figures: LocalFigure[]]
  'update:figures': [figures: LocalFigure[]]
}>()

// ─── Composables ─────────────────────────────────────────────────────────────
const { t } = useI18n()
const toast = useToast()
const { confirm } = useConfirm()

// ─── Constants ───────────────────────────────────────────────────────────────
const SUBLABELS = ['A', 'B', 'C', 'D']

const LAYOUT_OPTIONS: Array<{ value: FigureLayout; icon: string; labelKey: string }> = [
  {
    value: 'single',
    icon: '<span style="display:inline-block;width:16px;height:10px;border:1.5px solid currentColor;border-radius:2px;"></span>',
    labelKey: 'fig_layout_single',
  },
  {
    value: 'side-by-side',
    icon: '<span style="display:inline-flex;gap:2px"><span style="display:inline-block;width:7px;height:10px;border:1.5px solid currentColor;border-radius:2px;"></span><span style="display:inline-block;width:7px;height:10px;border:1.5px solid currentColor;border-radius:2px;"></span></span>',
    labelKey: 'fig_layout_side_by_side',
  },
  {
    value: 'triple',
    icon: '<span style="display:inline-flex;gap:2px"><span style="display:inline-block;width:5px;height:10px;border:1.5px solid currentColor;border-radius:2px;"></span><span style="display:inline-block;width:5px;height:10px;border:1.5px solid currentColor;border-radius:2px;"></span><span style="display:inline-block;width:5px;height:10px;border:1.5px solid currentColor;border-radius:2px;"></span></span>',
    labelKey: 'fig_layout_triple',
  },
  {
    value: 'grid-2x2',
    icon: '<span style="display:inline-grid;grid-template-columns:1fr 1fr;gap:2px"><span style="display:inline-block;width:7px;height:5px;border:1.5px solid currentColor;border-radius:1px;"></span><span style="display:inline-block;width:7px;height:5px;border:1.5px solid currentColor;border-radius:1px;"></span><span style="display:inline-block;width:7px;height:5px;border:1.5px solid currentColor;border-radius:1px;"></span><span style="display:inline-block;width:7px;height:5px;border:1.5px solid currentColor;border-radius:1px;"></span></span>',
    labelKey: 'fig_layout_grid',
  },
]

const LAYOUT_SLOT_COUNT: Record<FigureLayout, number> = {
  'single': 1,
  'side-by-side': 2,
  'triple': 3,
  'grid-2x2': 4,
}

// ─── State ───────────────────────────────────────────────────────────────────
const localFigures = ref<LocalFigure[]>([])
const uploadingSlots = reactive<Record<string, boolean>>({})
const dragOver = ref('')

// ─── Normalise incoming figures (support old + new format) ───────────────────
function normaliseLayout(raw: string | undefined): FigureLayout {
  const compat: Record<string, FigureLayout> = {
    '1x1': 'single',
    '1x2': 'side-by-side',
    '2x1': 'side-by-side',
    '1x3': 'triple',
    '3x1': 'triple',
    '2x2': 'grid-2x2',
  }
  if (raw && ['single', 'side-by-side', 'triple', 'grid-2x2'].includes(raw)) {
    return raw as FigureLayout
  }
  return (raw && compat[raw]) || 'single'
}

function normaliseIncoming(raw: any[]): LocalFigure[] {
  return (raw || []).map((fig: any, idx: number): LocalFigure => ({
    id: fig.id || `${Date.now()}-${idx}`,
    order: fig.order ?? idx,
    title: fig.title || '',
    legend: fig.legend || '',
    interpretation: fig.interpretation || '',
    layout: normaliseLayout(fig.layout),
    images: (fig.images || []).map((img: any, i: number): LocalFigureImage => ({
      url: img.url || '',
      minio_key: img.minio_key || img.label || '',
      sublabel: img.sublabel || SUBLABELS[i] || '',
      caption: img.caption || '',
    })),
    selected_for_export: fig.selected_for_export ?? true,
  }))
}

// ─── Watchers ────────────────────────────────────────────────────────────────
watch(
  () => props.figures,
  (val) => {
    localFigures.value = normaliseIncoming(val || [])
  },
  { immediate: true, deep: false },
)

// ─── Helpers ─────────────────────────────────────────────────────────────────
function getSlotCount(layout: FigureLayout | string): number {
  return LAYOUT_SLOT_COUNT[layout as FigureLayout] || 1
}

function generateId(): string {
  return `fig-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 7)}`
}

function emitUpdate() {
  const sorted = [...localFigures.value].map((f, i) => ({ ...f, order: i }))
  emit('update', sorted)
  emit('update:figures', sorted)
}

// ─── Figure management ───────────────────────────────────────────────────────
function addFigure() {
  localFigures.value.push({
    id: generateId(),
    order: localFigures.value.length,
    title: '',
    legend: '',
    interpretation: '',
    layout: 'single',
    images: [],
    selected_for_export: true,
  })
  emitUpdate()
}

async function removeFigure(idx: number) {
  const ok = await confirm({
    title: t('general_delete'),
    message: t('fig_delete_confirm', { n: idx + 1 }),
    confirmLabel: t('general_delete'),
    cancelLabel: t('general_cancel'),
    variant: 'danger',
  })
  if (!ok) return
  localFigures.value.splice(idx, 1)
  emitUpdate()
}

function moveFigure(idx: number, direction: -1 | 1) {
  const target = idx + direction
  if (target < 0 || target >= localFigures.value.length) return
  ;[localFigures.value[idx], localFigures.value[target]] = [
    localFigures.value[target],
    localFigures.value[idx],
  ]
  emitUpdate()
}

function setLayout(fig: LocalFigure, layout: FigureLayout) {
  fig.layout = layout
  // Trim images array to slot count
  const count = LAYOUT_SLOT_COUNT[layout]
  if (fig.images.length > count) {
    fig.images = fig.images.slice(0, count)
  }
  emitUpdate()
}

// ─── Image management ────────────────────────────────────────────────────────
function removeImage(fig: LocalFigure, slotIdx: number) {
  fig.images[slotIdx] = { url: '', sublabel: SUBLABELS[slotIdx], caption: '' }
  emitUpdate()
}

async function uploadImage(fig: LocalFigure, slotIdx: number, file: File) {
  if (!file.type.startsWith('image/')) {
    toast.error(t('fig_upload_not_image'))
    return
  }
  const key = `${fig.id}-${slotIdx}`
  uploadingSlots[key] = true

  try {
    const { $api } = useNuxtApp()
    const formData = new FormData()
    formData.append('file', file)
    formData.append('exp_id', props.expId)

    const result = await ($api as any)('/api/files/upload', {
      method: 'POST',
      body: formData,
    }) as { url: string; minio_key: string }

    // Ensure images array is large enough
    while (fig.images.length <= slotIdx) {
      fig.images.push({ url: '', sublabel: SUBLABELS[fig.images.length], caption: '' })
    }
    fig.images[slotIdx] = {
      url: result.url,
      minio_key: result.minio_key,
      sublabel: SUBLABELS[slotIdx],
      caption: fig.images[slotIdx]?.caption || '',
    }
    emitUpdate()
    toast.success(t('fig_img_uploaded'))
  } catch {
    toast.error(t('fig_img_upload_error'))
  } finally {
    delete uploadingSlots[key]
  }
}

// ─── Upload events ────────────────────────────────────────────────────────────
function onFileSelect(event: Event, fig: LocalFigure, slotIdx: number) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (file) uploadImage(fig, slotIdx, file)
  input.value = ''
}

function onDrop(event: DragEvent, fig: LocalFigure, slotIdx: number) {
  dragOver.value = ''
  const file = event.dataTransfer?.files?.[0]
  if (file) uploadImage(fig, slotIdx, file)
}

function onDragOver(_e: DragEvent) {
  // dragOver is set in the template
}
</script>

<style scoped>
/* ── Panel container ─────────────────────────────────────────────────────── */
.fig-panel {
  background: #fff;
  border: 1px solid #e0e0e0;
  border-radius: 12px;
  padding: 20px;
  margin-top: 24px;
  color: #1a1a1a;
}

/* ── Header ──────────────────────────────────────────────────────────────── */
.fig-panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}
.fig-panel-title {
  display: flex;
  align-items: center;
  gap: 8px;
}
.fig-panel-heading {
  font-size: 14px;
  font-weight: 700;
  color: #1a1a1a;
  margin: 0;
}
.fig-count-pill {
  background: #e8f4f8;
  color: #0077aa;
  font-size: 11px;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 99px;
}

/* ── Empty state ─────────────────────────────────────────────────────────── */
.fig-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  padding: 36px 0;
  text-align: center;
}
.fig-empty-icon { font-size: 32px; }
.fig-empty-text { font-size: 13px; color: #666; margin: 0; }

/* ── Figure list ─────────────────────────────────────────────────────────── */
.fig-list { display: flex; flex-direction: column; gap: 20px; }

/* ── Figure card ─────────────────────────────────────────────────────────── */
.fig-card {
  border: 1px solid #d0d7de;
  border-radius: 10px;
  padding: 16px;
  background: #fafafa;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.fig-card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}
.fig-card-number {
  font-size: 11px;
  font-weight: 700;
  color: #0077aa;
  letter-spacing: 0.5px;
  text-transform: uppercase;
}

.fig-card-actions {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}
.fig-export-check {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  color: #444;
  cursor: pointer;
  user-select: none;
}
.fig-export-check input[type=checkbox] { cursor: pointer; }

.fig-move-btn {
  background: none;
  border: 1px solid #ccc;
  border-radius: 4px;
  padding: 2px 6px;
  font-size: 12px;
  cursor: pointer;
  color: #555;
  transition: background 0.15s;
}
.fig-move-btn:hover:not(:disabled) { background: #eee; }
.fig-move-btn:disabled { opacity: 0.35; cursor: not-allowed; }

.fig-delete-btn {
  background: none;
  border: none;
  font-size: 14px;
  cursor: pointer;
  padding: 2px 4px;
  border-radius: 4px;
  color: #c0392b;
  transition: background 0.15s;
}
.fig-delete-btn:hover { background: #fde8e8; }

.fig-export-pill {
  font-size: 11px;
  background: #e6f4ea;
  color: #2e7d32;
  padding: 2px 8px;
  border-radius: 99px;
}

/* ── Title ───────────────────────────────────────────────────────────────── */
.fig-title-input {
  width: 100%;
  padding: 8px 10px;
  border: 1px solid #ccc;
  border-radius: 6px;
  font-size: 14px;
  font-weight: 600;
  color: #1a1a1a;
  background: #fff;
  outline: none;
  transition: border-color 0.15s;
  box-sizing: border-box;
}
.fig-title-input:focus { border-color: #0077aa; }
.fig-title-input::placeholder { color: #aaa; font-weight: 400; }

.fig-title-display {
  font-size: 14px;
  font-weight: 700;
  color: #1a1a1a;
  margin: 0;
}

/* ── Layout selector ─────────────────────────────────────────────────────── */
.fig-layout-row {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.fig-layout-row-label {
  font-size: 11px;
  font-weight: 600;
  color: #666;
  white-space: nowrap;
}
.fig-layout-options {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}
.fig-layout-btn {
  display: flex;
  align-items: center;
  gap: 5px;
  padding: 5px 10px;
  border: 1.5px solid #ccc;
  border-radius: 6px;
  background: #fff;
  cursor: pointer;
  font-size: 11px;
  color: #555;
  transition: all 0.15s;
}
.fig-layout-btn:hover { border-color: #0077aa; color: #0077aa; }
.fig-layout-btn.active {
  border-color: #0077aa;
  background: #e8f4f8;
  color: #0077aa;
  font-weight: 600;
}
.fig-layout-icon { display: flex; align-items: center; }
.fig-layout-text { font-size: 11px; }

/* ── Image slots grid ────────────────────────────────────────────────────── */
.fig-images {
  display: grid;
  gap: 8px;
}
.fig-images--single { grid-template-columns: 1fr; }
.fig-images--side-by-side { grid-template-columns: 1fr 1fr; }
.fig-images--triple { grid-template-columns: 1fr 1fr 1fr; }
.fig-images--grid-2x2 { grid-template-columns: 1fr 1fr; }

@media (max-width: 640px) {
  .fig-images--side-by-side,
  .fig-images--triple,
  .fig-images--grid-2x2 {
    grid-template-columns: 1fr;
  }
}

/* ── Image slot ──────────────────────────────────────────────────────────── */
.fig-slot {
  position: relative;
  border: 2px dashed #d0d7de;
  border-radius: 8px;
  background: #fff;
  overflow: hidden;
  min-height: 140px;
  transition: border-color 0.15s, background 0.15s;
}
.fig-slot--drag-over {
  border-color: #0077aa;
  background: #f0f8ff;
}
.fig-slot--has-image {
  border-style: solid;
  border-color: #e0e0e0;
}
.fig-slot--uploading { opacity: 0.7; }

/* Image displayed in slot */
.fig-slot-img {
  display: block;
  width: 100%;
  height: 180px;
  object-fit: contain;
  background: #f8f8f8;
}
.fig-slot-remove-btn {
  position: absolute;
  top: 6px;
  right: 6px;
  background: rgba(0,0,0,0.55);
  color: #fff;
  border: none;
  border-radius: 50%;
  width: 22px;
  height: 22px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  cursor: pointer;
  transition: background 0.15s;
}
.fig-slot-remove-btn:hover { background: #c0392b; }

.fig-slot-bottom {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 8px;
  background: #f8f8f8;
  border-top: 1px solid #e0e0e0;
}
.fig-sublabel {
  font-size: 11px;
  font-weight: 700;
  color: #0077aa;
  min-width: 14px;
  flex-shrink: 0;
}
.fig-img-caption {
  flex: 1;
  border: none;
  background: transparent;
  font-size: 11px;
  color: #333;
  outline: none;
}
.fig-img-caption::placeholder { color: #bbb; }
.fig-img-caption-display {
  flex: 1;
  font-size: 11px;
  color: #555;
  font-style: italic;
}

/* Upload zone */
.fig-slot-upload {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-height: 140px;
  padding: 16px;
  text-align: center;
}
.fig-slot-sublabel-empty {
  font-size: 12px;
  font-weight: 700;
  color: #0077aa;
}
.fig-slot-drop-icon { font-size: 24px; color: #bbb; }
.fig-slot-hint { font-size: 11px; color: #999; }
.fig-slot-browse {
  display: inline-block;
  padding: 5px 12px;
  border: 1px solid #0077aa;
  border-radius: 5px;
  color: #0077aa;
  font-size: 11px;
  cursor: pointer;
  transition: background 0.15s;
}
.fig-slot-browse:hover { background: #e8f4f8; }

.fig-slot-spinner-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: #666;
}
.fig-slot-spinner {
  display: inline-block;
  width: 18px;
  height: 18px;
  border: 2px solid #0077aa;
  border-top-color: transparent;
  border-radius: 50%;
  animation: fig-spin 0.7s linear infinite;
}
@keyframes fig-spin { to { transform: rotate(360deg); } }

/* Readonly empty slot */
.fig-slot-empty-ro {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  min-height: 100px;
  color: #bbb;
  font-size: 12px;
}
.fig-no-img-text { font-style: italic; }

/* Hidden file input */
.fig-hidden-input {
  position: absolute;
  width: 0;
  height: 0;
  opacity: 0;
  pointer-events: none;
}

/* ── Text fields ─────────────────────────────────────────────────────────── */
.fig-field { display: flex; flex-direction: column; gap: 4px; }
.fig-field-label {
  font-size: 11px;
  font-weight: 600;
  color: #555;
  display: flex;
  align-items: center;
  gap: 6px;
}
.fig-optional { font-weight: 400; color: #aaa; }

.fig-textarea {
  width: 100%;
  padding: 8px 10px;
  border: 1px solid #ccc;
  border-radius: 6px;
  font-size: 13px;
  color: #1a1a1a;
  background: #fff;
  resize: vertical;
  outline: none;
  font-family: inherit;
  line-height: 1.5;
  transition: border-color 0.15s;
  box-sizing: border-box;
}
.fig-textarea:focus { border-color: #0077aa; }
.fig-textarea::placeholder { color: #bbb; }

.fig-legend-display {
  font-size: 12px;
  color: #555;
  margin: 0;
  line-height: 1.5;
}
.fig-interpretation-display {
  font-size: 13px;
  color: #333;
  line-height: 1.6;
  margin: 0;
  white-space: pre-wrap;
}

/* ── Bottom add button ───────────────────────────────────────────────────── */
.fig-bottom-add {
  margin-top: 8px;
  display: flex;
  justify-content: center;
}
</style>
