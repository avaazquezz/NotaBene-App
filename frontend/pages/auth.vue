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
useHead({ title: 'NotaBene — Digital Lab Notebook' })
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
        <svg class="auth-logo-img" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
          <defs>
            <radialGradient id="auth-bg" cx="42%" cy="33%" r="75%">
              <stop offset="0%" stop-color="#2478d0"/>
              <stop offset="60%" stop-color="#0e3e96"/>
              <stop offset="100%" stop-color="#040d2e"/>
            </radialGradient>
            <radialGradient id="auth-shine" cx="38%" cy="28%" r="45%">
              <stop offset="0%" stop-color="rgba(255,255,255,0.22)"/>
              <stop offset="100%" stop-color="rgba(255,255,255,0)"/>
            </radialGradient>
          </defs>
          <circle cx="32" cy="32" r="30" fill="url(#auth-bg)"/>
          <circle cx="32" cy="32" r="30" fill="url(#auth-shine)"/>
          <circle cx="32" cy="32" r="29.5" fill="none" stroke="#70baff" stroke-width="1.5" opacity="0.85"/>
          <circle cx="32" cy="32" r="24.5" fill="none" stroke="rgba(100,175,255,0.2)" stroke-width="1"/>
          <circle cx="12" cy="12" r="1.5" fill="rgba(100,175,255,0.4)"/>
          <circle cx="52" cy="12" r="1.5" fill="rgba(100,175,255,0.4)"/>
          <line x1="13.5" y1="12" x2="18" y2="12" stroke="rgba(100,175,255,0.3)" stroke-width="1"/>
          <line x1="46" y1="12" x2="50.5" y2="12" stroke="rgba(100,175,255,0.3)" stroke-width="1"/>
          <text x="32" y="42" text-anchor="middle"
            font-family="'Arial Black','Helvetica Neue',Arial,sans-serif"
            font-weight="900" font-size="26" fill="white"
            filter="drop-shadow(0 1px 4px rgba(0,40,160,0.6))">NB</text>
        </svg>
        <div class="auth-logo-info">
          <span>NotaBene</span>
          <span class="auth-tagline">{{ t('auth_tagline') }}</span>
        </div>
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
      <div v-if="tab === 'login'" class="auth-panel">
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
      <div v-else class="auth-panel">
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

