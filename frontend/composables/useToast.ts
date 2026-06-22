export interface Toast {
  id: number
  message: string
  type: 'success' | 'error' | 'warning' | 'info'
}

// Module-level singleton — shared across all components
const _toasts = reactive<Toast[]>([])
let _nextId = 0

export function useToast() {
  function add(message: string, type: Toast['type'] = 'info', duration = 4000): number {
    const id = _nextId++
    _toasts.push({ id, message, type })
    if (duration > 0) setTimeout(() => remove(id), duration)
    return id
  }

  function remove(id: number) {
    const idx = _toasts.findIndex((t) => t.id === id)
    if (idx !== -1) _toasts.splice(idx, 1)
  }

  return {
    toasts: _toasts,
    success: (msg: string, d?: number) => add(msg, 'success', d),
    error:   (msg: string, d?: number) => add(msg, 'error',   d ?? 6000),
    warning: (msg: string, d?: number) => add(msg, 'warning', d),
    info:    (msg: string, d?: number) => add(msg, 'info',    d),
    remove,
  }
}
