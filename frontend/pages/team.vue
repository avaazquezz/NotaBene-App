<script setup lang="ts">
// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — Team Page
// Shows TeamEmpty (no team) or TeamView (has team)
// Fetches team data on mount
// ─────────────────────────────────────────────────────────────────────────────
import { useTeamStore } from '~/stores/team'
import { useAuthStore } from '~/stores/auth'

const { t } = useI18n()
const teamStore = useTeamStore()
const auth = useAuthStore()

useHead({ title: () => `${t('nav_team')} — NotaBene` })

const loading = ref(true)

onMounted(async () => {
  if (auth.user?.team_id) {
    await teamStore.fetchMyTeam()
  }
  loading.value = false
})

const hasTeam = computed(() => !!teamStore.team)
</script>

<template>
  <div class="page">
    <div class="page-header">
      <div>
        <div class="page-title">{{ t('nav_team') }}</div>
        <div class="page-subtitle">
          {{ hasTeam ? teamStore.team?.name : t('team_page_subtitle') }}
        </div>
      </div>
    </div>

    <!-- Loading -->
    <div v-if="loading" class="page-loading">
      <div class="spinner" />
      <span>{{ t('general_loading') }}</span>
    </div>

    <!-- Empty state -->
    <TeamEmpty v-else-if="!hasTeam" />

    <!-- Team view -->
    <TeamView v-else />
  </div>
</template>

<style scoped>
.page-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--spacing-sm, 12px);
  padding: var(--spacing-xl, 48px);
  color: var(--text2);
  font-size: 14px;
}

.spinner {
  width: 32px;
  height: 32px;
  border: 3px solid var(--border);
  border-top-color: var(--cyan);
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}
</style>
