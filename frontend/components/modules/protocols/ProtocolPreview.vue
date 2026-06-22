<script setup lang="ts">
import type { Protocol } from '~/types'
const { t, locale } = useI18n()

const props = defineProps<{ open: boolean; protocol: Protocol | null }>()
const emit = defineEmits<{ close: []; edit: [p: Protocol]; link: [p: Protocol] }>()

type Tab = 'steps' | 'reagents' | 'info'
const activeTab = ref<Tab>('steps')
watch(() => props.open, v => { if (v) activeTab.value = 'steps' })

function formatDate(d: string) {
  return new Date(d).toLocaleString(locale.value === 'fr' ? 'fr-FR' : 'en-US')
}

const parsedSteps = computed<string[]>(() => {
  if (!props.protocol?.steps) return []
  return props.protocol.steps.split('\n').filter(l => l.trim())
})

function stepNumber(line: string): string | null {
  const m = line.match(/^(\d+)[.)]\s*/)
  return m ? m[1] : null
}

function stepText(line: string): string {
  return line.replace(/^\d+[.)]\s*/, '').trim()
}

function categoryColor(cat: string | null): string {
  if (!cat) return 'var(--cyan)'
  const h = [...cat].reduce((acc, c) => acc + c.charCodeAt(0), 0)
  const colors = ['var(--cyan)', 'var(--purple)', 'var(--green)', 'var(--orange)', 'var(--yellow)']
  return colors[h % colors.length]
}
</script>

<template>
<AppModal :open="open" :title="protocol?.name ?? ''" width="760px" @close="$emit('close')">
  <div v-if="protocol">
    <!-- Header meta -->
    <div class="preview-header">
      <div class="header-left">
        <div v-if="protocol.category" class="cat-badge" :style="{ borderColor: categoryColor(protocol.category), color: categoryColor(protocol.category) }">
          {{ protocol.category }}
        </div>
        <div class="stats-row">
          <span v-if="protocol.step_count" class="stat">{{ t('prot_prev_steps_stat', { n: protocol.step_count }) }}</span>
          <span class="stat">{{ t('prot_prev_uses_stat', { n: protocol.usage_count }) }}</span>
          <span v-if="protocol.has_reagents" class="stat">{{ t('prot_prev_has_reagents') }}</span>
        </div>
      </div>
      <div class="header-actions">
        <button class="btn btn-sm btn-outline" @click="$emit('link', protocol)">{{ t('prot_prev_link_btn') }}</button>
        <button class="btn btn-sm btn-blue" @click="$emit('edit', protocol)">{{ t('prot_prev_edit_btn') }}</button>
      </div>
    </div>

    <div v-if="protocol.description" class="description-block">
      {{ protocol.description }}
    </div>

    <div v-if="protocol.tags?.length" class="tags-row">
      <span v-for="tag in protocol.tags" :key="tag" class="tag">{{ tag }}</span>
    </div>

    <!-- Tabs -->
    <div class="tabs">
      <button :class="['tab-btn', { active: activeTab === 'steps' }]" @click="activeTab = 'steps'">
        {{ t('prot_prev_steps', { n: parsedSteps.length }) }}
      </button>
      <button :class="['tab-btn', { active: activeTab === 'reagents' }]" @click="activeTab = 'reagents'">
        {{ t('prot_prev_reagents') }}
      </button>
      <button :class="['tab-btn', { active: activeTab === 'info' }]" @click="activeTab = 'info'">
        {{ t('prot_prev_info') }}
      </button>
    </div>

    <!-- Steps -->
    <div v-if="activeTab === 'steps'" class="tab-content">
      <div v-if="!parsedSteps.length" class="empty-tab">{{ t('prot_prev_no_steps') }}</div>
      <div v-else class="steps-list">
        <div v-for="(line, i) in parsedSteps" :key="i" class="step-item">
          <div class="step-num">{{ stepNumber(line) ?? (i + 1) }}</div>
          <div class="step-text">{{ stepText(line) || line }}</div>
        </div>
      </div>
    </div>

    <!-- Reagents -->
    <div v-if="activeTab === 'reagents'" class="tab-content">
      <div v-if="!protocol.reagents && !protocol.conditions" class="empty-tab">{{ t('prot_prev_no_reagents') }}</div>
      <div v-else>
        <div v-if="protocol.reagents" class="reagents-block">
          <div class="block-label">{{ t('prot_prev_reagents_label') }}</div>
          <pre class="reagents-pre">{{ protocol.reagents }}</pre>
        </div>
        <div v-if="protocol.conditions" class="reagents-block" style="margin-top:16px">
          <div class="block-label">{{ t('prot_prev_conditions_label') }}</div>
          <pre class="reagents-pre">{{ protocol.conditions }}</pre>
        </div>
      </div>
    </div>

    <!-- Info -->
    <div v-if="activeTab === 'info'" class="tab-content">
      <div class="info-grid">
        <div class="info-item"><label>{{ t('prot_prev_created') }}</label><span>{{ formatDate(protocol.created_at) }}</span></div>
        <div class="info-item"><label>{{ t('prot_prev_updated') }}</label><span>{{ formatDate(protocol.updated_at) }}</span></div>
        <div class="info-item"><label>{{ t('prot_prev_uses') }}</label><span>{{ protocol.usage_count }}</span></div>
        <div class="info-item"><label>{{ t('prot_prev_status') }}</label>
          <AppBadge :variant="protocol.archived ? 'grey' : 'green'">{{ protocol.archived ? t('prot_prev_archived') : t('prot_prev_active') }}</AppBadge>
        </div>
      </div>
    </div>
  </div>
