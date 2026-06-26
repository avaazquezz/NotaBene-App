<template>
  <div class="alerts-page">
    <!-- Header -->
    <div class="page-header">
      <div class="page-header__left">
        <h1 class="page-title">{{ t('nav_alerts') }}</h1>
        <p class="page-subtitle">{{ t('alert_subtitle') }}</p>
      </div>
      <div class="page-header__actions">
        <!-- Stats badges -->
        <div class="stats-badges">
          <span v-if="store.stats.critical > 0" class="badge badge--critical">
            {{ store.stats.critical }} {{ t('alert_level_critical') }}
          </span>
          <span v-if="store.stats.warning > 0" class="badge badge--warning">
            {{ store.stats.warning }} {{ t('alert_level_warning') }}
          </span>
          <span v-if="store.stats.mentions > 0" class="badge badge--mention">
            {{ store.stats.mentions }} {{ t('alert_tab_mention') }}
          </span>
        </div>
        <button class="btn btn--primary" @click="showCreateModal = true">
          + {{ t('alert_create_btn') }}
        </button>
      </div>
    </div>

    <!-- Tabs -->
    <div class="alert-tabs">
      <button
        v-for="tab in tabs"
        :key="tab.key"
        class="tab-btn"
        :class="{ 'tab-btn--active': store.activeTab === tab.key }"
        @click="store.setTab(tab.key)"
      >
        {{ tab.label }}
        <span v-if="tab.count" class="tab-count">{{ tab.count }}</span>
      </button>

      <!-- Level filter -->
      <div class="tab-spacer" />
      <select v-model="levelFilter" class="filter-select" @change="store.setLevelFilter(levelFilter || null)">
        <option value="">{{ t('alert_all_levels') }}</option>
        <option value="info">{{ t('alert_level_info') }}</option>
        <option value="warning">{{ t('alert_level_warning') }}</option>
        <option value="critical">{{ t('alert_level_critical') }}</option>
      </select>
    </div>

    <!-- Alert list -->
    <div class="alerts-list">
      <template v-if="store.loading">
        <div v-for="i in 5" :key="i" class="alert-skeleton" />
      </template>

      <template v-else-if="store.alerts.length === 0">
        <div class="alerts-empty">
          <div class="alerts-empty__icon">🔔</div>
          <p>{{ t('alert_no_cat') }}</p>
        </div>
      </template>

      <template v-else>
        <AlertCard
          v-for="alert in store.alerts"
          :key="alert.id"
          :alert="alert"
          @resolve="confirmResolve(alert.id)"
          @delete="confirmDelete(alert.id)"
          @view-item="onViewInventoryItem"
          @create-order="onCreateOrderFromAlert"
        />
      </template>
    </div>

    <!-- Pagination -->
    <div v-if="store.pages > 1" class="pagination">
      <button
        class="page-btn"
        :disabled="store.page <= 1"
        @click="store.fetchAlerts(store.page - 1)"
      >
        ← {{ t('prev') }}
      </button>
      <span class="page-info">{{ store.page }} / {{ store.pages }}</span>
      <button
        class="page-btn"
        :disabled="store.page >= store.pages"
        @click="store.fetchAlerts(store.page + 1)"
      >
        {{ t('next') }} →
      </button>
    </div>

    <!-- Create modal -->
    <ManualAlertModal
      v-if="showCreateModal"
      @close="showCreateModal = false"
      @created="onAlertCreated"
    />
  </div>
</template>

<script setup lang="ts">
import { useAlertsStore } from '~/stores/alerts'
import type { AlertTab } from '~/stores/alerts'
import AlertCard from '~/components/modules/alerts/AlertCard.vue'
import ManualAlertModal from '~/components/modules/alerts/ManualAlertModal.vue'

definePageMeta({})

const { t } = useI18n()
const store = useAlertsStore()

useHead({ title: () => `${t('nav_alerts')} — NotaBene` })

const showCreateModal = ref(false)
const levelFilter = ref('')
const toast = useToast()
const { confirm: confirmDialog } = useConfirm()

const tabs = computed(() => [
  { key: 'all' as AlertTab,      label: t('alert_tab_all'),      count: store.stats.unresolved || null },
  { key: 'auto' as AlertTab,     label: t('alert_tab_auto'),     count: store.stats.auto || null },
  { key: 'manual' as AlertTab,   label: t('alert_tab_manual'),   count: store.stats.manual || null },
  { key: 'mentions' as AlertTab, label: t('alert_tab_mention'),  count: store.stats.mentions || null },
  { key: 'resolved' as AlertTab, label: t('alert_tab_resolved'), count: null },
])

