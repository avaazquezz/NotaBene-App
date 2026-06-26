<script setup lang="ts">
import type { Protocol, ProtocolExperiment } from '~/types'
const { t } = useI18n()
const { fmtDateTime, fmtDate } = useI18nDate()

const props = defineProps<{ open: boolean; protocol: Protocol | null }>()
const emit = defineEmits<{ close: []; edit: [p: Protocol]; link: [p: Protocol] }>()

type Tab = 'steps' | 'reagents' | 'info' | 'used_in' | 'extras'
const activeTab = ref<Tab>('steps')

const usedInExps = ref<ProtocolExperiment[]>([])
const usedInLoading = ref(false)

watch(() => props.open, async v => {
  if (!v) return
  activeTab.value = 'steps'
  if (props.protocol) {
    await loadUsedIn(props.protocol.id)
  }
})

async function loadUsedIn(protocolId: string) {
  usedInLoading.value = true
  try {
    const { $api } = useNuxtApp()
    usedInExps.value = await ($api as any)(`/api/protocols/${protocolId}/experiments`)
  } catch {
    usedInExps.value = []
  } finally {
    usedInLoading.value = false
  }
}

function formatDate(d: string) {
  return fmtDateTime(d)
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

function expStatusClass(status: string): string {
  const m: Record<string, string> = {
    'Planifiée': 'status-blue',
    'En cours': 'status-orange',
    'Terminée': 'status-green',
    'Suspendue': 'status-grey',
  }
  return m[status] || 'status-grey'
}

function expStatusLabel(status: string): string {
  const m: Record<string, string> = {
    'Planifiée': t('status_planned'),
    'En cours':  t('status_in_progress'),
    'Terminée':  t('status_completed'),
    'Suspendue': t('status_suspended'),
  }
  return m[status] ?? status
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
      <button :class="['tab-btn', { active: activeTab === 'extras' }]" @click="activeTab = 'extras'">
        {{ t('prot_tab_extras') }}
      </button>
      <button :class="['tab-btn', { active: activeTab === 'used_in' }]" @click="activeTab = 'used_in'">
        {{ t('prot_tab_used_in') }}
        <span v-if="protocol.usage_count" class="uses-count">{{ protocol.usage_count }}</span>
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

    <!-- Extras (OLA-1) -->
    <div v-if="activeTab === 'extras'" class="tab-content">
      <div v-if="!protocol.recommended_reagents?.length && !protocol.recommended_antibodies?.length && !protocol.experimental_conditions && !protocol.linked_files?.length"
        class="empty-tab">—</div>
      <div v-else class="extras-grid">
        <div v-if="protocol.recommended_reagents?.length">
          <div class="block-label">{{ t('prot_recommended_reagents_label') }}</div>
          <ul class="extras-list">
            <li v-for="r in protocol.recommended_reagents" :key="r">{{ r }}</li>
          </ul>
        </div>
        <div v-if="protocol.recommended_antibodies?.length">
          <div class="block-label">{{ t('prot_recommended_antibodies_label') }}</div>
          <ul class="extras-list">
            <li v-for="ab in protocol.recommended_antibodies" :key="ab">{{ ab }}</li>
          </ul>
        </div>
        <div v-if="protocol.experimental_conditions" style="grid-column:1/-1">
          <div class="block-label">{{ t('prot_experimental_conditions_label') }}</div>
          <pre class="reagents-pre">{{ protocol.experimental_conditions }}</pre>
        </div>
        <div v-if="protocol.linked_files?.length" style="grid-column:1/-1">
          <div class="block-label">{{ t('prot_linked_files_label') }}</div>
          <ul class="extras-list">
            <li v-for="f in protocol.linked_files" :key="f">
              <a v-if="f.startsWith('http')" :href="f" target="_blank" rel="noopener" class="file-link">{{ f }}</a>
              <span v-else>{{ f }}</span>
            </li>
          </ul>
        </div>
      </div>
    </div>

    <!-- Used in experiments (OLA-1 Tarea 3.2) -->
    <div v-if="activeTab === 'used_in'" class="tab-content">
      <div v-if="usedInLoading" class="empty-tab">{{ t('prot_used_in_loading') }}</div>
      <div v-else-if="!usedInExps.length" class="empty-tab">{{ t('prot_used_in_empty') }}</div>
      <div v-else>
        <div class="used-in-header">{{ t('prot_used_in_title', { n: usedInExps.length }) }}</div>
        <table class="used-table">
          <thead>
            <tr>
              <th>{{ t('prot_exp_col_title') }}</th>
              <th>{{ t('prot_exp_col_project') }}</th>
              <th>{{ t('prot_exp_col_status') }}</th>
              <th>{{ t('prot_exp_col_date') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="exp in usedInExps" :key="exp.id">
              <td>
                <NuxtLink :to="`/experiments/${exp.id}`" class="exp-link" @click="$emit('close')">
                  {{ exp.title }}
                </NuxtLink>
              </td>
              <td class="text-muted">{{ exp.project_name || '—' }}</td>
              <td>
                <span class="status-badge" :class="expStatusClass(exp.status)">{{ expStatusLabel(exp.status) }}</span>
              </td>
              <td class="text-muted text-nowrap">{{ fmtDate(exp.created_at) }}</td>
            </tr>
          </tbody>
        </table>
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
.uses-count { background:var(--cyan); color:#000; border-radius:10px; font-size:10px; font-weight:800; padding:1px 6px; margin-left:4px }
.used-in-header { font-size:13px; color:var(--text2); margin-bottom:10px; font-weight:600 }
.used-table { width:100%; border-collapse:collapse; font-size:12px }
.used-table th { background:var(--surface2); padding:7px 10px; text-align:left; font-size:11px; font-weight:700; color:var(--text2); text-transform:uppercase; letter-spacing:.3px; border-bottom:1px solid var(--border) }
.used-table td { padding:8px 10px; border-bottom:1px solid var(--border); color:var(--text) }
.exp-link { color:var(--cyan); text-decoration:none; font-weight:600 }
.exp-link:hover { text-decoration:underline }
.status-badge { padding:2px 8px; border-radius:10px; font-size:11px; font-weight:600 }
.status-blue { background:rgba(0,100,255,.15); color:#4da6ff }
.status-orange { background:rgba(255,140,0,.15); color:var(--orange) }
.status-green { background:rgba(0,200,100,.15); color:var(--green) }
.status-grey { background:rgba(128,128,128,.15); color:var(--text2) }
.text-muted { color:var(--text2) }
.text-nowrap { white-space:nowrap }
.extras-grid { display:grid; grid-template-columns:1fr 1fr; gap:14px }
.extras-list { margin:4px 0 0 0; padding:0 0 0 16px; color:var(--text2); font-size:13px; line-height:1.8 }
.file-link { color:var(--cyan); text-decoration:none }
.file-link:hover { text-decoration:underline }
</style>
