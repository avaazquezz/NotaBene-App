<template>
  <div
    class="alert-card"
    :class="[`alert-card--${alert.level}`, { 'alert-card--resolved': alert.resolved }]"
  >
    <!-- Header: badge + level + type pill + date -->
    <div class="alert-card__header">
      <span class="alert-card__level-dot" :class="`dot--${alert.level}`" />
      <span class="alert-card__level-label">{{ levelLabel }}</span>
      <span class="alert-card__type-pill" :class="`pill--${alert.type}`">
        {{ alert.type === 'auto' ? t('alert_type_auto') : t('alert_type_manual') }}
      </span>
      <span class="alert-card__priority" :class="`priority--${alert.priority}`">
        {{ priorityLabel }}
      </span>
      <span class="alert-card__date">{{ formatDate(alert.created_at) }}</span>
      <button
        v-if="!alert.resolved"
        class="alert-card__resolve-btn"
        :title="t('alert_resolve')"
        @click.stop="$emit('resolve', alert.id)"
      >
        <span class="icon">✓</span>
      </button>
      <button
        class="alert-card__delete-btn"
        :title="t('alert_delete')"
        @click.stop="$emit('delete', alert.id)"
      >
        <span class="icon">×</span>
      </button>
    </div>

    <!-- Title -->
    <h3 class="alert-card__title">{{ alert.title || t('alert_no_title') }}</h3>

    <!-- Message -->
    <p class="alert-card__message">{{ alert.message }}</p>

    <!-- Footer meta -->
    <div class="alert-card__footer">
      <span v-if="alert.category" class="alert-card__category">{{ categoryLabel(alert.category) }}</span>
      <span v-if="alert.deadline" class="alert-card__deadline">
        {{ t('alert_deadline') }}: {{ alert.deadline }}
      </span>
      <span v-if="alert.resolved_at" class="alert-card__resolved-info">
        {{ t('alert_resolved_at') }}: {{ formatDate(alert.resolved_at) }}
      </span>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { Alert } from '~/types'

interface Props {
  alert: Alert
}
const props = defineProps<Props>()
defineEmits<{
  resolve: [id: string]
  delete: [id: string]
}>()

const { t } = useI18n()
const { fmtDateTime } = useI18nDate()

const levelLabel = computed(() => {
  const map: Record<string, string> = {
    info: t('alert_level_info'),
    warning: t('alert_level_warning'),
    critical: t('alert_level_critical'),
  }
  return map[props.alert.level] ?? props.alert.level
})

const CATEGORY_MAP: Record<string, string> = {
  stock_bas:        'alert_cat_stock_bas',
  peremption:       'alert_cat_peremption',
  expire:           'alert_cat_expire',
  commande_retard:  'alert_cat_commande_retard',
  sevrage:          'alert_cat_sevrage',
}

function categoryLabel(cat: string): string {
  return CATEGORY_MAP[cat] ? t(CATEGORY_MAP[cat]) : cat
}

const priorityLabel = computed(() => {
  const map: Record<string, string> = {
    low: t('alert_priority_low'),
    medium: t('alert_priority_medium'),
    high: t('alert_priority_high'),
    critical: t('alert_priority_critical'),
  }
  return map[props.alert.priority] ?? props.alert.priority
})

function formatDate(iso: string | null): string {
  return fmtDateTime(iso)
}
</script>

<style scoped>
.alert-card {
  border-radius: var(--radius-lg);
  border-left: 4px solid var(--color-border);
  background: var(--color-surface);
  padding: var(--spacing-md) var(--spacing-lg);
  display: flex;
  flex-direction: column;
  gap: var(--spacing-xs);
  transition: box-shadow 0.15s;
}
.alert-card:hover {
  box-shadow: var(--shadow-sm);
}
.alert-card--resolved {
  opacity: 0.65;
}

/* Level colours */
.alert-card--info    { border-left-color: var(--color-info, #3b82f6); }
.alert-card--warning { border-left-color: var(--color-warning, #f59e0b); }
.alert-card--critical{ border-left-color: var(--color-danger, #ef4444); }

.alert-card__header {
  display: flex;
  align-items: center;
  gap: var(--spacing-sm);
  flex-wrap: wrap;
}
.alert-card__level-dot {
  width: 8px; height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}
.dot--info     { background: var(--color-info, #3b82f6); }
.dot--warning  { background: var(--color-warning, #f59e0b); }
.dot--critical { background: var(--color-danger, #ef4444); }

.alert-card__level-label {
  font-size: var(--font-sm);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}
.alert-card--info    .alert-card__level-label { color: var(--color-info, #3b82f6); }
.alert-card--warning .alert-card__level-label { color: var(--color-warning, #f59e0b); }
.alert-card--critical .alert-card__level-label{ color: var(--color-danger, #ef4444); }

.alert-card__type-pill {
  font-size: var(--font-xs);
  padding: 2px 8px;
  border-radius: 9999px;
  font-weight: 500;
}
.pill--auto   { background: var(--color-primary-soft, rgba(99,102,241,.12)); color: var(--color-primary); }
.pill--manual { background: var(--color-secondary-soft, rgba(168,85,247,.12)); color: var(--color-secondary, #a855f7); }

.alert-card__priority {
  font-size: var(--font-xs);
  padding: 2px 8px;
  border-radius: var(--radius-sm);
  font-weight: 500;
}
.priority--low      { background: var(--color-bg-alt); color: var(--color-text-muted); }
.priority--medium   { background: #fef9c3; color: #854d0e; }
.priority--high     { background: #fee2e2; color: #991b1b; }
.priority--critical { background: #ef4444; color: #fff; }

.alert-card__date {
  margin-left: auto;
  font-size: var(--font-xs);
  color: var(--color-text-muted);
}
.alert-card__resolve-btn,
.alert-card__delete-btn {
  background: none;
  border: none;
  cursor: pointer;
  padding: 2px 6px;
  border-radius: var(--radius-sm);
  line-height: 1;
  font-size: 1rem;
  color: var(--color-text-muted);
  transition: background 0.1s, color 0.1s;
}
.alert-card__resolve-btn:hover { background: var(--color-success-soft, rgba(16,185,129,.12)); color: var(--color-success, #10b981); }
.alert-card__delete-btn:hover  { background: var(--color-danger-soft, rgba(239,68,68,.12));   color: var(--color-danger, #ef4444); }

.alert-card__title {
  font-size: var(--font-base);
  font-weight: 600;
  color: var(--color-text);
  margin: 0;
}
.alert-card__message {
  font-size: var(--font-sm);
  color: var(--color-text-secondary);
  line-height: 1.5;
  margin: 0;
}
.alert-card__footer {
  display: flex;
  gap: var(--spacing-md);
  flex-wrap: wrap;
  font-size: var(--font-xs);
  color: var(--color-text-muted);
  padding-top: var(--spacing-xs);
  border-top: 1px solid var(--color-border-soft, var(--color-border));
}
.alert-card__category {
  font-weight: 500;
  color: var(--color-primary);
}
.alert-card__resolved-info {
  font-style: italic;
}
</style>
