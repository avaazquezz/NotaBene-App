export interface ConfirmOptions {
  title?: string
  message: string
  confirmLabel?: string
  cancelLabel?: string
  variant?: 'danger' | 'default'
}

interface ConfirmState extends ConfirmOptions {
  open: boolean
  resolve: ((v: boolean) => void) | null
}

// Module-level singleton
const _state = reactive<ConfirmState>({
  open: false,
  title: '',
  message: '',
  confirmLabel: 'Confirmer',
  cancelLabel: 'Annuler',
  variant: 'default',
  resolve: null,
})

export function useConfirm() {
  function confirm(opts: ConfirmOptions): Promise<boolean> {
    return new Promise((resolve) => {
      _state.open         = true
      _state.title        = opts.title        ?? ''
      _state.message      = opts.message
      _state.confirmLabel = opts.confirmLabel ?? 'Confirmer'
      _state.cancelLabel  = opts.cancelLabel  ?? 'Annuler'
      _state.variant      = opts.variant      ?? 'default'
      _state.resolve      = resolve
    })
  }

  function accept() {
    _state.resolve?.(true)
    _state.open    = false
    _state.resolve = null
  }

  function cancel() {
    _state.resolve?.(false)
    _state.open    = false
    _state.resolve = null
  }

  return { confirm, state: _state, accept, cancel }
}
