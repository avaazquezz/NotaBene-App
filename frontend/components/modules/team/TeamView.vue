<script setup lang="ts">
// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — TeamView.vue
// Main team view: header with invite code, member grid with roles/permissions,
// notebook access, kick member, danger zone (leave/disband)
// ─────────────────────────────────────────────────────────────────────────────
import type { TeamMember } from '~/types'
import { useTeamStore } from '~/stores/team'
import { useAuthStore } from '~/stores/auth'

const { t } = useI18n()
const teamStore = useTeamStore()
const auth = useAuthStore()
const router = useRouter()

// ── Invite code copy ──
const copied = ref(false)

function copyCode() {
  if (!teamStore.team?.invite_code) return
  navigator.clipboard.writeText(teamStore.team.invite_code).catch(() => {
    // Fallback
    const input = document.createElement('input')
    input.value = teamStore.team!.invite_code
    document.body.appendChild(input)
    input.select()
    document.execCommand('copy')
    document.body.removeChild(input)
  })
  copied.value = true
  setTimeout(() => (copied.value = false), 2000)
}

// ── Permissions modal ──
const permModalOpen = ref(false)
const permTarget = ref<TeamMember | null>(null)

function openPermModal(member: TeamMember) {
  permTarget.value = member
  permModalOpen.value = true
}

// ── Member notebook ──
const nbOpen = ref(false)
const nbMemberId = ref('')
const nbMemberName = ref('')

function openNotebook(member: TeamMember) {
  nbMemberId.value = member.id
  nbMemberName.value = member.name
  nbOpen.value = true
}

// ── Kick member ──
async function handleKick(member: TeamMember) {
  if (!confirm(`${t('team_kick_confirm')}: ${member.name}?`)) return
  await teamStore.kickMember(member.id)
}

// ── Leave / Disband ──
const leaving = ref(false)
const disbanding = ref(false)

async function handleLeave() {
  if (!confirm(t('team_leave_confirm'))) return
  leaving.value = true
  try {
    await teamStore.leaveTeam()
  } finally {
    leaving.value = false
  }
}

async function handleDisband() {
  if (!confirm(t('team_disband_confirm'))) return
  disbanding.value = true
  try {
    await teamStore.disbandTeam()
  } finally {
    disbanding.value = false
  }
}

// ── Helpers ──
function getInitials(name: string): string {
  const parts = name.trim().split(/\s+/)
  if (parts.length >= 2) return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
  return name.slice(0, 2).toUpperCase()
}

const ROLE_MAP: Record<string, string> = {
  'Chercheur':  'role_chercheur',
  'Technicien': 'role_technicien',
  'PhD':        'role_phd',
  'Postdoc':    'role_postdoc',
  'PI':         'role_pi',
  'Étudiant':   'role_etudiant',
  'Etudiant':   'role_etudiant',
}

function getRoleLabel(role: string): string {
  const key = ROLE_MAP[role]
  return key ? t(key) : role
}

function getRoleBadge(role: string): string {
  const map: Record<string, string> = {
    PI: 'green', Postdoc: 'purple', PhD: 'blue',
    Chercheur: 'blue', Technicien: 'orange', 'Étudiant': 'yellow', 'Etudiant': 'yellow',
  }
  return map[role] || 'grey'
}

// Can't leave if you're the only member — must disband instead
const canLeave = computed(() => teamStore.memberCount > 1)

// Check if the current user can see another member's notebook
function canViewNotebook(memberId: string): boolean {
  if (teamStore.isCreator) return true
  const grants = teamStore.team?.access_grants || {}
  const myId = auth.user?.id
  if (!myId) return false
  return (grants[myId] || []).includes(memberId)
}

const confirmDeleteOpen = ref(false)
const confirmAction = ref<'leave' | 'disband' | null>(null)

function openConfirm(action: 'leave' | 'disband') {
  confirmAction.value = action
  confirmDeleteOpen.value = true
}
</script>

