<script setup lang="ts">
// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — Auth Page (Login / Signup)
// EXACT reproduction of the prototype dark navy aesthetic
// ─────────────────────────────────────────────────────────────────────────────
import { useAuthStore } from '~/stores/auth'

definePageMeta({
  layout: false,
})

const { t } = useI18n()
const auth = useAuthStore()
const router = useRouter()

const tab = ref<'login' | 'signup'>('login')
const loginError = ref('')
const signupError = ref('')
const loading = ref(false)

// Login form
const loginForm = reactive({
  email: '',
  password: '',
})

// Signup form
const signupForm = reactive({
  name: '',
  email: '',
  password: '',
  role: 'PhD',
  lab: '',
})

const roleOptions = [
  { value: 'Chercheur', label: t('role_chercheur') },
  { value: 'Technicien', label: t('role_technicien') },
  { value: 'PhD', label: t('role_phd') },
  { value: 'Postdoc', label: t('role_postdoc') },
  { value: 'PI', label: t('role_pi') },
  { value: 'Étudiant', label: t('role_etudiant') },
]

async function handleLogin() {
  loginError.value = ''
  if (!loginForm.email || !loginForm.password) {
    loginError.value = t('auth_error_required')
    return
  }
  loading.value = true
  try {
    await auth.login({
      email: loginForm.email,
      password: loginForm.password,
    })
    router.push('/')
  } catch (err: any) {
    const msg = err?.data?.detail || err?.message || t('auth_error_invalid_credentials')
    loginError.value = msg
  } finally {
    loading.value = false
  }
}

async function handleSignup() {
  signupError.value = ''
  if (!signupForm.name || !signupForm.email || !signupForm.password) {
    signupError.value = t('auth_error_required')
    return
  }
  if (signupForm.password.length < 6) {
    signupError.value = t('auth_password_min')
    return
  }
  loading.value = true
  try {
    await auth.register({
      name: signupForm.name,
      email: signupForm.email,
      password: signupForm.password,
      role: signupForm.role,
      lab: signupForm.lab,
    })
    router.push('/')
  } catch (err: any) {
    const msg = err?.data?.detail || err?.message || t('auth_error_default')
    signupError.value = msg
  } finally {
    loading.value = false
  }
}

</script>

<template>
  <div class="auth-page">
    <div class="auth-card">
      <!-- Logo -->
      <div class="auth-logo">
        <!-- Microscope SVG icon -->
        <svg
          width="44" height="44" viewBox="0 0 48 48" fill="none"
          xmlns="http://www.w3.org/2000/svg"
          aria-hidden="true"
        >
          <circle cx="24" cy="24" r="22" stroke="var(--cyan)" stroke-width="1.5" opacity="0.4" />
          <path d="M16 34 L32 34" stroke="var(--cyan)" stroke-width="2" stroke-linecap="round" />
          <path d="M24 34 L24 14" stroke="var(--cyan)" stroke-width="2" stroke-linecap="round" />
          <path d="M18 20 L30 20" stroke="var(--cyan)" stroke-width="1.5" stroke-linecap="round" />
          <circle cx="24" cy="30" r="6" stroke="var(--cyan)" stroke-width="1.5" />
          <path d="M14 16 L22 14" stroke="var(--cyan)" stroke-width="1.5" stroke-linecap="round" />
          <circle cx="13" cy="16" r="1.5" fill="var(--cyan)" />
        </svg>
        <span>NotaBene</span>
      </div>

      <!-- Tabs -->
      <div class="auth-tabs">
        <button
          class="auth-tab"
          :class="{ active: tab === 'login' }"
          @click="tab = 'login'"
        >
          {{ t('auth_login_tab') }}
        </button>
        <button
          class="auth-tab"
          :class="{ active: tab === 'signup' }"
          @click="tab = 'signup'"
        >
          {{ t('auth_signup_tab') }}
        </button>
      </div>

      <!-- Login Panel -->
      <div v-show="tab === 'login'" class="auth-panel" :class="{ active: tab === 'login' }">
        <form @submit.prevent="handleLogin">
          <div class="form-group">
            <label>{{ t('auth_email') }}</label>
            <input
              v-model="loginForm.email"
              type="email"
              :placeholder="t('auth_email_placeholder')"
              autocomplete="email"
            />
          </div>
          <div class="form-group">
            <label>{{ t('auth_password') }}</label>
            <input
              v-model="loginForm.password"
              type="password"
              :placeholder="t('auth_password_placeholder')"
              autocomplete="current-password"
            />
          </div>
          <button type="submit" class="btn-primary" :disabled="loading">
            {{ t('auth_login_btn') }}
          </button>
          <div v-if="loginError" class="auth-error">{{ loginError }}</div>
        </form>
      </div>

      <!-- Signup Panel -->
      <div v-show="tab === 'signup'" class="auth-panel" :class="{ active: tab === 'signup' }">
        <form @submit.prevent="handleSignup">
          <div class="form-group">
            <label>{{ t('auth_name') }}</label>
            <input
              v-model="signupForm.name"
              type="text"
              :placeholder="t('auth_name_placeholder')"
              autocomplete="off"
            />
          </div>
          <div class="form-group">
            <label>{{ t('auth_email') }}</label>
            <input
              v-model="signupForm.email"
              type="email"
              :placeholder="t('auth_email_placeholder')"
              autocomplete="off"
            />
          </div>
          <div class="form-group">
            <label>{{ t('auth_password') }}</label>
            <input
              v-model="signupForm.password"
              type="password"
              :placeholder="t('auth_password_min')"
              autocomplete="new-password"
            />
          </div>
          <div class="form-group">
            <label>{{ t('auth_role') }}</label>
            <select v-model="signupForm.role">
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
              v-model="signupForm.lab"
              type="text"
              :placeholder="t('auth_lab_placeholder')"
            />
          </div>
          <button type="submit" class="btn-primary" :disabled="loading">
            {{ t('auth_signup_btn') }}
          </button>
          <div v-if="signupError" class="auth-error">{{ signupError }}</div>
        </form>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* All styles from main.css — auth-page, auth-card, auth-logo, etc. are global */
/* scoped styles kept minimal — auth panel transitions */
.auth-panel {
  display: none;
}
.auth-panel.active,
.auth-panel[v-show] {
  display: block !important;
}
</style>
