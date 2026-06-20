// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — useWebSocket composable
// Branch 13: Auto-reconnect, exponential backoff, message dedup, auth refresh.
//
// Usage:
//   const { status, connect, disconnect } = useWebSocket({
//     url: () => `${wsBase}/api/ws/experiments/${expId}?token=${token}`,
//     onMessage: (data) => store.handleWsEvent(data),
//     roomKey: 'experiments',
//   })
//   onMounted(() => connect())           // one-shot on mount
//   onUnmounted(() => disconnect())
// ─────────────────────────────────────────────────────────────────────────────

import { useAuthStore } from '~/stores/auth'
import type { Ref } from 'vue'

export type WsStatus = 'connecting' | 'connected' | 'reconnecting' | 'disconnected'

export interface UseWebSocketOptions {
  /** Build the full WebSocket URL (token may change on reconnect). */
  url: () => string
  /** Callback for incoming parsed JSON messages. */
  onMessage: (data: any) => void
  /** Human-readable key shown in the topbar indicator (e.g. "experiments"). */
  roomKey?: string
  /** Max reconnect attempts (default 5). */
  maxReconnect?: number
  /** Base reconnect delay in ms (default 3000). Doubles each attempt, capped at 30 s. */
  reconnectBaseMs?: number
}

interface WsInstance {
  socket: WebSocket | null
  status: Ref<WsStatus>
  roomKey: string
  reconnectAttempts: number
  reconnectTimer: ReturnType<typeof setTimeout> | null
  lastMessageId: string | null
  opts: UseWebSocketOptions
}

// ── Global registry — lets TheTopbar show overall WS health ───────────────
const _instances = new Map<string, WsInstance>()

/** Single reactive object that TheTopbar can watch. */
export const wsGlobalStatus = reactive({
  /** "all-connected" | "some-reconnecting" | "all-disconnected" | "none" */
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
  const anyReconnecting = list.some((i) => i.status === 'reconnecting')
  if (allOk) wsGlobalStatus.overall = 'all-connected'
  else if (anyReconnecting) wsGlobalStatus.overall = 'some-reconnecting'
  else wsGlobalStatus.overall = 'all-disconnected'
}

let _instanceCounter = 0

export function useWebSocket(opts: UseWebSocketOptions) {
  const _id = `ws_${++_instanceCounter}`
  const status = ref<WsStatus>('disconnected') as Ref<WsStatus>
  const reconnectBaseMs = opts.reconnectBaseMs ?? 3000
  const maxReconnect = opts.maxReconnect ?? 5
  const roomKey = opts.roomKey ?? _id

  let socket: WebSocket | null = null
  let reconnectAttempts = 0
  let reconnectTimer: ReturnType<typeof setTimeout> | null = null
  let lastMessageId: string | null = null
  let destroyed = false

  const instance: WsInstance = {
    socket: null,
    status,
    roomKey,
    reconnectAttempts: 0,
    reconnectTimer: null,
    lastMessageId: null,
    opts,
  }
  _instances.set(_id, instance)

  function _getToken(): string | null {
    try {
      return useAuthStore().accessToken
    } catch {
      return null
    }
  }

  function _setStatus(s: WsStatus) {
    status.value = s
    instance.status.value = s
    _recalcGlobal()
  }

  function _scheduleReconnect() {
    if (destroyed) return
    if (reconnectAttempts >= maxReconnect) {
      _setStatus('disconnected')
      return
    }
    _setStatus('reconnecting')
    const delay = Math.min(reconnectBaseMs * Math.pow(2, reconnectAttempts), 30000)
    reconnectAttempts++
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
      _setStatus('disconnected')
      return
    }

    // Build URL — add or replace token query param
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
        // Heartbeat echo — ignore
        if (data.event === 'heartbeat' || data === 'pong') return

        // Dedup by _msg_id if present
        if (data._msg_id) {
          if (instance.lastMessageId === data._msg_id) return
          instance.lastMessageId = data._msg_id
        }

        opts.onMessage(data)
      } catch {
        // Malformed message — ignore
      }
    }

    socket.onclose = () => {
      socket = null
      instance.socket = null
      _scheduleReconnect()
    }

    socket.onerror = () => {
      // onclose always fires after onerror — no extra action needed
    }
  }

  function connect() {
    destroyed = false
    reconnectAttempts = 0
    _connect()
  }

  function disconnect() {
    destroyed = true
    if (reconnectTimer) {
      clearTimeout(reconnectTimer)
      reconnectTimer = null
    }
    if (socket) {
      socket.onclose = null  // prevent reconnect fire
      socket.close()
      socket = null
    }
    instance.socket = null
    _setStatus('disconnected')
    _instances.delete(_id)
  }

  return { status, connect, disconnect }
}
