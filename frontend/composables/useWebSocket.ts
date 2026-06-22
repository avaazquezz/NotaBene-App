// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — useWebSocket composable
// Auto-reconnect with exponential backoff, no hard cap on attempts.
// Retries immediately on network restore or tab visibility.
// ─────────────────────────────────────────────────────────────────────────────

import { useAuthStore } from '~/stores/auth'
import type { Ref } from 'vue'

export type WsStatus = 'connecting' | 'connected' | 'reconnecting' | 'disconnected'

export interface UseWebSocketOptions {
  url: () => string
  onMessage: (data: any) => void
  roomKey?: string
  /** Base reconnect delay ms (default 3000). Doubles each attempt, capped at 30 s. */
  reconnectBaseMs?: number
}

interface WsInstance {
  socket: WebSocket | null
  status: Ref<WsStatus>
  roomKey: string
  lastMessageId: string | null
  opts: UseWebSocketOptions
}

// ── Global registry ────────────────────────────────────────────────────────
const _instances = new Map<string, WsInstance>()

export const wsGlobalStatus = reactive({
  overall: 'none' as 'all-connected' | 'some-reconnecting' | 'all-disconnected' | 'none',
  instances: [] as { roomKey: string; status: WsStatus }[],
})

function _recalcGlobal() {
  const list: { roomKey: string; status: WsStatus }[] = []
  for (const w of _instances.values()) {
    list.push({ roomKey: w.roomKey, status: w.status.value })
  }
  wsGlobalStatus.instances = list
  if (list.length === 0) {
    wsGlobalStatus.overall = 'none'
    return
  }
  const allOk = list.every((i) => i.status === 'connected')
  const anyReconnecting = list.some((i) => i.status === 'reconnecting' || i.status === 'connecting')
  if (allOk) wsGlobalStatus.overall = 'all-connected'
  else if (anyReconnecting) wsGlobalStatus.overall = 'some-reconnecting'
  else wsGlobalStatus.overall = 'all-disconnected'
}

let _instanceCounter = 0

export function useWebSocket(opts: UseWebSocketOptions) {
  const _id = `ws_${++_instanceCounter}`
  const status = ref<WsStatus>('disconnected') as Ref<WsStatus>
  const reconnectBaseMs = opts.reconnectBaseMs ?? 3000
  const roomKey = opts.roomKey ?? _id

  let socket: WebSocket | null = null
  let reconnectAttempts = 0
  let reconnectTimer: ReturnType<typeof setTimeout> | null = null
  let lastMessageId: string | null = null
  let destroyed = false

  const instance: WsInstance = {
    socket: null, status, roomKey, lastMessageId: null, opts,
  }
  _instances.set(_id, instance)

  function _getToken(): string | null {
    try { return useAuthStore().accessToken } catch { return null }
  }

  function _setStatus(s: WsStatus) {
    status.value = s
    instance.status.value = s
    _recalcGlobal()
  }

  function _scheduleReconnect() {
    if (destroyed) return
    _setStatus('reconnecting')
    // Exponential backoff, capped at 30 s — retries indefinitely
    const delay = Math.min(reconnectBaseMs * Math.pow(2, reconnectAttempts), 30_000)
    reconnectAttempts = Math.min(reconnectAttempts + 1, 10) // keep exponent capped
    reconnectTimer = setTimeout(() => {
      reconnectTimer = null
      _connect()
    }, delay)
  }

  function _connect() {
    if (destroyed) return
    _setStatus('connecting')

    const token = _getToken()
    if (!token) {
      // No token yet — retry after a short wait
      reconnectTimer = setTimeout(() => { reconnectTimer = null; _connect() }, 2000)
      return
    }

    let wsUrl = opts.url()
    const encodedToken = `token=${encodeURIComponent(token)}`
    if (wsUrl.includes('token=')) {
      wsUrl = wsUrl.replace(/token=[^&]*/, encodedToken)
    } else {
      wsUrl += (wsUrl.includes('?') ? '&' : '?') + encodedToken
    }

    try {
      socket = new WebSocket(wsUrl)
    } catch {
      _scheduleReconnect()
      return
    }
    instance.socket = socket

    socket.onopen = () => {
      reconnectAttempts = 0
      _setStatus('connected')
    }

    socket.onmessage = (ev: MessageEvent) => {
      try {
        const data = JSON.parse(ev.data)
        if (data.event === 'heartbeat' || data === 'pong') return
        if (data._msg_id) {
          if (instance.lastMessageId === data._msg_id) return
          instance.lastMessageId = data._msg_id
        }
        opts.onMessage(data)
      } catch { /* malformed — ignore */ }
    }

    socket.onclose = (ev) => {
      socket = null
      instance.socket = null
      // Code 4003 = not authorized (no team) — don't reconnect
      if (ev.code === 4003 || ev.code === 4001) {
        _setStatus('disconnected')
        return
      }
      if (!destroyed) _scheduleReconnect()
    }

    socket.onerror = () => { /* onclose always fires after onerror */ }
  }

  function connect() {
    destroyed = false
    reconnectAttempts = 0
    if (reconnectTimer) { clearTimeout(reconnectTimer); reconnectTimer = null }
    _connect()
  }

  function disconnect() {
    destroyed = true
    if (reconnectTimer) { clearTimeout(reconnectTimer); reconnectTimer = null }
    if (socket) {
      socket.onclose = null
      socket.close()
      socket = null
    }
    instance.socket = null
    _instances.delete(_id)
    _recalcGlobal() // recalc AFTER delete so 'none' shows correctly
  }

  // Reconnect immediately when network comes back or tab becomes visible
  function _onOnline() { if (!destroyed && status.value !== 'connected') connect() }
  function _onVisible() {
    if (!destroyed && document.visibilityState === 'visible' && status.value !== 'connected') connect()
  }

  if (import.meta.client) {
    window.addEventListener('online', _onOnline)
    document.addEventListener('visibilitychange', _onVisible)
  }

  // Cleanup listeners when disconnect is explicitly called
  const _origDisconnect = disconnect
  function disconnectWithCleanup() {
    if (import.meta.client) {
      window.removeEventListener('online', _onOnline)
      document.removeEventListener('visibilitychange', _onVisible)
    }
    _origDisconnect()
  }

  return { status, connect, disconnect: disconnectWithCleanup }
}