<template>
  <div class="team-view">
    <!-- Header -->
    <div class="tv-header">
      <div>
        <h1 class="tv-name">{{ teamStore.team?.name }}</h1>
        <div class="tv-meta">
          <span class="tv-members">{{ teamStore.memberCount }} {{ t('team_members_count') }}</span>
          <AppBadge v-if="teamStore.isCreator" variant="green">PI</AppBadge>
        </div>
      </div>
      <div class="tv-actions">
        <!-- Invite code — prominent card -->
        <div class="code-box">
          <div class="code-box-header">
            <svg class="code-box-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/>
              <path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>
            </svg>
            <span class="code-label">{{ t('team_invite_code_label') }}</span>
          </div>
          <div class="code-value-row">
            <code>{{ teamStore.team?.invite_code }}</code>
            <button class="btn btn-sm btn-outline code-copy-btn" @click="copyCode" :class="{ copied }">
              <svg v-if="!copied" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13">
                <rect x="9" y="9" width="13" height="13" rx="2"/>
                <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>
              </svg>
              <span>{{ copied ? '✓ Copied' : t('team_copy_code') }}</span>
            </button>
          </div>
          <p class="code-hint">{{ t('team_invite_hint') }}</p>
        </div>
      </div>
    </div>

    <!-- Member grid -->
    <div class="tv-section">
      <h3 class="tv-section-title">{{ t('team_members_title') }}</h3>
      <div class="tv-grid">
        <div
          v-for="member in teamStore.members"
          :key="member.id"
          class="tv-card"
          :class="{ 'is-self': member.id === auth.user?.id }"
        >
          <div class="tv-card-top">
            <div class="tv-avatar">{{ getInitials(member.name) }}</div>
            <div class="tv-info">
              <div class="tv-member-name">{{ member.name }}</div>
              <div class="tv-member-email">{{ member.email }}</div>
            </div>
            <AppBadge :variant="getRoleBadge(member.role)">
              {{ getRoleLabel(member.role) }}
            </AppBadge>
          </div>

          <div v-if="member.lab" class="tv-lab">
            {{ member.lab }}
          </div>

          <div class="tv-card-actions">
            <button
              v-if="canViewNotebook(member.id) && member.id !== auth.user?.id"
              class="btn btn-sm btn-outline"
              @click="openNotebook(member)"
            >
              📓 {{ t('team_view_notebook') }}
            </button>
            <button
              v-if="teamStore.isCreator"
              class="btn btn-sm btn-outline"
              @click="openPermModal(member)"
            >
              ⚙ {{ t('team_permissions') }}
            </button>
            <button
              v-if="teamStore.isCreator && member.id !== auth.user?.id"
              class="btn btn-sm btn-red"
              @click="handleKick(member)"
            >
              🚫 {{ t('team_kick') }}
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- Danger zone -->
    <div class="tv-section danger-zone">
      <h3 class="tv-section-title danger-title">{{ t('team_danger_zone') }}</h3>
      <div class="danger-actions">
        <button
          v-if="canLeave"
          class="btn btn-red"
          :disabled="leaving"
          @click="openConfirm('leave')"
        >
          {{ leaving ? t('general_loading') : t('team_leave') }}
        </button>
        <button
          v-if="teamStore.isCreator"
          class="btn btn-red"
          :disabled="disbanding"
          @click="openConfirm('disband')"
        >
          {{ disbanding ? t('general_loading') : t('team_disband') }}
        </button>
      </div>
    </div>

    <!-- Confirm dialog -->
    <AppModal
      :open="confirmDeleteOpen"
      :title="t('general_confirm')"
      @close="confirmDeleteOpen = false"
    >
      <p style="margin-bottom: var(--spacing-md, 16px); color: var(--text2);">
        {{ confirmAction === 'leave' ? t('team_leave_confirm') : t('team_disband_confirm') }}
      </p>
      <template #footer>
        <button class="btn btn-outline" @click="confirmDeleteOpen = false">
          {{ t('general_cancel') }}
        </button>
        <button
          class="btn btn-red"
          @click="confirmAction === 'leave' ? handleLeave() : handleDisband(); confirmDeleteOpen = false"
        >
          {{ t('general_yes') }}
        </button>
      </template>
    </AppModal>

    <!-- Permissions modal -->
    <TeamPermissionsModal
      :open="permModalOpen"
      :member="permTarget"
      @close="permModalOpen = false"
    />

    <!-- MemberNotebook modal -->
    <MemberNotebook
      :open="nbOpen"
      :member-id="nbMemberId"
      :member-name="nbMemberName"
      @close="nbOpen = false"
    />
  </div>
</template>

