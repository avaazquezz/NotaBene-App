<script setup lang="ts">
import { useAuthStore } from '~/stores/auth'
import { useAlertsStore } from '~/stores/alerts'

const auth = useAuthStore()
const alertsStore = useAlertsStore()

const sidebarRef = ref<InstanceType<typeof import('~/components/layout/TheSidebar.vue')> | null>(null)

function toggleSidebar() {
  sidebarRef.value?.toggleSidebar?.()
}

// ── Global alerts WS — always connected while logged in with a team ──
onMounted(() => {
  watchEffect(() => {
    if (auth.user?.team_id) alertsStore.connectWs()
  })
})

onUnmounted(() => alertsStore.disconnectWs())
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
