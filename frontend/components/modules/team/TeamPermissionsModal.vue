<script setup lang="ts">
// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — TeamPermissionsModal.vue
// Toggle permissions per module per member
// Only accessible by team creator (PI)
// ─────────────────────────────────────────────────────────────────────────────
import type { TeamMember, MemberPermissions } from '~/types'
import { useTeamStore } from '~/stores/team'

const props = defineProps<{
  open: boolean
  member: TeamMember | null
}>()

const emit = defineEmits<{
  close: []
}>()

const { t } = useI18n()
const teamStore = useTeamStore()

const permissions = ref<MemberPermissions>({
  experiments: true,
  inventory: true,
  animals: true,
  protocols: true,
  alerts: true,
})

watch(
  () => props.member,
  (m) => {
    if (m) {
      permissions.value = { ...m.permissions }
    }
  },
  { immediate: true },
)

const saving = ref(false)

const moduleKeys: { key: keyof MemberPermissions; label: string }[] = [
  { key: 'experiments', label: t('nav_experiments') },
  { key: 'inventory', label: t('nav_inventory') },
  { key: 'animals', label: t('nav_animals') },
  { key: 'protocols', label: t('nav_protocols') },
  { key: 'alerts', label: t('nav_alerts') },
]

async function handleSave() {
  if (!props.member) return
  saving.value = true
  try {
    await teamStore.updatePermissions(props.member.id, permissions.value)
    emit('close')
  } finally {
    saving.value = false
  }
}

function onBackdropClick(e: MouseEvent) {
  if ((e.target as HTMLElement).classList.contains('modal-backdrop')) {
    emit('close')
  }
}
</script>

<template>
  <Teleport to="body">
    <div v-if="open" class="modal-backdrop" @click="onBackdropClick">
      <div class="modal" style="max-width: 440px;">
        <h2>
          {{ t('team_permissions_title') }}
          <span v-if="member" class="perm-member-name">— {{ member.name }}</span>
        </h2>
        <div class="modal-body">
          <p class="perm-desc">{{ t('team_permissions_desc') }}</p>

          <div class="perm-list">
            <div
              v-for="mod in moduleKeys"
              :key="mod.key"
              class="perm-row"
            >
              <span class="perm-module">{{ mod.label }}</span>
              <label class="toggle">
                <input
                  v-model="permissions[mod.key]"
                  type="checkbox"
                />
                <span class="toggle-slider"></span>
              </label>
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-outline" @click="emit('close')">
            {{ t('general_cancel') }}
          </button>
          <button class="btn btn-blue" :disabled="saving" @click="handleSave">
            {{ saving ? t('general_loading') : t('general_save') }}
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
.perm-member-name {
  font-weight: 400;
  font-size: 14px;
  color: var(--text2);
}

.perm-desc {
  font-size: 13px;
  color: var(--text2);
  margin-bottom: var(--spacing-md, 16px);
}

.perm-list {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.perm-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 14px;
  background: var(--surface);
  border-radius: var(--radius-md, 8px);
}

.perm-module {
  font-size: 14px;
  color: var(--text);
}

/* Toggle switch */
.toggle {
  position: relative;
  display: inline-block;
  width: 40px;
  height: 22px;
  cursor: pointer;
}

.toggle input {
  opacity: 0;
  width: 0;
  height: 0;
}

.toggle-slider {
  position: absolute;
  inset: 0;
  background: var(--surface3);
  border-radius: 11px;
  transition: 0.2s;
}

.toggle-slider::before {
  content: '';
  position: absolute;
  width: 16px;
  height: 16px;
  left: 3px;
  bottom: 3px;
  background: var(--text2);
  border-radius: 50%;
  transition: 0.2s;
}

.toggle input:checked + .toggle-slider {
  background: var(--cyan-dim);
}

.toggle input:checked + .toggle-slider::before {
  background: var(--cyan);
  transform: translateX(18px);
}
</style>
