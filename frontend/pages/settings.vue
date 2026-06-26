<template>
  <div class="settings-page">
    <!-- Header -->
    <div class="page-header">
      <div>
        <h1 class="page-title">{{ t('settings_title') }}</h1>
        <p class="page-subtitle">{{ t('settings_subtitle') }}</p>
      </div>
    </div>

    <div class="settings-grid">
      <!-- ── Left: Profile ──────────────────────────────────────────────── -->
      <div class="settings-panel">
        <!-- Avatar + name display -->
        <div class="profile-avatar-row">
          <div class="avatar">{{ initials }}</div>
          <div class="avatar-info">
            <span class="avatar-name">{{ auth.user?.name || '—' }}</span>
            <span class="avatar-email">{{ auth.user?.email }}</span>
          </div>
        </div>

        <h3 class="panel-title">👤 {{ t('settings_profile') }}</h3>

        <div class="form-group">
          <label class="form-label">{{ t('auth_name') }}</label>
          <input
            v-model="form.name"
            type="text"
            class="form-input"
            :placeholder="t('auth_name_placeholder')"
          />
        </div>

        <div class="form-group">
          <label class="form-label">{{ t('auth_email') }}</label>
          <input
            :value="auth.user?.email"
            type="email"
            class="form-input form-input--disabled"
            disabled
            tabindex="-1"
          />
          <span class="form-hint">{{ t('settings_email_readonly') }}</span>
        </div>

        <div class="form-group">
          <label class="form-label">{{ t('auth_role') }}</label>
          <select v-model="form.role" class="form-input form-select">
            <option v-for="opt in roleOptions" :key="opt.value" :value="opt.value">
              {{ opt.label }}
            </option>
          </select>
        </div>

        <div class="form-group">
          <label class="form-label">{{ t('auth_lab') }}</label>
          <input
            v-model="form.lab"
            type="text"
            class="form-input"
            :placeholder="t('auth_lab_placeholder')"
          />
        </div>

        <!-- Dirty indicator -->
        <p v-if="isDirty" class="dirty-hint">{{ t('settings_unsaved') }}</p>

        <div class="form-actions">
          <button
            class="btn btn--primary"
            :disabled="saving || !isDirty"
            @click="handleSave"
          >
            <svg v-if="saving" class="spinner-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
              <path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83"/>
            </svg>
            {{ saving ? t('saving') : t('settings_save') }}
          </button>
          <button
            v-if="isDirty"
            class="btn btn--ghost"
            :disabled="saving"
            @click="resetForm"
          >
            {{ t('cancel') }}
          </button>
        </div>

      </div>

      <!-- ── Password change ───────────────────────────────────────────── -->
      <div class="settings-panel">
        <h3 class="panel-title">🔒 {{ t('settings_password') }}</h3>

        <div class="form-group">
          <label class="form-label">{{ t('settings_current_password') }}</label>
          <input v-model="pwForm.current" type="password" class="form-input" autocomplete="current-password" />
        </div>
        <div class="form-group">
          <label class="form-label">{{ t('settings_new_password') }}</label>
          <input v-model="pwForm.newPw" type="password" class="form-input" autocomplete="new-password" />
        </div>
        <div class="form-group">
          <label class="form-label">{{ t('settings_confirm_password') }}</label>
          <input v-model="pwForm.confirm" type="password" class="form-input" autocomplete="new-password" />
          <span v-if="pwMismatch" class="form-hint" style="color:var(--red)">{{ t('settings_password_mismatch') }}</span>
        </div>

        <div class="form-actions">
          <button
            class="btn btn--primary"
            :disabled="savingPw || !pwForm.current || !pwForm.newPw || pwMismatch"
            @click="handleChangePassword"
          >
            <svg v-if="savingPw" class="spinner-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
              <path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83"/>
            </svg>
            {{ savingPw ? t('saving') : t('settings_change_password') }}
          </button>
        </div>
      </div>

      <!-- ── Right: Language + Account info ────────────────────────────── -->
      <div class="settings-right">
        <!-- Language -->
        <div class="settings-panel">
          <h3 class="panel-title">🌐 {{ t('language') }}</h3>

          <div class="lang-options">
            <button
              class="lang-btn"
              :class="{ 'lang-btn--active': currentLang === 'fr' }"
              @click="setLang('fr')"
            >
              <span class="lang-flag">🇫🇷</span>
              <div class="lang-info">
                <span class="lang-name">Français</span>
                <span class="lang-sub">Interface en français</span>
              </div>
              <div v-if="currentLang === 'fr'" class="lang-check">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="14" height="14">
                  <path d="M20 6L9 17l-5-5"/>
                </svg>
              </div>
            </button>

            <button
              class="lang-btn"
              :class="{ 'lang-btn--active': currentLang === 'en' }"
              @click="setLang('en')"
            >
              <span class="lang-flag">🇬🇧</span>
              <div class="lang-info">
                <span class="lang-name">English</span>
                <span class="lang-sub">Interface in English</span>
              </div>
              <div v-if="currentLang === 'en'" class="lang-check">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="14" height="14">
                  <path d="M20 6L9 17l-5-5"/>
                </svg>
              </div>
            </button>

            <button
              class="lang-btn"
              :class="{ 'lang-btn--active': currentLang === 'es' }"
              @click="setLang('es')"
            >
              <span class="lang-flag">🇪🇸</span>
              <div class="lang-info">
                <span class="lang-name">Español</span>
                <span class="lang-sub">Interfaz en español</span>
              </div>
              <div v-if="currentLang === 'es'" class="lang-check">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="14" height="14">
                  <path d="M20 6L9 17l-5-5"/>
                </svg>
              </div>
            </button>
          </div>
        </div>

        <!-- Account info card -->
        <div class="settings-panel settings-panel--info">
          <h3 class="panel-title">ℹ️ {{ t('settings_account') }}</h3>
          <dl class="info-list">
            <div class="info-row">
              <dt>{{ t('settings_member_since') }}</dt>
              <dd>{{ memberSince }}</dd>
            </div>
            <div class="info-row">
              <dt>{{ t('settings_team') }}</dt>
              <dd>{{ teamName }}</dd>
            </div>
            <div class="info-row">
              <dt>{{ t('settings_role_account') }}</dt>
              <dd>
                <span v-if="auth.user?.is_admin" class="badge badge--admin">Admin</span>
                <span v-else class="badge badge--member">{{ t('settings_role_member') }}</span>
              </dd>
            </div>
          </dl>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useAuthStore } from '~/stores/auth'

