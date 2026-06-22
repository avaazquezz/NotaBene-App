<script setup lang="ts">
import { useAuthStore } from '~/stores/auth'
import { useAlertsStore } from '~/stores/alerts'

const auth = useAuthStore()
const alertsStore = useAlertsStore()

const sidebarRef = ref<InstanceType<typeof import('~/components/layout/TheSidebar.vue')> | null>(null)

function toggleSidebar() {
  sidebarRef.value?.toggleSidebar?.()
}

function openSidebar() {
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
      <NuxtPage :transition="{ name: 'page', mode: 'out-in' }" />
    </main>
    <TheBottomNav @open-sidebar="openSidebar" />
    <AppToast />
    <AppConfirm />
  </div>
</template>

<style scoped>
/* Layout styles are in main.css */
</style>
