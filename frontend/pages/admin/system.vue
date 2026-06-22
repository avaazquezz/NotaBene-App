<!--
  ─────────────────────────────────────────────────────────────────────────────
  NotaBene — Admin System Health
  Service cards, alert engine, websocket, storage breakdown, sentry errors
  ─────────────────────────────────────────────────────────────────────────────
-->
<script setup lang="ts">
import { useAdminStore } from '~/stores/admin'

definePageMeta({ middleware: ['admin'], layout: 'admin' })

const store = useAdminStore()
const { t } = useI18n()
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
        <h1 class="page-title">{{ t('admin_system_title') }}</h1>
        <p class="page-subtitle">{{ t('admin_system_subtitle') }}</p>
      </div>
    </div>

    <AdminSystemHealth
      :health="store.systemHealth"
      :storage-breakdown="store.storageBreakdown"
      :loading="store.loading"
      :triggering="triggering"
      @triggerAlertEngine="triggerAlertEngine"
    />
  </div>
</template>

<style scoped>
.admin-page { display: flex; flex-direction: column; gap: 24px; }
</style>