<style scoped>
.team-view {
  display: flex;
  flex-direction: column;
  gap: var(--spacing-lg, 24px);
}

.tv-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--spacing-md, 16px);
}

.tv-name {
  font-size: 22px;
  font-weight: 700;
  color: var(--white);
}

.tv-meta {
  display: flex;
  align-items: center;
  gap: var(--spacing-sm, 8px);
  margin-top: 4px;
}

.tv-members {
  font-size: 13px;
  color: var(--text2);
}

.tv-actions {
  display: flex;
}

.code-box {
  background: linear-gradient(135deg, rgba(0,212,255,.06) 0%, var(--surface2) 100%);
  border: 1px solid rgba(0,212,255,.25);
  border-radius: var(--radius-lg, 12px);
  padding: 16px 18px;
  min-width: 280px;
}

.code-box-header {
  display: flex; align-items: center; gap: 7px;
  margin-bottom: 10px;
}
.code-box-icon { width: 15px; height: 15px; color: var(--cyan); }

.code-label {
  font-size: 11px;
  font-weight: 700;
  color: var(--cyan);
  text-transform: uppercase;
  letter-spacing: 0.08em;
}

.code-value-row {
  display: flex;
  align-items: center;
  gap: var(--spacing-sm, 8px);
}

.code-value-row code {
  font-family: 'SF Mono', 'Fira Code', monospace;
  font-size: 20px;
  letter-spacing: 0.2em;
  color: var(--white);
  background: var(--cyan-dim);
  padding: 5px 14px;
  border-radius: 6px;
  border: 1px solid rgba(0,212,255,.2);
  flex: 1;
  text-align: center;
}

.code-copy-btn {
  display: flex; align-items: center; gap: 5px; white-space: nowrap;
}
.code-copy-btn.copied { border-color: var(--green); color: var(--green); }

.code-hint {
  font-size: 11px;
  color: var(--muted);
  margin: 8px 0 0;
  line-height: 1.5;
}

.tv-section-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--text);
  margin-bottom: var(--spacing-sm, 12px);
}

.tv-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: var(--spacing-sm, 12px);
}

.tv-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg, 12px);
  padding: var(--spacing-md, 16px);
  transition: border-color 0.15s;
}

.tv-card:hover {
  border-color: var(--border2);
}

.tv-card.is-self {
  border-color: var(--cyan-dim);
}

.tv-card-top {
  display: flex;
  align-items: center;
  gap: var(--spacing-sm, 10px);
  margin-bottom: var(--spacing-sm, 8px);
}

.tv-avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--cyan-dim), var(--purple-l));
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  font-weight: 700;
  color: var(--cyan);
  flex-shrink: 0;
}

.tv-info {
  flex: 1;
  min-width: 0;
}

.tv-member-name {
  font-size: 14px;
  font-weight: 600;
  color: var(--text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.tv-member-email {
  font-size: 12px;
  color: var(--muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.tv-lab {
  font-size: 12px;
  color: var(--text2);
  margin-bottom: var(--spacing-sm, 10px);
  padding-left: 50px;
}

.tv-card-actions {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

/* Danger zone */
.danger-zone {
  background: var(--surface);
  border: 1px solid rgba(255, 77, 109, 0.2);
  border-radius: var(--radius-lg, 12px);
  padding: var(--spacing-md, 16px);
}

.danger-title {
  color: var(--red) !important;
}

.danger-actions {
  display: flex;
  gap: var(--spacing-sm, 10px);
  align-items: center;
  flex-wrap: wrap;
}

.danger-note {
  font-size: 12px;
  color: var(--muted);
  margin: 0;
}

@media (max-width: 640px) {
  .tv-header {
    flex-direction: column;
    align-items: stretch;
  }
  .tv-actions { width: 100%; }
  .code-box { min-width: unset; width: 100%; }
  .code-value-row { flex-direction: column; gap: 8px; }
  .code-value-row code { font-size: 18px; letter-spacing: 0.15em; }
  .code-copy-btn { width: 100%; justify-content: center; }
  .tv-grid { grid-template-columns: 1fr; }
  .tv-card-actions { flex-direction: column; }
  .tv-card-actions .btn { width: 100%; justify-content: center; }
  .danger-actions { flex-direction: column; }
  .danger-actions .btn { width: 100%; }
}
</style>
