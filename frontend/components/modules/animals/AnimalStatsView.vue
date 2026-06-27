<script setup lang="ts">
import type { AnimalStats } from '~/stores/animals'
const { t } = useI18n()
const props = defineProps<{ stats: AnimalStats | null; loading: boolean }>()
defineEmits<{ refresh: [] }>()

function pct(n: number, total: number) {
  if (!total) return 0
  return Math.round((n / total) * 100)
}

const STAT_STATUS_MAP = computed<Record<string, string>>(() => ({
  'Vivant':     t('anim_st_alive'),
  'Euthanasié': t('anim_st_euthanised'),
  'Décédé':     t('anim_st_dead'),
  'Transféré':  t('anim_st_transferred'),
  'Perdu':      t('anim_st_lost'),
  'Exclu':      t('anim_st_excluded'),
  'Actif':      t('anim_st_active'),
  'Archivé':    t('anim_st_archived'),
}))

const STAT_TRACKING_MAP = computed<Record<string, string>>(() => ({
  'Nouveau-ne':           t('anim_ts_newborn'),
  'A sevrer':             t('anim_ts_wean'),
  'ID a attribuer':       t('anim_ts_id_needed'),
  'Sevre':                t('anim_ts_weaned'),
  'A genotyper':          t('anim_ts_geno_needed'),
  'Genotypage en cours':  t('anim_ts_geno_progress'),
  'Genotype confirme':    t('anim_ts_geno_confirmed'),
  'Disponible':           t('anim_ts_available'),
  'Reserve':              t('anim_ts_reserved'),
  'En experience':        t('anim_ts_experiment'),
  'Suivi termine':        t('anim_ts_done'),
}))

function barColor(label: string) {
  const m: Record<string, string> = {
    'Vivant': 'var(--green)', 'Euthanasié': 'var(--red)', 'Décédé': 'var(--grey)',
    'Transféré': 'var(--cyan)', 'Disponible': 'var(--green)', 'En experience': 'var(--cyan)',
    'A sevrer': 'var(--yellow)', 'A genotyper': 'var(--orange)'
  }
  return m[label] || 'var(--border2)'
}

const SPECIES_MAP = computed<Record<string, string>>(() => ({
  'Souris': t('anim_sp_souris'),
  'Rat': t('anim_sp_rat'),
  'Zebrafish': t('anim_sp_zebrafish'),
  'Lapin': t('anim_sp_lapin'),
  'Cobaye': t('anim_sp_cobaye'),
  'Autre': t('anim_sp_other'),
}))

function exportStatsCSV() {
  if (!props.stats) return
  const rows: (string | number)[][] = [
    ['Métrique', 'Valeur'],
    ['Total', props.stats.total],
    ['Vivants', props.stats.vivants],
    ['Euthanasiés', props.stats.euthanasies],
    ['Décédés', props.stats.decedes],
    ['Transférés', props.stats.transferes],
    ['En experience', props.stats.en_experience],
    ['A sevrer', props.stats.a_sevrer],
    ['A genotyper', props.stats.a_genotyper],
    ['Notes critiques actives', props.stats.notes_critiques_actives],
    ['Accouplements actifs', props.stats.active_matings],
    ['Cohortes actives', props.stats.active_cohorts],
    ...Object.entries(props.stats.by_species || {}).map(([k, v]) => [`Espèce: ${k}`, v]),
  ]
  const csv = rows.map(r => r.map(v => `"${String(v).replace(/"/g, '""')}"`).join(',')).join('\n')
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `animaux_stats_${new Date().toISOString().slice(0, 10)}.csv`
  a.click()
  URL.revokeObjectURL(url)
}
</script>

<template>
<div class="stats-toolbar">
  <button class="btn btn-sm btn-ghost" @click="$emit('refresh')">🔄 {{ t('anim_stats_refresh') }}</button>
  <button class="btn btn-sm btn-ghost" :disabled="!props.stats" @click="exportStatsCSV">📊 {{ t('anim_stats_export_csv') }}</button>
