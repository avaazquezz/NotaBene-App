<!--
  ─────────────────────────────────────────────────────────────────────────────
  NotaBene — Admin System Health
  Service cards, alert engine, websocket, storage breakdown, sentry errors
  ─────────────────────────────────────────────────────────────────────────────
-->
<script setup lang="ts">
import { useAdminStore } from '~/stores/admin'

definePageMeta({ middleware: ['auth', 'admin'], layout: 'admin' })

const store = useAdminStore()
const triggering = ref(false)

async function triggerAlertEngine() {
  triggering.value = true
  try {
    await store.triggerAlertEngine()
    await store.fetchSystemHealth()
  } catch { /* handled */ } finally {
    triggering.value = false
  }
}

onMounted(() => {
  store.fetchSystemHealth()
})
</script>

<template>
  <div class="admin-page">
    <div class="page-header">
      <div>
        <h1 class="page-title">Santé du système</h1>
        <p class="page-subtitle">Surveillance des services et de l'infrastructure</p>
      </div>
    </div>

    <AdminSystemHealth
      :health="store.systemHealth"
      :loading="store.loading"
      @triggerAlertEngine="triggerAlertEngine"
    />
  </div>
</template>

<style scoped>
.admin-page { display: flex; flex-direction: column; gap: 24px; }
</style>
