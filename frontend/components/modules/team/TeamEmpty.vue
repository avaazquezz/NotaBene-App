<script setup lang="ts">
// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — TeamEmpty.vue
// Empty state shown when user has no team
// Two modes: "Créer une équipe" form + "Rejoindre avec un code" input
// ─────────────────────────────────────────────────────────────────────────────
import { useTeamStore } from '~/stores/team'

const { t } = useI18n()
const teamStore = useTeamStore()
const toast = useToast()

const activeMode = ref<'create' | 'join'>('create')

// Create team form
const teamName = ref('')
const createError = ref('')
const creating = ref(false)

async function handleCreate() {
  createError.value = ''
  if (!teamName.value.trim()) {
    createError.value = t('team_error_name_required')
    return
  }
  creating.value = true
  try {
    await teamStore.createTeam(teamName.value.trim())
    toast.success(t('team_created'))
  } catch (err: any) {
    createError.value = err?.data?.detail || t('general_error')
  } finally {
    creating.value = false
  }
}

// Join team form
const inviteCode = ref('')
const joinError = ref('')
const joining = ref(false)

async function handleJoin() {
  joinError.value = ''
  if (!inviteCode.value.trim()) {
    joinError.value = t('team_error_code_required')
    return
  }
  joining.value = true
  try {
    await teamStore.joinTeam(inviteCode.value.trim())
    toast.success(t('team_joined'))
  } catch (err: any) {
    joinError.value = err?.data?.detail || t('team_error_invalid_code')
  } finally {
    joining.value = false
  }
}
</script>

<template>
  <div class="team-empty">
    <!-- Large icon -->
    <div class="team-empty-icon">
      <svg viewBox="0 0 48 48" fill="none" stroke="var(--cyan)" stroke-width="1.5" opacity="0.3">
        <path d="M34 42v-4a8 8 0 0 0-8-8H10a8 8 0 0 0-8 8v4" />
        <circle cx="18" cy="14" r="8" />
        <path d="M46 42v-4a8 8 0 0 0-6-7.74" />
        <path d="M32 6.26a8 8 0 0 1 0 15.48" />
      </svg>
    </div>

    <h2 class="team-empty-title">{{ t('team_empty_title') }}</h2>
    <p class="team-empty-sub">{{ t('team_empty_subtitle') }}</p>

    <!-- Mode toggle -->
    <div class="team-empty-tabs">
      <button
        class="team-tab"
        :class="{ active: activeMode === 'create' }"
        @click="activeMode = 'create'"
      >
        {{ t('team_create_btn') }}
      </button>
      <button
        class="team-tab"
        :class="{ active: activeMode === 'join' }"
        @click="activeMode = 'join'"
      >
        {{ t('team_join_btn') }}
      </button>
    </div>

    <!-- Create form -->
    <div v-if="activeMode === 'create'" class="team-empty-form">
      <div class="form-group">
        <label>{{ t('team_name_label') }}</label>
        <input
          v-model="teamName"
          type="text"
          :placeholder="t('team_name_placeholder')"
          @keyup.enter="handleCreate"
        />
      </div>
      <button class="btn btn-blue" :disabled="creating" @click="handleCreate">
        {{ creating ? t('general_loading') : t('team_create_btn') }}
      </button>
      <div v-if="createError" class="form-error">{{ createError }}</div>
    </div>

    <!-- Join form -->
    <div v-if="activeMode === 'join'" class="team-empty-form">
      <div class="form-group">
        <label>{{ t('team_invite_code_label') }}</label>
        <input
          v-model="inviteCode"
          type="text"
          :placeholder="t('team_invite_code_placeholder')"
          class="code-input"
          maxlength="6"
          @keyup.enter="handleJoin"
          @input="inviteCode = inviteCode.toUpperCase()"
        />
      </div>
      <button class="btn btn-blue" :disabled="joining" @click="handleJoin">
        {{ joining ? t('general_loading') : t('team_join_btn') }}
      </button>
      <div v-if="joinError" class="form-error">{{ joinError }}</div>
    </div>
  </div>
</template>

<style scoped>
.team-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: var(--spacing-lg, 32px) var(--spacing-md, 20px);
  text-align: center;
}

.team-empty-icon {
  margin-bottom: var(--spacing-md, 16px);
}

.team-empty-title {
  font-size: 20px;
  font-weight: 700;
  color: var(--white);
  margin-bottom: var(--spacing-sm, 8px);
}

.team-empty-sub {
  font-size: 14px;
  color: var(--text2);
  margin-bottom: var(--spacing-lg, 24px);
}

.team-empty-tabs {
  display: flex;
  gap: var(--spacing-sm, 8px);
  margin-bottom: var(--spacing-lg, 24px);
  background: var(--surface2);
  border-radius: var(--radius-md, 8px);
  padding: 3px;
}

.team-tab {
  padding: 8px 20px;
  border-radius: 6px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  border: none;
  background: transparent;
  color: var(--text2);
  transition: 0.15s;
}

.team-tab.active {
  background: var(--surface3);
  color: var(--cyan);
}

.team-empty-form {
  width: 100%;
  max-width: 360px;
  display: flex;
  flex-direction: column;
  gap: var(--spacing-sm, 12px);
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 6px;
  text-align: left;
}

.form-group label {
  font-size: 12px;
  font-weight: 600;
  color: var(--text2);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.form-group input {
  padding: 10px 14px;
  border-radius: var(--radius-md, 8px);
  border: 1px solid var(--border2);
  background: var(--surface);
  color: var(--text);
  font-size: 14px;
  outline: none;
  transition: border-color 0.15s;
}

.form-group input:focus {
  border-color: var(--cyan);
}

.form-group input::placeholder {
  color: var(--muted);
}

.code-input {
  font-family: 'SF Mono', 'Fira Code', monospace;
  letter-spacing: 0.2em;
  text-transform: uppercase;
  font-size: 18px !important;
}

.form-error {
  font-size: 12px;
  color: var(--red);
  text-align: left;
}
</style>
