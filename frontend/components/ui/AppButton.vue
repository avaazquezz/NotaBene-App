<script setup lang="ts">
const props = withDefaults(defineProps<{
  variant?: 'blue' | 'outline' | 'red' | 'green' | 'default'
  size?: 'sm' | 'default'
  disabled?: boolean
  loading?: boolean
  type?: 'button' | 'submit' | 'reset'
}>(), {
  variant: 'default',
  size: 'default',
  disabled: false,
  loading: false,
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
      variant === 'blue'    ? 'btn-blue'    : '',
      variant === 'outline' ? 'btn-outline'  : '',
      variant === 'red'     ? 'btn-red'      : '',
      variant === 'green'   ? 'btn-green'    : '',
      size === 'sm'         ? 'btn-sm'       : '',
      loading               ? 'btn-loading'  : '',
    ]"
    :disabled="disabled || loading"
    @click="emit('click', $event)"
  >
    <span v-if="loading" class="btn-spinner" />
    <slot />
  </button>
</template>

<style scoped>
.btn-loading {
  opacity: .75;
  cursor: not-allowed;
  position: relative;
}

.btn-spinner {
  display: inline-block;
  width: 12px;
  height: 12px;
  border: 2px solid currentColor;
  border-top-color: transparent;
  border-radius: 50%;
  animation: btn-spin .6s linear infinite;
  margin-right: 6px;
  vertical-align: middle;
  flex-shrink: 0;
}

@keyframes btn-spin {
  to { transform: rotate(360deg); }
}
</style>
