<script setup lang="ts">
// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — AppButton.vue
// Reusable button with variants: blue, outline, red, green, sm
// ─────────────────────────────────────────────────────────────────────────────

const props = withDefaults(defineProps<{
  variant?: 'blue' | 'outline' | 'red' | 'green' | 'default'
  size?: 'sm' | 'default'
  disabled?: boolean
  type?: 'button' | 'submit' | 'reset'
}>(), {
  variant: 'default',
  size: 'default',
  disabled: false,
  type: 'button',
})

const emit = defineEmits<{
  click: [e: MouseEvent]
}>()
</script>

<template>
  <button
    :type="type"
    :class="[
      'btn',
      variant === 'blue' ? 'btn-blue' : '',
      variant === 'outline' ? 'btn-outline' : '',
      variant === 'red' ? 'btn-red' : '',
      variant === 'green' ? 'btn-green' : '',
      size === 'sm' ? 'btn-sm' : '',
    ]"
    :disabled="disabled"
    @click="emit('click', $event)"
  >
    <slot />
  </button>
</template>

<style scoped>
/* Button styles in main.css */
</style>
