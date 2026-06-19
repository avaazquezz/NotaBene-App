<script setup lang="ts">
// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — AppBadge.vue
// Badge with color variants matching prototype badge system
// ─────────────────────────────────────────────────────────────────────────────

const props = withDefaults(defineProps<{
  variant?: 'green' | 'blue' | 'orange' | 'red' | 'purple' | 'yellow' | 'grey'
}>(), {
  variant: 'grey',
})

const badgeClass = computed(() => `badge badge-${props.variant}`)
</script>

<template>
  <span :class="badgeClass">
    <slot />
  </span>
</template>

<style scoped>
/* Badge styles in main.css */
</style>
