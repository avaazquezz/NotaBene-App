<script setup lang="ts">
// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — AppEmptyState.vue
// Empty state with SVG icon and message
// ─────────────────────────────────────────────────────────────────────────────

const props = withDefaults(defineProps<{
  message: string
  icon?: 'experiments' | 'inventory' | 'animals' | 'alerts' | 'team' | 'default'
  description?: string
}>(), {
  icon: 'default',
})
</script>

<template>
  <div class="empty">
    <!-- Experiments icon -->
    <svg v-if="icon === 'experiments'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
      <path d="M9 3H5a2 2 0 0 0-2 2v4m6-6h10a2 2 0 0 1 2 2v4M9 3v18m0 0h10a2 2 0 0 0 2-2V9M9 21H5a2 2 0 0 1-2-2V9m0 0h18" />
    </svg>
    <!-- Inventory icon -->
    <svg v-else-if="icon === 'inventory'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
      <path d="M20 7H4a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2z" /><path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16" />
    </svg>
    <!-- Animals icon -->
    <svg v-else-if="icon === 'animals'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
      <circle cx="12" cy="12" r="10" /><path d="M12 8v4l3 3" />
    </svg>
    <!-- Alerts icon -->
    <svg v-else-if="icon === 'alerts'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
      <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" /><path d="M13.73 21a2 2 0 0 1-3.46 0" />
    </svg>
    <!-- Team icon -->
    <svg v-else-if="icon === 'team'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
      <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" /><path d="M23 21v-2a4 4 0 0 0-3-3.87" /><path d="M16 3.13a4 4 0 0 1 0 7.75" />
    </svg>
    <!-- Default empty icon -->
    <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
      <rect x="3" y="3" width="18" height="18" rx="2" />
      <line x1="9" y1="9" x2="15" y2="15" /><line x1="15" y1="9" x2="9" y2="15" />
    </svg>
    <h3>{{ message }}</h3>
    <p v-if="description">{{ description }}</p>
  </div>
</template>

<style scoped>
/* Empty state styles in main.css */
</style>
