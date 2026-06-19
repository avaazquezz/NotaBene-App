<script setup lang="ts">
// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — Settings Page
// Left panel "Mon profil": Name (editable), Email (readonly),
//   Role (dropdown), Lab (editable)
// Save button → PATCH /api/auth/me → success toast "Profil mis à jour ✓" (3s)
// Right panel "Langue": FR/EN toggle, persisted in localStorage notabene_lang
// ─────────────────────────────────────────────────────────────────────────────
import { useAuthStore } from '~/stores/auth'

const { t, locale } = useI18n()
const auth = useAuthStore()

// ── Profile form ──
const name = ref(auth.user?.name || '')
const email = ref(auth.user?.email || '')
const role = ref(auth.user?.role || 'PhD')
const lab = ref(auth.user?.lab || '')

const roleOptions = [
  { value: 'Chercheur', label: t('role_chercheur') },
  { value: 'Technicien', label: t('role_technicien') },
  { value: 'PhD', label: t('role_phd') },
  { value: 'Postdoc', label: t('role_postdoc') },
  { value: 'PI', label: t('role_pi') },
  { value: 'Étudiant', label: t('role_etudiant') },
]

const saving = ref(false)
const saved = ref(false)
const saveError = ref('')

async function handleSave() {
  saveError.value = ''
  saved.value = false
  saving.value = true
  try {
    await auth.updateProfile({
      name: name.value,
      role: role.value,
      lab: lab.value,
    })
    saved.value = true
    setTimeout(() => {
      saved.value = false
    }, 3000)
  } catch (err: any) {
    saveError.value = err?.data?.detail || t('general_error')
  } finally {
    saving.value = false
  }
}

// ── Language toggle ──
const currentLang = ref<'fr' | 'en'>(
  (process.client && localStorage.getItem('notabene_lang') === 'en') ? 'en' : 'fr',
)

// Sync with i18n locale on mount
onMounted(() => {
  if (process.client) {
    const stored = localStorage.getItem('notabene_lang') as 'fr' | 'en' | null
    if (stored && (stored === 'fr' || stored === 'en')) {
      currentLang.value = stored
      locale.value = stored
    }
  }
})

function toggleLang() {
  const next = currentLang.value === 'fr' ? 'en' : 'fr'
  currentLang.value = next
  locale.value = next
  if (process.client) {
    localStorage.setItem('notabene_lang', next)
  }
}
</script>

<template>
  <div class="page">
    <div class="page-header">
      <div>
        <div class="page-title">{{ t('settings_title') }}</div>
        <div class="page-subtitle">{{ auth.user?.name }}</div>
      </div>
    </div>

    <div class="settings-grid">
      <!-- Left panel: Profile -->
      <div class="settings-panel">
        <h3 class="panel-title">👤 {{ t('settings_profile') }}</h3>

        <div class="form-group">
          <label>{{ t('auth_name') }}</label>
          <input
            v-model="name"
            type="text"
            :placeholder="t('auth_name_placeholder')"
          />
        </div>

        <div class="form-group">
          <label>{{ t('auth_email') }}</label>
          <input
            v-model="email"
            type="email"
            disabled
            class="input-disabled"
          />
        </div>

        <div class="form-group">
          <label>{{ t('auth_role') }}</label>
          <select v-model="role">
            <option
              v-for="opt in roleOptions"
              :key="opt.value"
              :value="opt.value"
            >
              {{ opt.label }}
            </option>
          </select>
        </div>

        <div class="form-group">
          <label>{{ t('auth_lab') }}</label>
          <input
            v-model="lab"
            type="text"
            :placeholder="t('auth_lab_placeholder')"
          />
        </div>

        <div class="form-actions">
          <button
            class="btn btn-blue"
            :disabled="saving"
            @click="handleSave"
          >
            {{ saving ? t('general_loading') : t('settings_save') }}
          </button>
        </div>

        <!-- Success message -->
        <div v-if="saved" class="save-success">
          ✓ {{ t('settings_saved') }}
        </div>

        <!-- Error message -->
        <div v-if="saveError" class="save-error">
          {{ saveError }}
        </div>
      </div>

      <!-- Right panel: Language -->
      <div class="settings-panel">
        <h3 class="panel-title">🌐 {{ t('language') }}</h3>

        <div class="lang-toggle">
          <button
            class="lang-btn"
            :class="{ active: currentLang === 'fr' }"
            @click="currentLang !== 'fr' && toggleLang()"
          >
            <span class="lang-flag">🇫🇷</span>
            <span>Français</span>
          </button>
          <button
            class="lang-btn"
            :class="{ active: currentLang === 'en' }"
            @click="currentLang !== 'en' && toggleLang()"
          >
            <span class="lang-flag">🇬🇧</span>
            <span>English</span>
          </button>
        </div>

        <p class="lang-hint">{{ currentLang === 'fr' ? 'Interface en français' : 'Interface in English' }}</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.settings-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--spacing-md, 20px);
  align-items: start;
}

.settings-panel {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg, 12px);
  padding: var(--spacing-lg, 24px);
}

.panel-title {
  font-size: 16px;
  font-weight: 700;
  color: var(--white);
  margin-bottom: var(--spacing-lg, 20px);
}

.form-group {
  margin-bottom: var(--spacing-md, 16px);
}

.form-group label {
  display: block;
  font-size: 12px;
  font-weight: 600;
  color: var(--text2);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: 6px;
}

.form-group input,
.form-group select {
  width: 100%;
  padding: 10px 14px;
  border-radius: var(--radius-md, 8px);
  border: 1px solid var(--border2);
  background: var(--surface2);
  color: var(--text);
  font-size: 14px;
  outline: none;
  transition: border-color 0.15s;
}

.form-group input:focus,
.form-group select:focus {
  border-color: var(--cyan);
}

.form-group input::placeholder {
  color: var(--muted);
}

.form-group select {
  cursor: pointer;
  appearance: none;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='%235c7fa0' stroke-width='2'%3E%3Cpath d='M6 9l6 6 6-6'/%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-position: right 12px center;
  padding-right: 36px;
}

.input-disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.form-actions {
  margin-top: var(--spacing-md, 20px);
}

.save-success {
  margin-top: var(--spacing-sm, 12px);
  padding: 8px 14px;
  background: var(--green-l);
  border-radius: var(--radius-md, 8px);
  font-size: 13px;
  font-weight: 600;
  color: var(--green);
}

.save-error {
  margin-top: var(--spacing-sm, 12px);
  padding: 8px 14px;
  background: var(--red-l);
  border-radius: var(--radius-md, 8px);
  font-size: 13px;
  font-weight: 600;
  color: var(--red);
}

/* Language toggle */
.lang-toggle {
  display: flex;
  gap: var(--spacing-sm, 8px);
}

.lang-btn {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 16px;
  border-radius: var(--radius-md, 8px);
  border: 1px solid var(--border);
  background: var(--surface2);
  color: var(--text2);
  font-size: 14px;
  cursor: pointer;
  transition: 0.15s;
}

.lang-btn:hover {
  border-color: var(--border2);
  color: var(--text);
}

.lang-btn.active {
  border-color: var(--cyan);
  background: var(--cyan-dim);
  color: var(--cyan);
}

.lang-flag {
  font-size: 20px;
}

.lang-hint {
  margin-top: var(--spacing-md, 16px);
  font-size: 13px;
  color: var(--muted);
  text-align: center;
}

@media (max-width: 768px) {
  .settings-grid {
    grid-template-columns: 1fr;
  }
}
</style>
