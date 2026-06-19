<script setup lang="ts">
// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — AppToast.vue
// Global toast notification system — success, error, warning, info
// ─────────────────────────────────────────────────────────────────────────────

export interface Toast {
  id: number
  message: string
  type: 'success' | 'error' | 'warning' | 'info'
}

const toasts = ref<Toast[]>([])
let nextId = 0

function add(message: string, type: Toast['type'] = 'info', duration = 4000) {
  const id = nextId++
  toasts.value.push({ id, message, type })
  setTimeout(() => {
    remove(id)
  }, duration)
}

function remove(id: number) {
  toasts.value = toasts.value.filter((t) => t.id !== id)
}

// Expose for programmatic use
defineExpose({ add, remove })
</script>

<template>
  <Teleport to="body">
    <div v-if="toasts.length" class="toast-container">
      <div
        v-for="toast in toasts"
        :key="toast.id"
        class="toast"
        :class="toast.type"
      >
        <span>{{ toast.message }}</span>
        <button class="toast-close" @click="remove(toast.id)">&times;</button>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
/* Toast styles in main.css */
</style>
