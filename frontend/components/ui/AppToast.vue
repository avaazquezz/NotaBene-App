<script setup lang="ts">
import { useToast } from '~/composables/useToast'

const { toasts, remove } = useToast()

const ICONS: Record<string, string> = {
  success: '✓',
  error:   '✕',
  warning: '⚠',
  info:    'ℹ',
}
</script>

<template>
  <Teleport to="body">
    <div class="toast-container" aria-live="polite">
      <TransitionGroup name="toast-slide" tag="div" class="toast-stack">
        <div
          v-for="t in toasts"
          :key="t.id"
          class="toast"
          :class="`toast--${t.type}`"
          role="alert"
        >
          <span class="toast-icon">{{ ICONS[t.type] }}</span>
          <span class="toast-msg">{{ t.message }}</span>
          <button class="toast-close" :aria-label="$t('general_close')" @click="remove(t.id)">✕</button>
        </div>
      </TransitionGroup>
    </div>
  </Teleport>
</template>

<style scoped>
.toast-container {
  position: fixed;
  bottom: 24px;
  right: 24px;
  z-index: 500;
  pointer-events: none;
}

.toast-stack {
  display: flex;
  flex-direction: column;
  gap: 10px;
  align-items: flex-end;
}

.toast {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  border-radius: 10px;
  font-size: 13px;
  font-weight: 500;
  min-width: 260px;
  max-width: 420px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, .5);
  pointer-events: all;
  border-left: 4px solid transparent;
  background: var(--surface2);
}

.toast--success { border-left-color: var(--green); }
.toast--error   { border-left-color: var(--red); }
.toast--warning { border-left-color: #f59e0b; }
.toast--info    { border-left-color: var(--cyan); }

.toast-icon {
  font-size: 14px;
  flex-shrink: 0;
  width: 16px;
  text-align: center;
  font-weight: 700;
}
.toast--success .toast-icon { color: var(--green); }
.toast--error   .toast-icon { color: var(--red); }
.toast--warning .toast-icon { color: #f59e0b; }
.toast--info    .toast-icon { color: var(--cyan); }

.toast-msg {
  flex: 1;
  line-height: 1.4;
  color: var(--text);
}

.toast-close {
  background: none;
  border: none;
  color: var(--muted);
  cursor: pointer;
  font-size: 11px;
  padding: 2px 4px;
  border-radius: 4px;
  transition: color .15s;
  flex-shrink: 0;
}
.toast-close:hover { color: var(--text); }

.toast-slide-enter-active,
.toast-slide-leave-active {
  transition: all .25s ease;
}
.toast-slide-enter-from {
  opacity: 0;
  transform: translateX(40px);
}
.toast-slide-leave-to {
  opacity: 0;
  transform: translateX(40px) scale(.95);
}
.toast-slide-move {
  transition: transform .25s ease;
}
</style>