definePageMeta({})

const { t, locale, setLocale } = useI18n()
const auth = useAuthStore()

useHead({ title: () => `${t('settings_title')} — NotaBene` })

// ── Profile form ──────────────────────────────────────────────────────────────

const form = reactive({
  name: auth.user?.name ?? '',
  role: auth.user?.role ?? 'Chercheur',
  lab:  auth.user?.lab  ?? '',
})

const roleOptions = [
  { value: 'Chercheur',   label: t('role_chercheur') },
  { value: 'Technicien',  label: t('role_technicien') },
  { value: 'PhD',         label: t('role_phd') },
  { value: 'Postdoc',     label: t('role_postdoc') },
  { value: 'PI',          label: t('role_pi') },
  { value: 'Étudiant',    label: t('role_etudiant') },
]

const isDirty = computed(() =>
  form.name !== (auth.user?.name ?? '') ||
  form.role !== (auth.user?.role ?? 'Chercheur') ||
  form.lab  !== (auth.user?.lab  ?? '')
)

const initials = computed(() => {
  const n = auth.user?.name ?? ''
  return n.split(' ').slice(0, 2).map(w => w[0]).join('').toUpperCase() || '?'
})

const saving = ref(false)
const toast  = useToast()

async function handleSave() {
  saving.value = true
  try {
    await auth.updateProfile({
      name: form.name.trim(),
      role: form.role,
      lab:  form.lab.trim(),
    })
    toast.success(t('settings_saved'))
  } catch (err: any) {
    toast.error(err?.data?.detail ?? t('error_generic'))
  } finally {
    saving.value = false
  }
}

