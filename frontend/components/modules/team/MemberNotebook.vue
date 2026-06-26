<script setup lang="ts">
// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — MemberNotebook.vue
// View another member's notebook (experiments + animals)
// Requires access_grant or PI status
// ─────────────────────────────────────────────────────────────────────────────
import { useTeamStore } from '~/stores/team'

const props = defineProps<{
  open: boolean
  memberId: string
  memberName: string
}>()

const emit = defineEmits<{
  close: []
}>()

const { t } = useI18n()
const teamStore = useTeamStore()

const loading = ref(false)
const experiments = ref<any[]>([])
const animals = ref<any[]>([])
const error = ref('')

async function loadNotebook() {
  if (!props.memberId || !props.open) return
  loading.value = true
  error.value = ''
  try {
    const data = await teamStore.fetchMemberNotebook(props.memberId)
    experiments.value = data.experiments || []
    animals.value = data.animals || []
  } catch (err: any) {
    error.value = err?.data?.detail || t('general_error')
  } finally {
    loading.value = false
  }
}

watch(
  () => props.open,
  (val) => {
    if (val) {
      experiments.value = []
      animals.value = []
      loadNotebook()
    }
  },
)

function onBackdropClick(e: MouseEvent) {
  if ((e.target as HTMLElement).classList.contains('modal-backdrop')) {
    emit('close')
  }
}

function getStatusBadge(status: string): string {
  const map: Record<string, string> = {
    Planifiée: 'grey',
    'En cours': 'blue',
    Terminée: 'green',
    Suspendue: 'orange',
  }
  return map[status] || 'grey'
}

function getStatusLabel(status: string): string {
  const m: Record<string, string> = {
    'Planifiée': t('status_planned'),
    'En cours':  t('status_in_progress'),
    'Terminée':  t('status_completed'),
    'Suspendue': t('status_suspended'),
  }
  return m[status] ?? status
}

function getSpeciesLabel(s: string): string {
  const m: Record<string, string> = {
    'Souris':    t('anim_sp_souris'),
    'Rat':       t('anim_sp_rat'),
    'Zebrafish': t('anim_sp_zebrafish'),
    'Lapin':     t('anim_sp_lapin'),
    'Cobaye':    t('anim_sp_cobaye'),
    'Autre':     t('anim_sp_other'),
  }
  return m[s] ?? s
}

function getSexLabel(s: string): string {
  const m: Record<string, string> = {
    'Mâle':    t('anim_sex_male'),
    'Femelle': t('anim_sex_female'),
    'Inconnu': t('anim_sex_unknown'),
  }
  return m[s] ?? s
}

function getAnimalStatusLabel(status: string): string {
  const m: Record<string, string> = {
    'Vivant':     t('anim_st_alive'),
    'Euthanasié': t('anim_st_euthanised'),
    'Décédé':     t('anim_st_dead'),
    'Transféré':  t('anim_st_transferred'),
    'Perdu':      t('anim_st_lost'),
    'Exclu':      t('anim_st_excluded'),
    'Actif':      t('anim_st_active'),
    'Archivé':    t('anim_st_archived'),
  }
  return m[status] ?? status
}
</script>

<template>
  <Teleport to="body">
    <div v-if="open" class="modal-backdrop" @click="onBackdropClick">
      <div class="modal" style="max-width: 720px;">
        <h2>
          📓 {{ t('team_notebook_title') }}
          <span class="nb-member-name">— {{ memberName }}</span>
        </h2>
        <div class="modal-body">
          <div v-if="loading" class="nb-loading">{{ t('general_loading') }}</div>
          <div v-else-if="error" class="nb-error">{{ error }}</div>
          <template v-else>
            <!-- Experiments -->
            <h3 class="nb-section-title">🔬 {{ t('nav_experiments') }}</h3>
            <div v-if="!experiments.length" class="nb-empty">
              {{ t('nb_no_experiments') }}
            </div>
            <div v-else class="nb-grid">
              <div
                v-for="exp in experiments"
                :key="exp.id"
                class="nb-card"
              >
                <div class="nb-card-title">{{ exp.title }}</div>
                <div class="nb-card-meta">
                  <span :class="['badge', `badge-${getStatusBadge(exp.status)}`]">
                    {{ getStatusLabel(exp.status) }}
                  </span>
                  <span v-if="exp.type" class="nb-type">{{ exp.type }}</span>
                </div>
              </div>
            </div>

            <!-- Animals -->
            <h3 class="nb-section-title">🐭 {{ t('nav_animals') }}</h3>
            <div v-if="!animals.length" class="nb-empty">
              {{ t('nb_no_animals') }}
            </div>
            <div v-else class="nb-grid">
              <div
                v-for="a in animals"
                :key="a.id"
                class="nb-card"
              >
                <div class="nb-card-title">
                  {{ a.animal_id || a.tmp_id || '—' }}
                </div>
                <div class="nb-card-meta">
                  <span v-if="a.species" class="nb-type">{{ getSpeciesLabel(a.species) }}</span>
                  <span v-if="a.sex" class="nb-type">{{ getSexLabel(a.sex) }}</span>
                  <span v-if="a.genotype" class="nb-type nb-geno">{{ a.genotype }}</span>
                  <span :class="['badge', a.status === 'Actif' ? 'badge-green' : 'badge-grey']">
                    {{ getAnimalStatusLabel(a.status) }}
                  </span>
                </div>
              </div>
            </div>
          </template>
        </div>
        <div class="modal-footer">
          <button class="btn btn-outline" @click="emit('close')">
            {{ t('general_close') }}
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
.nb-member-name {
  font-weight: 400;
  font-size: 14px;
  color: var(--text2);
}

.nb-loading,
.nb-error {
  text-align: center;
  padding: var(--spacing-lg, 24px);
  font-size: 14px;
  color: var(--text2);
}

.nb-error {
  color: var(--red);
}

.nb-section-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--text);
  margin-bottom: var(--spacing-sm, 12px);
  margin-top: var(--spacing-md, 16px);
}

.nb-section-title:first-child {
  margin-top: 0;
}

.nb-empty {
  text-align: center;
  font-size: 13px;
  color: var(--text2);
  padding: var(--spacing-md, 16px);
}

.nb-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--spacing-sm, 8px);
}

.nb-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md, 8px);
  padding: 10px 14px;
}

.nb-card-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--text);
  margin-bottom: 6px;
}

.nb-card-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  align-items: center;
}

.nb-type {
  font-size: 11px;
  color: var(--text2);
  background: var(--surface2);
  padding: 2px 8px;
  border-radius: 4px;
}

.nb-geno {
  font-family: 'SF Mono', 'Fira Code', monospace;
  color: var(--cyan);
  background: var(--cyan-dim);
}
</style>
