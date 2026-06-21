<script setup lang="ts">
// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — default.vue
// TheSidebar (left 240px) + TheTopbar (top 64px) + <NuxtPage />
// Mobile: sidebar collapses, hamburger toggle
// ─────────────────────────────────────────────────────────────────────────────

const sidebarRef = ref<InstanceType<typeof import('~/components/layout/TheSidebar.vue')> | null>(null)

function toggleSidebar() {
  sidebarRef.value?.toggleSidebar?.()
}
</script>

<template>
  <div class="app-shell">
    <TheTopbar @toggle-sidebar="toggleSidebar" />
    <TheSidebar ref="sidebarRef" />
    <main class="main">
      <NuxtPage />
    </main>
    <AppToast />
    <AppConfirm />
  </div>
</template>

<style scoped>
/* Layout styles are in main.css */
</style>
