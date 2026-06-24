// File: src/web/src/composables/useWebSocket.ts
/**
 * WebSocket 管理组合函数
 * 功能：连接管理、自动重连、订阅/取消订阅
 */
import { ref, onMounted, onUnmounted, watch } from 'vue'

interface WebSocketOptions {
  url: string
  onMessage?: (data: any) => void
  onOpen?: () => void
  onClose?: () => void
  onError?: (error: Event) => void
  autoReconnect?: boolean
  reconnectInterval?: number
  maxReconnectAttempts?: number
}

export function useWebSocket(options: WebSocketOptions) {
  const {
    url,
    onMessage,
    onOpen,
    onClose,
    onError,
    autoReconnect = true,
    reconnectInterval = 3000,
    maxReconnectAttempts = 10
  } = options

  const ws = ref<WebSocket | null>(null)
  const isConnected = ref(false)
  const reconnectAttempts = ref(0)
  const lastMessage = ref<any>(null)
  const error = ref<Event | null>(null)

  let reconnectTimer: number | null = null
  let heartbeatTimer: number | null = null

  // 连接
  function connect() {
    try {
      ws.value = new WebSocket(url)
      ws.value.onopen = handleOpen
      ws.value.onmessage = handleMessage
      ws.value.onclose = handleClose
      ws.value.onerror = handleError
    } catch (e) {
      error.value = e as Event
      scheduleReconnect()
    }
  }

  // 断开连接
  function disconnect() {
    if (reconnectTimer) {
      clearTimeout(reconnectTimer)
      reconnectTimer = null
    }
    if (heartbeatTimer) {
      clearInterval(heartbeatTimer)
      heartbeatTimer = null
    }
    if (ws.value) {
      ws.value.close()
      ws.value = null
    }
    isConnected.value = false
  }

  // 发送消息
  function sendMessage(data: any) {
    if (ws.value && isConnected.value) {
      ws.value.send(typeof data === 'string' ? data : JSON.stringify(data))
      return true
    }
    return false
  }

  // 订阅
  function subscribe(channel: string, params?: any) {
    return sendMessage({ action: 'subscribe', channel, params })
  }

  // 取消订阅
  function unsubscribe(channel: string, params?: any) {
    return sendMessage({ action: 'unsubscribe', channel, params })
  }

  // 处理函数
  function handleOpen() {
    isConnected.value = true
    reconnectAttempts.value = 0
    onOpen?.()
    // 心跳
    heartbeatTimer = window.setInterval(() => {
      sendMessage({ type: 'ping' })
    }, 30000)
  }

  function handleMessage(event: MessageEvent) {
    try {
      const data = JSON.parse(event.data)
      lastMessage.value = data
      if (data.type === 'heartbeat') return
      if (data.type === 'pong') return
      onMessage?.(data)
    } catch (e) {
      // 非JSON数据
      onMessage?.(event.data)
    }
  }

  function handleClose() {
    isConnected.value = false
    if (heartbeatTimer) {
      clearInterval(heartbeatTimer)
      heartbeatTimer = null
    }
    onClose?.()
    scheduleReconnect()
  }

  function handleError(event: Event) {
    error.value = event
    onError?.(event)
  }

  function scheduleReconnect() {
    if (!autoReconnect) return
    if (reconnectAttempts.value >= maxReconnectAttempts) return

    if (reconnectTimer) clearTimeout(reconnectTimer)
    reconnectTimer = window.setTimeout(() => {
      reconnectAttempts.value++
      connect()
    }, reconnectInterval * Math.min(reconnectAttempts.value + 1, 5))
  }

  // 生命周期
  onMounted(() => {
    connect()
  })

  onUnmounted(() => {
    disconnect()
  })

  return {
    isConnected,
    lastMessage,
    error,
    reconnectAttempts,
    connect,
    disconnect,
    sendMessage,
    subscribe,
    unsubscribe
  }
}