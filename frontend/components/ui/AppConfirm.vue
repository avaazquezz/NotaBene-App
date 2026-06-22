<script setup lang="ts">
import { useConfirm } from '~/composables/useConfirm'
const { state, accept, cancel } = useConfirm()
</script>

<template>
  <Teleport to="body">
    <Transition name="confirm-fade">
      <div v-if="state.open" class="confirm-backdrop" @click.self="cancel">
        <div class="confirm-modal" role="dialog" aria-modal="true">
          <div v-if="state.title" class="confirm-title">{{ state.title }}</div>
          <p class="confirm-message">{{ state.message }}</p>
          <div class="confirm-actions">
            <button class="confirm-btn confirm-btn--cancel" @click="cancel">
              {{ state.cancelLabel }}
            </button>
            <button
              class="confirm-btn"
              :class="state.variant === 'danger' ? 'confirm-btn--danger' : 'confirm-btn--primary'"
              @click="accept"
            >
              {{ state.confirmLabel }}
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.confirm-backdrop {
  position: fixed; inset: 0; z-index: 400;
  background: rgba(0, 0, 0, .65);
  display: flex; align-items: center; justify-content: center;
  backdrop-filter: blur(4px);
}

.confirm-modal {
  background: var(--surface);
  border: 1px solid var(--border2);
  border-radius: 14px;
  padding: 28px 24px 20px;
  width: 380px;
  max-width: 90vw;
  box-shadow: 0 24px 64px rgba(0, 0, 0, .7);
}

.confirm-title {
  font-size: 16px; font-weight: 700; color: var(--text);
  margin-bottom: 10px;
}

.confirm-message {
  font-size: 13px; color: var(--text2); line-height: 1.6;
  margin-bottom: 22px;
}

.confirm-actions {
  display: flex; gap: 10px; justify-content: flex-end;
}

.confirm-btn {
  padding: 9px 20px; border-radius: 8px;
  font-size: 13px; font-weight: 600;
  cursor: pointer; border: none; font-family: inherit;
  transition: opacity .15s, transform .1s;
}
.confirm-btn:active { transform: scale(.97); }

.confirm-btn--cancel {
  background: transparent; color: var(--text2);
  border: 1px solid var(--border);
}
.confirm-btn--cancel:hover { border-color: var(--border2); color: var(--text); }

.confirm-btn--danger { background: var(--red); color: #fff; }
.confirm-btn--danger:hover { opacity: .85; }

.confirm-btn--primary { background: var(--cyan); color: #0a0e1a; }
.confirm-btn--primary:hover { opacity: .85; }

/* Transition */
.confirm-fade-enter-active,
.confirm-fade-leave-active {
  transition: opacity .2s ease, transform .2s ease;
}
.confirm-fade-enter-from,
.confirm-fade-leave-to {
  opacity: 0;
}
.confirm-fade-enter-from .confirm-modal,
.confirm-fade-leave-to .confirm-modal {
  transform: scale(.95) translateY(8px);
}
</style>