</div>
<div class="stats-view">
  <div v-if="loading" class="loading-state">{{ t('anim_stats_loading') }}</div>
  <div v-else-if="!stats" class="empty-inline">{{ t('anim_stats_empty') }}</div>
  <div v-else>
    <!-- KPI cards -->
    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-value">{{ stats.total }}</div>
        <div class="kpi-label">{{ t('anim_stats_total') }}</div>
      </div>
      <div class="kpi-card kpi-green">
        <div class="kpi-value">{{ stats.vivants }}</div>
        <div class="kpi-label">{{ t('anim_stats_alive') }}</div>
      </div>
      <div class="kpi-card kpi-cyan">
        <div class="kpi-value">{{ stats.en_experience }}</div>
        <div class="kpi-label">{{ t('anim_stats_in_exp') }}</div>
      </div>
      <div class="kpi-card kpi-yellow">
        <div class="kpi-value">{{ stats.a_sevrer }}</div>
        <div class="kpi-label">{{ t('anim_stats_to_wean') }}</div>
      </div>
      <div class="kpi-card kpi-orange">
        <div class="kpi-value">{{ stats.a_genotyper }}</div>
        <div class="kpi-label">{{ t('anim_stats_to_geno') }}</div>
      </div>
      <div class="kpi-card kpi-red">
        <div class="kpi-value">{{ stats.notes_critiques_actives }}</div>
        <div class="kpi-label">{{ t('anim_stats_crit_notes') }}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-value">{{ stats.active_matings }}</div>
        <div class="kpi-label">{{ t('anim_stats_matings') }}</div>
      </div>
      <div class="kpi-card kpi-red">
        <div class="kpi-value">{{ stats.euthanasies }}</div>
        <div class="kpi-label">{{ t('anim_stats_euthanised') }}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-value">{{ stats.decedes }}</div>
        <div class="kpi-label">{{ t('anim_stats_dead') }}</div>
      </div>
      <div class="kpi-card kpi-cyan">
        <div class="kpi-value">{{ stats.active_cohorts }}</div>
        <div class="kpi-label">{{ t('anim_stats_cohorts') }}</div>
      </div>
    </div>

    <!-- Bar charts -->
    <div class="charts-grid">
      <div class="chart-card">
        <div class="chart-title">{{ t('anim_stats_by_status') }}</div>
        <div class="bars">
          <div v-for="[k, v] in Object.entries(stats.by_status)" :key="k" class="bar-row">
            <div class="bar-label">{{ STAT_STATUS_MAP[k] ?? k }}</div>
            <div class="bar-track">
              <div class="bar-fill" :style="{ width: pct(v, stats.total)+'%', background: barColor(k) }"></div>
            </div>
            <div class="bar-count">{{ v }}</div>
          </div>
        </div>
      </div>

      <div class="chart-card">
        <div class="chart-title">{{ t('anim_stats_by_tracking') }}</div>
        <div class="bars">
          <div v-for="[k, v] in Object.entries(stats.by_tracking)" :key="k" class="bar-row">
            <div class="bar-label">{{ STAT_TRACKING_MAP[k] ?? k }}</div>
            <div class="bar-track">
              <div class="bar-fill" :style="{ width: pct(v, stats.total)+'%', background: barColor(k) }"></div>
            </div>
            <div class="bar-count">{{ v }}</div>
          </div>
        </div>
      </div>

      <div v-if="Object.keys(stats.by_lineage).length" class="chart-card">
        <div class="chart-title">{{ t('anim_stats_by_lineage') }}</div>
        <div class="bars">
          <div v-for="[k, v] in Object.entries(stats.by_lineage).slice(0,10)" :key="k" class="bar-row">
            <div class="bar-label">{{ k || 'N/A' }}</div>
            <div class="bar-track">
              <div class="bar-fill" :style="{ width: pct(v, stats.total)+'%' }"></div>
            </div>
            <div class="bar-count">{{ v }}</div>
          </div>
        </div>
      </div>

      <div v-if="Object.keys(stats.by_usage).length" class="chart-card">
        <div class="chart-title">{{ t('anim_stats_by_usage') }}</div>
        <div class="bars">
          <div v-for="[k, v] in Object.entries(stats.by_usage).slice(0,10)" :key="k" class="bar-row">
            <div class="bar-label">{{ k || 'N/A' }}</div>
            <div class="bar-track">
              <div class="bar-fill" :style="{ width: pct(v, stats.total)+'%' }"></div>
            </div>
            <div class="bar-count">{{ v }}</div>
          </div>
        </div>
      </div>

      <div v-if="stats.by_species && Object.keys(stats.by_species).length" class="chart-card">
        <div class="chart-title">{{ t('anim_stats_by_species') }}</div>
        <div class="bars">
          <div v-for="[k, v] in Object.entries(stats.by_species)" :key="k" class="bar-row">
            <div class="bar-label">{{ SPECIES_MAP[k] ?? k }}</div>
            <div class="bar-track">
              <div class="bar-fill" :style="{ width: pct(v, stats.total)+'%' }"></div>
            </div>
            <div class="bar-count">{{ v }}</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</div>
</template>

<style scoped>
.stats-view { padding-top:4px }
.loading-state, .empty-inline { text-align:center; color:var(--muted); padding:48px; font-size:14px }
.kpi-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(130px,1fr)); gap:12px; margin-bottom:24px }
.kpi-card { background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:16px; text-align:center }
.kpi-value { font-size:28px; font-weight:800; color:var(--text); line-height:1 }
.kpi-label { font-size:11px; color:var(--text2); margin-top:4px; text-transform:uppercase; letter-spacing:.4px }
.kpi-green .kpi-value { color:var(--green) }
.kpi-cyan .kpi-value { color:var(--cyan) }
.kpi-yellow .kpi-value { color:var(--yellow) }
.kpi-orange .kpi-value { color:var(--orange) }
.kpi-red .kpi-value { color:var(--red) }
.charts-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(300px,1fr)); gap:16px }
.chart-card { background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:16px }
.chart-title { font-size:12px; font-weight:700; color:var(--text2); text-transform:uppercase; letter-spacing:.5px; margin-bottom:12px }
.bars { display:flex; flex-direction:column; gap:7px }
.bar-row { display:grid; grid-template-columns:140px 1fr 32px; align-items:center; gap:8px }
.bar-label { font-size:12px; color:var(--text2); white-space:nowrap; overflow:hidden; text-overflow:ellipsis }
.bar-track { background:var(--surface2); border-radius:4px; height:8px; overflow:hidden }
.bar-fill { height:100%; border-radius:4px; background:var(--cyan); transition:width .5s ease }
.bar-count { font-size:12px; color:var(--text2); text-align:right }
.stats-toolbar { display: flex; gap: 8px; justify-content: flex-end; margin-bottom: 16px; }
</style>
