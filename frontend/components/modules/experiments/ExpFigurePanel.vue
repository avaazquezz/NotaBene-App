<!-- ─────────────────────────────────────────────────────────────────────────────
  ExpFigurePanel — Scientific figures with layout/image management
────────────────────────────────────────────────────────────────────────────── -->
<template>
  <div style="margin-top:24px">
    <h3 style="font-size:14px;font-weight:700;color:var(--cyan);margin-bottom:12px">Figures</h3>

    <div v-if="!figures.length && !showModal" class="empty" style="padding:16px">
      <p>{{ t('exp_no_figures') }}</p>
    </div>

    <!-- Figure cards -->
    <div class="figure-grid">
      <div v-for="(fig, i) in figures" :key="i" class="figure-card">
        <div class="figure-label">Figure {{ i + 1 }}</div>
        <div class="figure-title">{{ fig.title }}</div>
        <div v-if="fig.legend" class="figure-legend">{{ fig.legend }}</div>
        <div class="figure-layout" :class="'layout-' + (fig.layout || '1x1').replace('x', '-')">
          <div v-for="(img, j) in fig.images" :key="j" class="figure-slot">
            <span class="figure-img-label">{{ img.label }}</span>
            <span class="figure-img-key">{{ truncate(img.minio_key) }}</span>
          </div>
        </div>
        <button class="btn btn-outline btn-sm" @click="editFigure(i)">{{ t('general_edit') }}</button>
        <button class="btn btn-red btn-sm" @click="removeFigure(i)">{{ t('general_delete') }}</button>
      </div>
    </div>

    <!-- Create figure button -->
    <button v-if="!showModal" class="btn btn-outline btn-sm" @click="openCreateFigure">
      {{ t('exp_figure_create_btn') }}
    </button>

    <!-- Figure modal -->
    <div v-if="showModal" class="modal-backdrop" @click.self="closeFigureModal">
      <div class="modal" style="width:500px">
        <h2>{{ editingIdx >= 0 ? t('exp_figure_edit') : t('exp_figure_new') }}</h2>
        <div class="form-group">
          <label>{{ t('exp_figure_title_label') }}</label>
          <input v-model="figureForm.title" :placeholder="t('exp_figure_title_label')" />
        </div>
        <div class="form-group">
          <label>{{ t('exp_figure_legend_label') }}</label>
          <textarea v-model="figureForm.legend" rows="3" :placeholder="t('exp_figure_legend_label') + '…'"></textarea>
        </div>
        <div class="form-group">
          <label>{{ t('exp_figure_layout_label') }}</label>
          <select v-model="figureForm.layout">
            <option value="1x1">1×1</option>
            <option value="1x2">1×2</option>
            <option value="2x1">2×1</option>
            <option value="2x2">2×2</option>
            <option value="1x3">1×3</option>
            <option value="3x1">3×1</option>
          </select>
        </div>
        <div class="form-group">
          <label>Images (minio_key, label)</label>
          <div v-for="(img, i) in figureForm.images" :key="i" class="figure-img-row">
            <input v-model="img.minio_key" placeholder="minio_key" class="half-input" />
            <input v-model="img.label" placeholder="Label (A, B…)" class="half-input" style="max-width:80px" />
            <button class="icon-btn" @click="figureForm.images.splice(i, 1)">×</button>
          </div>
          <button class="btn btn-outline btn-sm" @click="figureForm.images.push({ minio_key: '', label: '' })">+ Image</button>
        </div>
        <div class="modal-footer">
          <button class="btn btn-outline" @click="closeFigureModal">{{ t('general_cancel') }}</button>
          <button class="btn btn-blue" @click="saveFigure">{{ t('general_save') }}</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { Figure, FigureImage } from '~/types'
const { t } = useI18n()

const props = defineProps<{
  figures: Figure[]
  expId: string
}>()

const emit = defineEmits<{
  update: [figures: Figure[]]
}>()

const showModal = ref(false)
const editingIdx = ref(-1)
const figureForm = ref<{ title: string; legend: string; layout: string; images: FigureImage[] }>({
  title: '', legend: '', layout: '1x1', images: [],
})

const localFigures = ref<Figure[]>([])

watch(() => props.figures, (val) => {
  localFigures.value = JSON.parse(JSON.stringify(val || []))
}, { immediate: true })

function openCreateFigure() {
  editingIdx.value = -1
  figureForm.value = { title: '', legend: '', layout: '1x1', images: [] }
  showModal.value = true
}

function editFigure(i: number) {
  editingIdx.value = i
  const f = localFigures.value[i]
  figureForm.value = {
    title: f.title || '',
    legend: f.legend || '',
    layout: f.layout || '1x1',
    images: f.images ? [...f.images] : [],
  }
  showModal.value = true
}

function closeFigureModal() { showModal.value = false }

function saveFigure() {
  const fig: Figure = {
    title: figureForm.value.title,
    legend: figureForm.value.legend,
    layout: figureForm.value.layout,
    images: figureForm.value.images,
  }
  if (editingIdx.value >= 0) {
    localFigures.value[editingIdx.value] = fig
  } else {
    localFigures.value.push(fig)
  }
  showModal.value = false
  emit('update', localFigures.value)
}

function removeFigure(i: number) {
  localFigures.value.splice(i, 1)
  emit('update', localFigures.value)
}

function truncate(s: string | undefined) {
  if (!s) return ''
  return s.length > 30 ? s.slice(-30) : s
}
</script>

<style scoped>
.figure-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 12px; margin-bottom: 12px; }
.figure-card {
  background: var(--surface); border: 1px solid var(--border); border-radius: 10px;
  padding: 14px; display: flex; flex-direction: column; gap: 6px;
}
.figure-label { font-size: 11px; color: var(--cyan); font-weight: 700; }
.figure-title { font-weight: 600; font-size: 13px; }
.figure-legend { font-size: 11px; color: var(--text2); }
.figure-layout { display: grid; gap: 4px; padding: 8px; background: rgba(0,0,0,.2); border-radius: 6px; }
.layout-1-1 { grid-template-columns: 1fr; }
.layout-1-2 { grid-template-columns: 1fr 1fr; }
.layout-2-1 { grid-template-columns: 1fr; grid-template-rows: 1fr 1fr; }
.layout-2-2 { grid-template-columns: 1fr 1fr; grid-template-rows: 1fr 1fr; }
.layout-1-3 { grid-template-columns: 1fr 1fr 1fr; }
.layout-3-1 { grid-template-columns: 1fr; grid-template-rows: 1fr 1fr 1fr; }
.figure-slot {
  display: flex; flex-direction: column; align-items: center;
  padding: 4px; background: rgba(0,212,255,.06); border-radius: 4px; font-size: 10px;
}
.figure-img-label { font-weight: 700; color: var(--cyan); }
.figure-img-key { color: var(--muted); word-break: break-all; }
.figure-img-row { display: flex; gap: 6px; margin-bottom: 4px; }
.half-input {
  flex: 1; padding: 6px 8px; border: 1.5px solid var(--border); border-radius: 6px;
  background: rgba(0,0,0,.3); color: var(--text); font-size: 12px;
}
</style>
