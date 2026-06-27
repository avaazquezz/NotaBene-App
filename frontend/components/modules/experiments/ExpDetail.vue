<!-- ─────────────────────────────────────────────────────────────────────────────
  ExpDetail — Reusable experiment detail wrapper (for modals / embed)
────────────────────────────────────────────────────────────────────────────── -->
<template>
  <div v-if="exp" class="exp-detail">
    <div class="detail-header">
      <h2>{{ exp.title }}</h2>
      <div class="detail-meta">
        <span class="badge badge-grey">{{ exp.type || '—' }}</span>
        <span class="badge" :class="statusBadge(exp.status)">{{ statusLabel(exp.status) }}</span>
        <span class="meta-chip" v-if="exp.project_name">{{ exp.project_name }}</span>
      </div>
    </div>

    <div v-if="exp.goal || exp.readout" class="detail-goal">
      <div v-if="exp.goal"><strong>{{ t('exp_detail_objective') }}&nbsp;:</strong> {{ exp.goal }}</div>
      <div v-if="exp.readout"><strong>{{ t('exp_detail_readout') }}&nbsp;:</strong> {{ exp.readout }}</div>
    </div>

    <!-- Steps summary -->
    <div v-if="exp.steps?.length" style="margin-top:12px">
      <strong style="color:var(--muted);font-size:11px">PROTOCOLE ({{ completedSteps }}/{{ exp.steps.length }})</strong>
      <div class="progress-bar" style="margin-top:4px">
        <div class="progress-fill" :style="{ width: stepPercent + '%' }"></div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { Experiment } from '~/types'

const props = defineProps<{ exp: Experiment }>()
const { t } = useI18n()

const completedSteps = computed(() =>
  props.exp.steps?.filter(s => s.completed).length || 0
)
const stepPercent = computed(() => {
  if (!props.exp.steps?.length) return 0
  return Math.round((completedSteps.value / props.exp.steps.length) * 100)
})

function statusBadge(status: string) {
  const m: Record<string, string> = {
    'Planifiée': 'badge-grey', 'En cours': 'badge-blue',
    'Terminée': 'badge-green', 'Suspendue': 'badge-orange',
  }
  return m[status] || 'badge-grey'
}

function statusLabel(status: string) {
  const m: Record<string, string> = {
    'Planifiée': t('status_planned'),
    'En cours':  t('status_in_progress'),
    'Terminée':  t('status_completed'),
    'Suspendue': t('status_suspended'),
  }
  return m[status] ?? status
}
</script>

<style scoped>
.exp-detail { padding: 8px; }
.detail-header { margin-bottom: 12px; }
.detail-header h2 { font-size: 18px; font-weight: 800; color: #fff; margin-bottom: 6px; }
.detail-meta { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
.detail-goal {
  background: var(--cyan-dim); border-left: 3px solid var(--cyan);
  padding: 12px 14px; border-radius: 0 8px 8px 0; font-size: 13px; line-height: 1.5;
}
.detail-goal strong { color: var(--cyan); }
</style>
