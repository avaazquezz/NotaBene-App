<template>
  <div
    class="alert-card"
    :class="[`alert-card--${alert.level}`, { 'alert-card--resolved': alert.resolved }]"
  >
    <!-- Header: badge + level + type pill + date -->
    <div class="alert-card__header">
      <span class="alert-card__level-dot" :class="`dot--${alert.level}`" />
      <span v-if="categoryIcon" class="alert-card__category-icon">{{ categoryIcon }}</span>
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

    <!-- Quick actions para alertas de inventario auto -->
    <div v-if="alert.source_type === 'inventory' && alert.type === 'auto' && !alert.resolved" class="alert-card__actions">
      <button class="alert-card__action-btn" @click.stop="$emit('viewItem', alert.source)">
        🔍 {{ t('alert_action_view_item') }}
      </button>
      <button class="alert-card__action-btn alert-card__action-btn--primary" @click.stop="$emit('createOrder', alert.source)">
        📦 {{ t('alert_action_create_order') }}
      </button>
    </div>

    <!-- Footer meta -->
    <div class="alert-card__footer">
      <span v-if="alert.category" class="alert-card__category">{{ categoryLabel(alert.category) }}</span>
      <span v-if="alert.deadline" class="alert-card__deadline">
        {{ t('alert_deadline') }}: {{ alert.deadline }}
      </span>
      <span v-if="alert.resolved_at" class="alert-card__resolved-info">
        {{ t('alert_resolved_at') }}: {{ formatDate(alert.resolved_at) }}
      </span>
      <!-- Chips de menciones -->
      <div v-if="alert.mentions?.length" class="alert-card__mentions">
        <span class="alert-card__mentions-label">@</span>
        <span v-for="uid in alert.mentions.slice(0, 3)" :key="uid" class="mention-chip">
          {{ getMemberName(uid) }}
        </span>
        <span v-if="alert.mentions.length > 3" class="mention-chip mention-chip--more">
          +{{ alert.mentions.length - 3 }}
        </span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { Alert } from '~/types'
import { useTeamStore } from '~/stores/team'

interface Props {
  alert: Alert
}
const props = defineProps<Props>()
defineEmits<{
  resolve: [id: string]
  delete: [id: string]
  viewItem: [sourceId: string | null]
  createOrder: [sourceId: string | null]
}>()

const { t } = useI18n()
const { fmtDateTime } = useI18nDate()
const teamStore = useTeamStore()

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

const categoryIcon = computed(() => {
  const m: Record<string, string> = {
    stock_bas:         '⚠️',
    peremption:        '🗓️',
    expire:            '❌',
    commande_retard:   '📦',
    sevrage:           '🐭',
    batch_expire:      '❌',
    batch_peremption:  '🗓️',
  }
  return m[props.alert.category ?? ''] ?? ''
})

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

function getMemberName(uid: string): string {
  const m = teamStore.members.find(m => m.id === uid)
  return m ? m.name.split(' ')[0] : uid.slice(0, 6)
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

.alert-card__category-icon {
  font-size: 14px;
  line-height: 1;
}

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

/* Quick actions */
.alert-card__actions {
  display: flex;
  gap: 8px;
  padding: 6px 0;
}
.alert-card__action-btn {
  font-size: 11px;
  padding: 4px 10px;
  border-radius: 6px;
  border: 1px solid var(--color-border);
  background: var(--color-bg-alt);
  color: var(--color-text);
  cursor: pointer;
  transition: background 0.1s;
}
.alert-card__action-btn:hover { background: var(--color-border); }
.alert-card__action-btn--primary {
  background: rgba(6,182,212,0.1);
  border-color: var(--color-primary);
  color: var(--color-primary);
}

.alert-card__footer {
  display: flex;
  gap: var(--spacing-md);
  flex-wrap: wrap;
  font-size: var(--font-xs);
  color: var(--color-text-muted);
  padding-top: var(--spacing-xs);
  border-top: 1px solid var(--color-border-soft, var(--color-border));
  align-items: center;
}
.alert-card__category {
  font-weight: 500;
  color: var(--color-primary);
}
.alert-card__resolved-info {
  font-style: italic;
}

/* Mention chips */
.alert-card__mentions {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-wrap: wrap;
}
.alert-card__mentions-label { color: var(--color-primary); font-weight: 700; font-size: 11px; }
.mention-chip {
  background: rgba(99,102,241,0.12);
  color: var(--color-primary);
  font-size: 10px;
  padding: 1px 6px;
  border-radius: 9999px;
  font-weight: 500;
}
.mention-chip--more { background: var(--color-bg-alt); color: var(--color-text-muted); }
</style>
