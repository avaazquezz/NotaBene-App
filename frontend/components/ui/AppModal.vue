<script setup lang="ts">
// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — AppModal.vue
// Modal overlay with backdrop blur, title slot, footer slot
// ─────────────────────────────────────────────────────────────────────────────

defineProps<{
  open: boolean
  title?: string
  width?: string
}>()

const emit = defineEmits<{
  close: []
}>()

function onBackdropClick(e: MouseEvent) {
  if ((e.target as HTMLElement).classList.contains('modal-backdrop')) {
    emit('close')
  }
}
</script>

<template>
  <Teleport to="body">
    <div v-if="open" class="modal-backdrop" @click="onBackdropClick">
      <div class="modal" :style="width ? { width } : undefined">
        <h2 v-if="title">{{ title }}</h2>
        <div class="modal-body">
          <slot />
        </div>
        <div v-if="$slots.footer" class="modal-footer">
          <slot name="footer" />
        </div>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
/* Modal styles in main.css */
</style>
