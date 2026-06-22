<template>
  <AppModal :open="true" :title="t('alert_create_title')" @close="$emit('close')">
    <form class="alert-form" @submit.prevent="submit">
      <!-- Title -->
      <div class="form-field">
        <label>{{ t('alert_form_title') }} *</label>
        <input
          v-model="form.title"
          type="text"
          :placeholder="t('alert_form_title_placeholder')"
          maxlength="500"
          required
          class="input"
        />
      </div>

      <!-- Message -->
      <div class="form-field">
        <label>{{ t('alert_form_message') }} *</label>
        <textarea
          v-model="form.message"
          :placeholder="t('alert_form_message_placeholder')"
          rows="4"
          required
          class="input"
        />
      </div>

      <!-- Level + Priority row -->
      <div class="form-row">
        <div class="form-field">
          <label>{{ t('alert_form_level') }}</label>
          <select v-model="form.level" class="input">
            <option value="info">{{ t('alert_level_info') }}</option>
            <option value="warning">{{ t('alert_level_warning') }}</option>
            <option value="critical">{{ t('alert_level_critical') }}</option>
          </select>
        </div>
        <div class="form-field">
          <label>{{ t('alert_form_priority') }}</label>
          <select v-model="form.priority" class="input">
            <option value="low">{{ t('alert_priority_low') }}</option>
            <option value="medium">{{ t('alert_priority_medium') }}</option>
            <option value="high">{{ t('alert_priority_high') }}</option>
            <option value="critical">{{ t('alert_priority_critical') }}</option>
          </select>
        </div>
      </div>

      <!-- Category -->
      <div class="form-field">
        <label>{{ t('alert_form_category') }}</label>
        <input
          v-model="form.category"
          type="text"
          :placeholder="t('alert_form_category_placeholder')"
          maxlength="100"
          class="input"
        />
      </div>

      <!-- Deadline -->
      <div class="form-field">
        <label>{{ t('alert_form_deadline') }}</label>
        <input v-model="form.deadline" type="date" class="input" />
      </div>

      <!-- Error -->
      <p v-if="error" class="form-error">{{ error }}</p>

      <!-- Footer -->
      <div class="form-actions">
        <button type="button" class="btn btn--secondary" @click="$emit('close')">
          {{ t('cancel') }}
        </button>
        <button type="submit" class="btn btn--primary" :disabled="loading">
          <span v-if="loading">{{ t('saving') }}</span>
          <span v-else>{{ t('alert_create_btn') }}</span>
        </button>
      </div>
    </form>
  </AppModal>
</template>

<script setup lang="ts">
import { useAlertsStore } from '~/stores/alerts'

const emit = defineEmits<{
  close: []
  created: []
}>()

const { t } = useI18n()
const store = useAlertsStore()

const loading = ref(false)
const error = ref<string | null>(null)

const form = reactive({
  title: '',
  message: '',
  level: 'warning',
  priority: 'medium',
  category: '',
  deadline: '',
})

async function submit() {
  error.value = null
  loading.value = true
  try {
    await store.createManualAlert({
      title: form.title.trim(),
      message: form.message.trim(),
      level: form.level,
      priority: form.priority,
      category: form.category.trim() || null,
      deadline: form.deadline || null,
    })
    emit('created')
    emit('close')
  } catch (e: any) {
    error.value = e?.data?.detail ?? t('error_generic')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.alert-form { display: flex; flex-direction: column; gap: var(--spacing-md); }
.form-row { display: grid; grid-template-columns: 1fr 1fr; gap: var(--spacing-md); }
.form-field { display: flex; flex-direction: column; gap: var(--spacing-xs); }
.form-field label { font-size: var(--font-sm); font-weight: 500; color: var(--color-text-secondary); }
.input {
  width: 100%; padding: 8px 12px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-bg);
  color: var(--color-text);
  font-size: var(--font-sm);
  outline: none;
  transition: border-color 0.15s;
}
.input:focus { border-color: var(--color-primary); }
textarea.input { resize: vertical; font-family: inherit; }
.form-error { color: var(--color-danger); font-size: var(--font-sm); }
.form-actions {
  display: flex; gap: var(--spacing-sm); justify-content: flex-end;
  padding-top: var(--spacing-sm);
  border-top: 1px solid var(--color-border);
}
.btn { padding: 8px 20px; border-radius: var(--radius-md); font-size: var(--font-sm); font-weight: 500; cursor: pointer; border: none; transition: background 0.15s, opacity 0.15s; }
.btn--primary { background: var(--color-primary); color: #fff; }
.btn--primary:disabled { opacity: 0.6; cursor: not-allowed; }
.btn--secondary { background: var(--color-bg-alt); color: var(--color-text); }
</style>