</AppModal>
</template>

<style scoped>
.preview-header { display:flex; justify-content:space-between; align-items:flex-start; gap:12px; margin-bottom:12px; flex-wrap:wrap }
.header-left { display:flex; flex-direction:column; gap:8px }
.cat-badge { display:inline-flex; align-items:center; border:1px solid; border-radius:20px; padding:3px 12px; font-size:12px; font-weight:600 }
.stats-row { display:flex; gap:10px; flex-wrap:wrap }
.stat { font-size:12px; color:var(--text2); background:var(--surface2); padding:3px 10px; border-radius:12px }
.header-actions { display:flex; gap:8px }
.description-block { background:var(--surface2); border-left:3px solid var(--cyan); padding:10px 14px; border-radius:4px; font-size:13px; color:var(--text2); line-height:1.6; margin-bottom:12px }
.tags-row { display:flex; flex-wrap:wrap; gap:4px; margin-bottom:14px }
.tag { font-size:11px; background:var(--surface2); color:var(--text2); padding:3px 10px; border-radius:12px }
.tabs { display:flex; gap:4px; border-bottom:1px solid var(--border); margin-bottom:16px }
.tab-btn { background:transparent; border:none; border-bottom:2px solid transparent; color:var(--text2); padding:8px 14px; cursor:pointer; font-size:13px; font-weight:600; font-family:inherit; transition:.15s }
.tab-btn:hover { color:var(--text) }
.tab-btn.active { color:var(--cyan); border-bottom-color:var(--cyan) }
.tab-content { min-height:200px; max-height:440px; overflow-y:auto }
.empty-tab { text-align:center; color:var(--muted); padding:48px; font-size:13px }
.steps-list { display:flex; flex-direction:column; gap:0 }
.step-item { display:flex; gap:14px; padding:10px 0; border-bottom:1px solid var(--border); align-items:flex-start }
.step-item:last-child { border-bottom:none }
.step-num { width:28px; height:28px; border-radius:50%; background:var(--cyan); color:#000; font-size:12px; font-weight:800; display:flex; align-items:center; justify-content:center; flex-shrink:0; margin-top:1px }
.step-text { font-size:13px; color:var(--text); line-height:1.6; flex:1 }
.reagents-block { }
.block-label { font-size:12px; font-weight:700; color:var(--text2); text-transform:uppercase; letter-spacing:.5px; margin-bottom:8px }
.reagents-pre { background:var(--surface2); border-radius:8px; padding:12px 14px; font-size:12px; color:var(--text2); white-space:pre-wrap; font-family:monospace; line-height:1.6; margin:0 }
.info-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(140px,1fr)); gap:12px }
.info-item { display:flex; flex-direction:column; gap:4px }
.info-item label { font-size:11px; color:var(--muted); text-transform:uppercase; letter-spacing:.4px }
.info-item span { font-size:13px; color:var(--text) }
</style>
