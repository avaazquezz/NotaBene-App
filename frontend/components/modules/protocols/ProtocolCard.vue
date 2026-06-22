<script setup lang="ts">
import type { Protocol } from '~/types'

const props = defineProps<{ protocol: Protocol }>()
const emit = defineEmits<{
  open: [p: Protocol]
  edit: [p: Protocol]
  archive: [p: Protocol]
  duplicate: [p: Protocol]
  delete: [p: Protocol]
}>()

const store = useProtocolsStore()
const { t, locale } = useI18n()

function formatDate(d: string) {
  return new Date(d).toLocaleDateString(locale.value === 'fr' ? 'fr-FR' : 'en-US', { day: '2-digit', month: 'short', year: 'numeric' })
}

function categoryColor(cat: string | null): string {
  if (!cat) return 'var(--border2)'
  const h = [...cat].reduce((acc, c) => acc + c.charCodeAt(0), 0)
  const colors = ['var(--cyan)', 'var(--purple)', 'var(--green)', 'var(--orange)', 'var(--yellow)']
  return colors[h % colors.length]
}
</script>

<template>
<div :class="['protocol-card', { archived: protocol.archived }]" @click="$emit('open', protocol)">
  <!-- Category bar -->
  <div class="cat-bar" :style="{ background: categoryColor(protocol.category) }"></div>

  <div class="card-body">
    <div class="card-head">
      <div class="card-title">{{ protocol.name }}</div>
      <div class="card-actions" @click.stop>
        <button class="icon-btn" :title="t('general_edit')" @click="$emit('edit', protocol)">✏️</button>
        <button class="icon-btn" :title="t('prot_card_duplicate')" @click="$emit('duplicate', protocol)">📋</button>
        <button class="icon-btn" :title="protocol.archived ? t('prot_card_unarchive') : t('prot_card_archive')" @click="$emit('archive', protocol)">
          {{ protocol.archived ? '📂' : '🗄' }}
        </button>
        <button class="icon-btn icon-danger" :title="t('general_delete')" @click="$emit('delete', protocol)">🗑</button>
      </div>
    </div>

    <div class="card-category" v-if="protocol.category">
      <span class="cat-dot" :style="{ background: categoryColor(protocol.category) }"></span>
      {{ protocol.category }}
    </div>

    <p v-if="protocol.description" class="card-desc">{{ protocol.description }}</p>

    <div class="card-meta">
      <span v-if="protocol.step_count" class="meta-item">{{ t('prot_prev_steps_stat', { n: protocol.step_count }) }}</span>
      <span v-if="protocol.usage_count" class="meta-item usage">{{ t('prot_prev_uses_stat', { n: protocol.usage_count }) }}</span>
      <span v-if="protocol.has_reagents" class="meta-item">{{ t('prot_has_reagents') }}</span>
    </div>

    <div v-if="protocol.tags?.length" class="card-tags">
      <span v-for="tag in protocol.tags.slice(0, 5)" :key="tag" class="tag">{{ tag }}</span>
      <span v-if="protocol.tags.length > 5" class="tag tag-more">+{{ protocol.tags.length - 5 }}</span>
    </div>

    <div class="card-footer">
      <span class="card-date">{{ formatDate(protocol.updated_at) }}</span>
      <span v-if="protocol.archived" class="archived-badge">Archivé</span>
    </div>
  </div>
</div>
</template>

<style scoped>
.protocol-card { background:var(--surface); border:1px solid var(--border); border-radius:12px; cursor:pointer; transition:all .15s; overflow:hidden; display:flex; flex-direction:column; position:relative }
.protocol-card:hover { border-color:var(--border2); transform:translateY(-1px); box-shadow:0 4px 16px rgba(0,0,0,.2) }
.protocol-card.archived { opacity:.65 }
.cat-bar { height:3px; width:100%; flex-shrink:0 }
.card-body { padding:14px; display:flex; flex-direction:column; gap:8px; flex:1 }
.card-head { display:flex; justify-content:space-between; align-items:flex-start; gap:8px }
.card-title { font-size:14px; font-weight:700; color:var(--text); line-height:1.3; flex:1 }
.card-actions { display:flex; gap:2px; flex-shrink:0 }
.icon-btn { background:transparent; border:none; border-radius:6px; padding:4px 6px; cursor:pointer; font-size:13px; opacity:.6; transition:.15s; line-height:1 }
.icon-btn:hover { opacity:1; background:var(--surface2) }
.icon-danger:hover { background:rgba(255,59,59,.15) }
.card-category { display:flex; align-items:center; gap:6px; font-size:12px; color:var(--text2); font-weight:600 }
.cat-dot { width:8px; height:8px; border-radius:50%; flex-shrink:0 }
.card-desc { font-size:13px; color:var(--text2); line-height:1.5; margin:0; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden }
.card-meta { display:flex; flex-wrap:wrap; gap:8px }
.meta-item { font-size:11px; color:var(--muted); background:var(--surface2); padding:2px 8px; border-radius:12px }
.usage { color:var(--cyan); background:var(--cyan-dim) }
.card-tags { display:flex; flex-wrap:wrap; gap:4px }
.tag { font-size:11px; background:var(--surface2); color:var(--text2); padding:2px 8px; border-radius:12px }
.tag-more { background:transparent; border:1px solid var(--border); color:var(--muted) }
.card-footer { display:flex; justify-content:space-between; align-items:center; margin-top:auto; padding-top:6px; border-top:1px solid var(--border) }
.card-date { font-size:11px; color:var(--muted) }
.archived-badge { font-size:10px; background:var(--surface2); color:var(--muted); padding:2px 8px; border-radius:12px; text-transform:uppercase; letter-spacing:.5px }
</style>