function resetForm() {
  form.name = auth.user?.name ?? ''
  form.role = auth.user?.role ?? 'Chercheur'
  form.lab  = auth.user?.lab  ?? ''
}

// ── Password change ───────────────────────────────────────────────────────────

const pwForm = reactive({ current: '', newPw: '', confirm: '' })
const savingPw = ref(false)
const pwMismatch = computed(() => !!pwForm.confirm && pwForm.newPw !== pwForm.confirm)

async function handleChangePassword() {
  if (pwMismatch.value || !pwForm.current || !pwForm.newPw) return
  savingPw.value = true
  try {
    await auth.changePassword(pwForm.current, pwForm.newPw)
    toast.success(t('settings_password_changed'))
    pwForm.current = ''
    pwForm.newPw = ''
    pwForm.confirm = ''
  } catch (err: any) {
    toast.error(err?.data?.detail ?? t('error_generic'))
  } finally {
    savingPw.value = false
  }
}

// ── Language ──────────────────────────────────────────────────────────────────

const currentLang = ref<'fr' | 'en' | 'es'>('fr')

onMounted(() => {
  const stored = localStorage.getItem('notabene_lang') as 'fr' | 'en' | 'es' | null
  if (stored === 'fr' || stored === 'en' || stored === 'es') currentLang.value = stored
  else currentLang.value = locale.value as 'fr' | 'en' | 'es'
})

async function setLang(lang: 'fr' | 'en' | 'es') {
  currentLang.value = lang
  await setLocale(lang)
  localStorage.setItem('notabene_lang', lang)
}

// ── Account info ──────────────────────────────────────────────────────────────

import { useTeamStore } from '~/stores/team'
const teamStore = useTeamStore()

const teamName = computed(() => teamStore.team?.name ?? '—')

const memberSince = computed(() => {
  const u = auth.user as any
  if (!u?.created_at) return '—'
  const dtLocale = locale.value === 'fr' ? 'fr-BE' : locale.value === 'es' ? 'es-ES' : 'en-GB'
  return new Intl.DateTimeFormat(dtLocale, {
    month: 'long', year: 'numeric',
  }).format(new Date(u.created_at))
})
</script>

<style scoped>
.settings-page {
  display: flex;
  flex-direction: column;
  gap: var(--spacing-lg);
  padding: var(--spacing-lg);
}

.page-header { margin-bottom: var(--spacing-sm); }
.page-title  { font-size: var(--font-xl); font-weight: 700; color: var(--text); margin: 0; }
.page-subtitle { font-size: var(--font-sm); color: var(--muted); margin: 4px 0 0; }

/* Grid */
.settings-grid {
  display: grid;
  grid-template-columns: 1fr 380px;
  gap: var(--spacing-lg);
  align-items: start;
}
@media (max-width: 900px) { .settings-grid { grid-template-columns: 1fr; } }

.settings-right { display: flex; flex-direction: column; gap: var(--spacing-md); }

/* Panel */
.settings-panel {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: var(--spacing-lg);
  display: flex;
  flex-direction: column;
  gap: var(--spacing-md);
}
.settings-panel--info { gap: var(--spacing-sm); }
.panel-title { font-size: var(--font-lg); font-weight: 700; color: var(--text); margin: 0; }

/* Avatar */
.profile-avatar-row {
  display: flex;
  align-items: center;
  gap: var(--spacing-md);
  padding-bottom: var(--spacing-md);
  border-bottom: 1px solid var(--border);
}
.avatar {
  width: 56px; height: 56px;
  border-radius: 50%;
  background: var(--cyan-dim);
  border: 2px solid var(--cyan);
  display: flex; align-items: center; justify-content: center;
  font-size: 20px; font-weight: 700; color: var(--cyan);
  flex-shrink: 0;
  letter-spacing: 0.05em;
}
.avatar-info { display: flex; flex-direction: column; gap: 2px; }
.avatar-name  { font-size: var(--font-base); font-weight: 600; color: var(--text); }
.avatar-email { font-size: var(--font-sm); color: var(--muted); }

