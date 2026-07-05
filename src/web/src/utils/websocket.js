/**
 * WebSocket 客户端工具
 *
 * 功能：
 * 1. 自动重连（指数退避）
 * 2. 心跳保活
 * 3. 按主题订阅/取消订阅
 * 4. 事件回调管理
 *
 * 使用方式：
 *   import { createWsClient } from '@/utils/websocket'
 *   const ws = createWsClient('trade')
 *   ws.on('trade.signal', (data) => { ... })
 *   ws.connect()
 */

const WS_BASE = import.meta.env.VITE_WS_URL || `ws://${window.location.host}`

/**
 * 创建 WebSocket 客户端
 * @param {'trade'|'monitor'|'market'} channel - 频道类型
 * @returns {WsClient}
 */
export function createWsClient(channel = 'trade') {
  return new WsClient(channel)
}

class WsClient {
  constructor(channel) {
    this.channel = channel
    this.ws = null
    this.url = `${WS_BASE}/api/v1/ws/${channel}`
    this._listeners = new Map() // topic -> [callback]
    this._reconnectAttempts = 0
    this._maxReconnect = 10
    this._baseDelay = 1000
    this._heartbeatTimer = null
    this._reconnectTimer = null
    this._connected = false
    this._manualClose = false
  }

  /**
   * 连接 WebSocket
   */
  connect() {
    if (this.ws && (this.ws.readyState === WebSocket.OPEN || this.ws.readyState === WebSocket.CONNECTING)) {
      return
    }

    this._manualClose = false

    try {
      this.ws = new WebSocket(this.url)

      this.ws.onopen = () => {
        this._connected = true
        this._reconnectAttempts = 0
        this._startHeartbeat()
        this._emitLocal('ws:connected', { channel: this.channel })
      }

      this.ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data)
          if (msg.type === 'heartbeat' || msg.type === 'pong') return

          if (msg.type === 'event' && msg.topic) {
            this._emitLocal(msg.topic, msg.data)
          }
        } catch {}
      }

      this.ws.onclose = () => {
        this._connected = false
        this._stopHeartbeat()
        this._emitLocal('ws:disconnected', { channel: this.channel })
        if (!this._manualClose) {
          this._scheduleReconnect()
        }
      }

      this.ws.onerror = () => {
        // onclose will handle reconnection
      }
    } catch {}
  }

  /**
   * 断开连接
   */
  disconnect() {
    this._manualClose = true
    this._stopHeartbeat()
    if (this._reconnectTimer) {
      clearTimeout(this._reconnectTimer)
      this._reconnectTimer = null
    }
    if (this.ws) {
      this.ws.close()
      this.ws = null
    }
    this._connected = false
  }

  /**
   * 订阅主题
   * @param {string} topic - 主题名
   */
  subscribe(topic) {
    this._send({ action: 'subscribe', topic })
  }

  /**
   * 取消订阅
   * @param {string} topic - 主题名
   */
  unsubscribe(topic) {
    this._send({ action: 'unsubscribe', topic })
  }

  /**
   * 注册事件回调
   * @param {string} topic - 主题名
   * @param {Function} callback - 回调函数
   */
  on(topic, callback) {
    if (!this._listeners.has(topic)) {
      this._listeners.set(topic, [])
    }
    this._listeners.get(topic).push(callback)
    return () => this.off(topic, callback)  // 返回取消函数
  }

  /**
   * 取消事件回调
   */
  off(topic, callback) {
    const cbs = this._listeners.get(topic)
    if (cbs) {
      const idx = cbs.indexOf(callback)
      if (idx !== -1) cbs.splice(idx, 1)
    }
  }

  /**
   * 获取连接状态
   */
  get connected() {
    return this._connected
  }

  // === 内部方法 ===

  _send(data) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(data))
    }
  }

  _emitLocal(topic, data) {
    const cbs = this._listeners.get(topic) || []
    cbs.forEach(cb => {
      try { cb(data) } catch {}
    })
    // 也触发通配符 listeners
    const starCbs = this._listeners.get('*') || []
    starCbs.forEach(cb => {
      try { cb(topic, data) } catch {}
    })
  }

  _startHeartbeat() {
    this._stopHeartbeat()
    this._heartbeatTimer = setInterval(() => {
      this._send({ action: 'ping' })
    }, 25000)
  }

  _stopHeartbeat() {
    if (this._heartbeatTimer) {
      clearInterval(this._heartbeatTimer)
      this._heartbeatTimer = null
    }
  }

  _scheduleReconnect() {
    if (this._reconnectAttempts >= this._maxReconnect) return
    const delay = Math.min(this._baseDelay * Math.pow(2, this._reconnectAttempts), 30000)
    this._reconnectAttempts++
    this._reconnectTimer = setTimeout(() => {
      this.connect()
    }, delay)
  }
}

// 全局单例
let _tradeClient = null
let _monitorClient = null

export function getTradeWs() {
  if (!_tradeClient) _tradeClient = createWsClient('trade')
  return _tradeClient
}

export function getMonitorWs() {
  if (!_monitorClient) _monitorClient = createWsClient('monitor')
  return _monitorClient
}