async function confirmResolve(id: string) {
  const ok = await confirmDialog({
    title: t('alert_resolve'),
    message: t('alert_confirm_resolve'),
    confirmLabel: t('alert_resolve_label'),
    cancelLabel: t('general_cancel'),
  })
  if (!ok) return
  try {
    await store.resolveAlert(id)
    toast.success(t('alert_resolved_msg'))
  } catch {
    toast.error(t('alert_resolve_error'))
  }
}

async function confirmDelete(id: string) {
  const ok = await confirmDialog({
    title: t('alert_delete'),
    message: t('alert_confirm_delete'),
    confirmLabel: t('general_delete'),
    cancelLabel: t('general_cancel'),
    variant: 'danger',
  })
  if (!ok) return
  try {
    await store.deleteAlert(id)
    toast.success(t('alert_deleted_msg'))
  } catch {
    toast.error(t('alert_delete_error_msg'))
  }
}

function onAlertCreated() {
  toast.success(t('alert_created_msg'))
  store.fetchStats()
}

function onViewInventoryItem(_sourceId: string | null) {
  navigateTo('/inventory')
}

function onCreateOrderFromAlert(_sourceId: string | null) {
  navigateTo('/inventory')
}

// WS is managed globally by the layout — only fetch data here
onMounted(async () => {
  await Promise.all([store.fetchStats(), store.fetchAlerts()])
})
</script>

<style scoped>
.alerts-page {
  display: flex;
  flex-direction: column;
  gap: var(--spacing-lg);
  padding: var(--spacing-lg);
}

/* Header */
.page-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--spacing-md);
  flex-wrap: wrap;
}
.page-header__actions { display: flex; align-items: center; gap: var(--spacing-md); flex-wrap: wrap; }
.page-title { font-size: var(--font-xl); font-weight: 700; color: var(--color-text); margin: 0; }
.page-subtitle { font-size: var(--font-sm); color: var(--color-text-muted); margin: 4px 0 0; }

/* Stats badges */
.stats-badges { display: flex; gap: var(--spacing-sm); align-items: center; }
.badge {
  padding: 3px 10px;
  border-radius: 9999px;
  font-size: var(--font-xs);
  font-weight: 600;
}
.badge--critical { background: #fee2e2; color: #991b1b; }
.badge--warning  { background: #fef9c3; color: #854d0e; }
.badge--mention  { background: var(--color-primary-soft, rgba(99,102,241,.12)); color: var(--color-primary); }

/* Tabs */
.alert-tabs {
  display: flex;
  align-items: center;
  gap: var(--spacing-xs);
  border-bottom: 1px solid var(--color-border);
  padding-bottom: 0;
  flex-wrap: nowrap;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  scrollbar-width: none;
}
.alert-tabs::-webkit-scrollbar { display: none; }
.tab-btn {
  padding: 8px 14px;
  border: none;
  background: none;
  font-size: var(--font-sm);
  font-weight: 500;
  color: var(--color-text-muted);
  cursor: pointer;
  border-bottom: 2px solid transparent;
  transition: color 0.15s, border-color 0.15s;
  display: flex;
  align-items: center;
  gap: 6px;
  white-space: nowrap;
}
.tab-btn:hover { color: var(--color-text); }
.tab-btn--active { color: var(--color-primary); border-bottom-color: var(--color-primary); }
.tab-count {
  background: var(--color-primary);
  color: #fff;
  font-size: var(--font-xs);
  padding: 1px 6px;
  border-radius: 9999px;
  font-weight: 600;
}
.tab-spacer { flex: 1; }
.filter-select {
  padding: 6px 10px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-bg);
  color: var(--color-text);
  font-size: var(--font-sm);
}

/* List */
.alerts-list {
  display: flex;
  flex-direction: column;
  gap: var(--spacing-sm);
}
.alert-skeleton {
  height: 110px;
  border-radius: var(--radius-lg);
  background: var(--color-bg-alt);
  animation: pulse 1.5s ease-in-out infinite;
}
@keyframes pulse {
  0%, 100% { opacity: 1; }
  50%       { opacity: 0.5; }
}
.alerts-empty {
  text-align: center;
  padding: var(--spacing-xl) 0;
  color: var(--color-text-muted);
}
.alerts-empty__icon { font-size: 2.5rem; margin-bottom: var(--spacing-sm); }

/* Pagination */
.pagination {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: var(--spacing-md);
}
.page-btn {
  padding: 6px 16px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-bg);
  color: var(--color-text);
  font-size: var(--font-sm);
  cursor: pointer;
}
.page-btn:disabled { opacity: 0.4; cursor: not-allowed; }
.page-info { font-size: var(--font-sm); color: var(--color-text-muted); }

/* Buttons */
.btn { padding: 8px 20px; border-radius: var(--radius-md); font-size: var(--font-sm); font-weight: 500; cursor: pointer; border: none; transition: background 0.15s; }
.btn--primary { background: var(--color-primary); color: #fff; }
.btn--primary:hover { opacity: 0.9; }
</style>
