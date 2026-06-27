# OLA 2 — Integration Guide for [id].vue

## Components created

| Component | File | Status |
|---|---|---|
| `ExpFigurePanel` | `components/modules/experiments/ExpFigurePanel.vue` | **Ready** |
| `ExpExportModal` | `components/modules/experiments/ExpExportModal.vue` | **Ready** |

Both components are **standalone, fully self-contained** and need only minor
wiring in `[id].vue`. The `ExpFigurePanel` is already referenced in the
existing `[id].vue` (it replaces the old one in-place). `ExpExportModal`
requires a few new lines.

---

## 1. ExpFigurePanel — changes needed in [id].vue

### Current usage (already correct)

The panel is already wired in the Protocol tab:

```vue
<ExpFigurePanel
  :figures="exp.figures"
  :exp-id="exp.id"
  @update="doUpdateFigures"
/>
```

### Optional: move to Results tab

If you want Figures inside "Results" (per design spec), move the
`<ExpFigurePanel>` block from the `v-if="activeTab === 'protocol'"` section
to the `v-if="activeTab === 'results'"` section:

```vue
<!-- Results -->
<div v-if="activeTab === 'results'">
  <!-- existing result notes ... -->
  <ExpNoteList :notes="exp.notes || []" @delete="doDeleteNote" />

  <!-- ADD THIS after the notes list -->
  <ExpFigurePanel
    :figures="exp.figures"
    :exp-id="exp.id"
    @update="doUpdateFigures"
  />
</div>
```

### Props accepted

| Prop | Type | Required | Description |
|---|---|---|---|
| `figures` | `any[]` | yes | `exp.figures` from the store |
| `expId` | `string` | yes | `exp.id` |
| `readonly` | `boolean` | no | Hides edit controls (default: `false`) |

### Events emitted

| Event | Payload | Description |
|---|---|---|
| `update` | `LocalFigure[]` | Emitted on every change — call `doUpdateFigures(figures)` |
| `update:figures` | `LocalFigure[]` | Same payload, v-model compatible alias |

The existing `doUpdateFigures` handler in `[id].vue` calls
`store.updateFigures(expId.value, figures)` which PUTs to
`/api/experiments/{id}/figures` — no changes needed.

---

## 2. ExpExportModal — integration in [id].vue

### 2a. Add state variable

In `<script setup>` of `[id].vue`, add:

```typescript
const showExportModal = ref(false)
```

### 2b. Replace the existing export dropdown

Find the current export dropdown (around lines 27–32 of the template):

```vue
<div class="dropdown-wrapper">
  <button class="btn btn-outline btn-sm" @click="exportOpen = !exportOpen">{{ t('exp_detail_export') }}</button>
  <div v-if="exportOpen" class="dropdown-menu">
    <button @click="doExportPdf">{{ t('exp_detail_export_pdf') }}</button>
  </div>
</div>
```

Replace with:

```vue
<AppButton variant="outline" size="sm" @click="showExportModal = true">
  {{ t('exp_detail_export') }}
</AppButton>
```

Remove the `exportOpen` ref if it's no longer needed elsewhere.

### 2c. Add the modal at the bottom of the template

Just before `</div>` at the end of the main `v-if="exp"` block (near the
`<ExpModal>` component):

```vue
<ExpExportModal
  v-if="showExportModal && exp"
  :exp-id="exp.id"
  :exp-title="exp.title"
  @close="showExportModal = false"
/>
```

### 2d. Props accepted by ExpExportModal

| Prop | Type | Required | Description |
|---|---|---|---|
| `expId` | `string` | yes | `exp.id` |
| `expTitle` | `string` | yes | `exp.title` — used to name the downloaded file |

### 2e. Events emitted by ExpExportModal

| Event | Description |
|---|---|
| `close` | Emitted when user cancels or after successful download |

---

## 3. Backend — new endpoints added

These are **already live** in `backend/app/api/experiments.py`:

| Endpoint | Method | Description |
|---|---|---|
| `/api/experiments/{id}/export/pdf` | `POST` | Generate PDF report |
| `/api/experiments/{id}/export/word` | `POST` | Generate Word (.docx) report |

### Request body (both endpoints)

```json
{
  "include_general": true,
  "include_protocol": true,
  "include_results": true,
  "include_figures": true,
  "include_reagents": true,
  "include_animals": true,
  "include_notes": true,
  "include_history": false,
  "include_comments": false,
  "high_quality": true,
  "include_toc": false
}
```

### Response

Binary file stream (`application/pdf` or
`application/vnd.openxmlformats-officedocument.wordprocessingml.document`)
with `Content-Disposition: attachment; filename="NotaBene_<title>_<date>.pdf"`.

### System dependencies for PDF (weasyprint)

On Ubuntu/Debian:
```bash
apt-get install -y libpango-1.0-0 libpangocairo-1.0-0 libcairo2 \
  libgdk-pixbuf2.0-0 libffi-dev libglib2.0-0 libxml2 libxslt1.1
```

On the Docker image, add these to the Dockerfile before `pip install`.

---

## 4. Figure data format (new)

The new `ExpFigurePanel` saves figures with the following structure
(backward-compatible with the old format):

```json
[
  {
    "id": "fig-abc123",
    "order": 0,
    "title": "Western Blot — GAPDH control",
    "legend": "Protein expression levels after treatment.",
    "interpretation": "GAPDH loading control shows equal protein loading.",
    "layout": "side-by-side",
    "images": [
      {
        "url": "https://minio.../presigned-url",
        "minio_key": "experiments/abc/file.jpg",
        "sublabel": "A",
        "caption": "Control"
      },
      {
        "url": "https://minio.../presigned-url",
        "minio_key": "experiments/abc/file2.jpg",
        "sublabel": "B",
        "caption": "Treatment"
      }
    ],
    "selected_for_export": true
  }
]
```

The `layout` values are: `single`, `side-by-side`, `triple`, `grid-2x2`.

### URL refresh (optional future improvement)

Currently, `GET /api/experiments/{id}` does not regenerate presigned URLs for
figure images (only for `files` and `photos`). If URLs expire after 7 days,
add to `get_experiment` in `experiments.py`:

```python
# After refreshing files and photos URLs:
for fig in resp.figures:
    for img in fig.get("images", []):
        if img.get("minio_key") and not img.get("url"):
            try:
                img["url"] = await minio.get_presigned_url(img["minio_key"])
            except Exception:
                pass
```

---

## 5. i18n keys added

All keys are present in `fr.json`, `en.json`, and `es.json`:

- `fig_*` — 20+ keys for the figure panel
- `exp_export_*` — 20+ keys for the export modal

No existing keys were modified.
