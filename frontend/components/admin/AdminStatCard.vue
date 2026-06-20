<!--
  ─────────────────────────────────────────────────────────────────────────────
  NotaBene — AdminStatCard.vue
  Reusable KPI card for admin dashboard.
  Props: icon, label, value, sub, variant (color tint)
  ─────────────────────────────────────────────────────────────────────────────
-->
<script setup lang="ts">
defineProps<{
  icon: string
  label: string
  value: number | string
  sub?: string
  variant?: 'blue' | 'green' | 'orange' | 'purple' | 'red'
}>()
</script>

<template>
  <div class="admin-stat-card" :class="`admin-stat--${variant || 'blue'}`">
    <div class="admin-stat-icon">
      <!-- Users -->
      <svg v-if="icon === 'users'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" />
        <path d="M23 21v-2a4 4 0 0 0-3-3.87" /><path d="M16 3.13a4 4 0 0 1 0 7.75" />
      </svg>
      <!-- Teams -->
      <svg v-else-if="icon === 'teams'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <path d="M12 2L2 7l10 5 10-5-10-5z" /><path d="M2 17l10 5 10-5" /><path d="M2 12l10 5 10-5" />
      </svg>
      <!-- Storage -->
      <svg v-else-if="icon === 'storage'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <ellipse cx="12" cy="5" rx="9" ry="3" /><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3" />
        <path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5" />
      </svg>
      <!-- Sessions -->
      <svg v-else-if="icon === 'sessions'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4" /><polyline points="10 17 15 12 10 7" />
        <line x1="15" y1="12" x2="3" y2="12" />
      </svg>
      <!-- Experiments -->
      <svg v-else-if="icon === 'experiments'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <path d="M9 3H5a2 2 0 0 0-2 2v4m6-6h10a2 2 0 0 1 2 2v4M9 3v18m0 0h10a2 2 0 0 0 2-2V9M9 21H5a2 2 0 0 1-2-2V9m0 0h18" />
      </svg>
      <!-- Alerts -->
      <svg v-else-if="icon === 'alerts'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" /><path d="M13.73 21a2 2 0 0 1-3.46 0" />
      </svg>
      <!-- Default -->
      <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <circle cx="12" cy="12" r="10" /><line x1="12" y1="8" x2="12" y2="16" />
        <line x1="8" y1="12" x2="16" y2="12" />
      </svg>
    </div>
    <div class="admin-stat-body">
      <span class="admin-stat-label">{{ label }}</span>
      <span class="admin-stat-value">{{ value }}</span>
      <span v-if="sub" class="admin-stat-sub">{{ sub }}</span>
    </div>
  </div>
</template>

<style scoped>
.admin-stat-card {
  background: var(--surface);
  border-radius: 14px;
  padding: 20px;
  border: 1px solid var(--border);
  display: flex;
  gap: 16px;
  align-items: flex-start;
  transition: 0.2s;
}
.admin-stat-card:hover {
  border-color: var(--border2);
  box-shadow: 0 4px 20px rgba(255, 171, 64, 0.08);
}
.admin-stat-icon {
  width: 44px; height: 44px;
  border-radius: 10px;
  display: flex; align-items: center; justify-content: center;
  flex-shrink: 0;
}
.admin-stat-icon svg { width: 22px; height: 22px; }

.admin-stat--blue  .admin-stat-icon { background: var(--blue-l); color: var(--cyan); }
.admin-stat--green .admin-stat-icon { background: var(--green-l); color: var(--green); }
.admin-stat--orange .admin-stat-icon { background: var(--orange-l); color: var(--orange); }
.admin-stat--purple .admin-stat-icon { background: var(--purple-l); color: var(--purple); }
.admin-stat--red .admin-stat-icon { background: var(--red-l); color: var(--red); }

.admin-stat-body { display: flex; flex-direction: column; gap: 2px; }
.admin-stat-label {
  font-size: 11px; color: var(--muted); font-weight: 700;
  text-transform: uppercase; letter-spacing: .6px;
}
.admin-stat-value { font-size: 26px; font-weight: 800; color: #fff; line-height: 1.1; }
.admin-stat-sub { font-size: 12px; color: var(--muted); margin-top: 2px; }
</style>