/* Form */
.form-group { display: flex; flex-direction: column; gap: 6px; }
.form-label {
  font-size: var(--font-xs);
  font-weight: 600;
  color: var(--text2);
  text-transform: uppercase;
  letter-spacing: 0.06em;
}
.form-input {
  width: 100%;
  padding: 9px 13px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border2);
  background: var(--surface2);
  color: var(--text);
  font-size: var(--font-sm);
  font-family: inherit;
  outline: none;
  transition: border-color 0.15s, box-shadow 0.15s;
}
.form-input:focus {
  border-color: var(--cyan);
  box-shadow: 0 0 0 3px var(--cyan-dim);
}
.form-input::placeholder { color: var(--muted); }
.form-input--disabled { opacity: 0.45; cursor: not-allowed; }
.form-select {
  cursor: pointer;
  appearance: none;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='%235c7fa0' stroke-width='2'%3E%3Cpath d='M6 9l6 6 6-6'/%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-position: right 12px center;
  padding-right: 36px;
}
.form-hint { font-size: var(--font-xs); color: var(--muted); }
.dirty-hint { font-size: var(--font-xs); color: var(--orange); font-style: italic; }

/* Actions */
.form-actions { display: flex; gap: var(--spacing-sm); align-items: center; }
.btn {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 9px 20px;
  border-radius: var(--radius-md);
  font-size: var(--font-sm);
  font-weight: 600;
  cursor: pointer;
  border: none;
  transition: opacity 0.15s, background 0.15s;
}
.btn--primary { background: var(--cyan); color: #000; }
.btn--primary:hover:not(:disabled) { opacity: 0.88; }
.btn--primary:disabled { opacity: 0.4; cursor: not-allowed; }
.btn--ghost { background: transparent; color: var(--text2); border: 1px solid var(--border); }
.btn--ghost:hover { border-color: var(--border2); color: var(--text); }

/* Spinner */
@keyframes spin { to { transform: rotate(360deg); } }
.spinner-icon { animation: spin 0.9s linear infinite; }

/* Feedback */
.feedback {
  display: flex; align-items: center; gap: 8px;
  padding: 9px 14px;
  border-radius: var(--radius-md);
  font-size: var(--font-sm);
  font-weight: 600;
}
.feedback--success { background: var(--green-l); color: var(--green); }
.feedback--error   { background: var(--red-l);   color: var(--red); }

/* Transition */
.fade-enter-active, .fade-leave-active { transition: opacity 0.25s, transform 0.25s; }
.fade-enter-from, .fade-leave-to { opacity: 0; transform: translateY(-4px); }

/* Language */
.lang-options { display: flex; flex-direction: column; gap: var(--spacing-sm); }
.lang-btn {
  display: flex; align-items: center; gap: var(--spacing-md);
  padding: 14px 16px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border);
  background: var(--surface2);
  cursor: pointer;
  transition: border-color 0.15s, background 0.15s;
  text-align: left;
  width: 100%;
}
.lang-btn:hover { border-color: var(--border2); }
.lang-btn--active { border-color: var(--cyan); background: var(--cyan-dim); }
.lang-flag { font-size: 24px; line-height: 1; flex-shrink: 0; }
.lang-info { flex: 1; display: flex; flex-direction: column; gap: 2px; }
.lang-name { font-size: var(--font-sm); font-weight: 600; color: var(--text); }
.lang-sub  { font-size: var(--font-xs); color: var(--muted); }
.lang-check {
  width: 20px; height: 20px;
  background: var(--cyan);
  border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  flex-shrink: 0;
  color: #000;
}

/* Account info */
.info-list { display: flex; flex-direction: column; gap: var(--spacing-sm); }
.info-row { display: flex; align-items: center; justify-content: space-between; gap: var(--spacing-sm); }
.info-row dt { font-size: var(--font-sm); color: var(--muted); }
.info-row dd { font-size: var(--font-sm); font-weight: 500; color: var(--text); }
.badge {
  font-size: var(--font-xs); font-weight: 700;
  padding: 2px 8px; border-radius: 9999px;
}
.badge--admin  { background: var(--orange-l); color: var(--orange); }
.badge--member { background: var(--cyan-dim);  color: var(--cyan); }
</style>
