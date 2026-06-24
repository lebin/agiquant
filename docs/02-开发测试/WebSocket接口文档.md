# AgiQuant WebSocket 接口文档

**版本**：V1.0
**制定日期**：2026年6月19日
**WebSocket URL**：`ws://your-server:8000/ws`


## 一、概述

WebSocket 用于实时推送数据，包括行情数据、订单状态更新、持仓变化、策略信号等。

### 1.1 连接地址

```
ws://localhost:8000/ws
wss://your-domain.com/ws  # HTTPS 环境
```

### 1.2 认证方式

连接时在 URL 中携带 Token：

```
ws://localhost:8000/ws?token={your_jwt_token}
```


## 二、消息格式

### 2.1 通用消息格式

```json
{
  "type": "message_type",
  "data": {...},
  "timestamp": "2026-06-19T10:30:00Z"
}
```

### 2.2 订阅消息格式

```json
{
  "action": "subscribe",
  "channel": "channel_name",
  "params": {
    "symbol": "rb2401.SHFE"
  }
}
```

### 2.3 取消订阅消息格式

```json
{
  "action": "unsubscribe",
  "channel": "channel_name",
  "params": {
    "symbol": "rb2401.SHFE"
  }
}
```


## 三、频道列表

### 3.1 行情频道 (`quote`)

推送实时行情数据。

**订阅**：
```json
{
  "action": "subscribe",
  "channel": "quote",
  "params": {
    "symbol": "rb2401.SHFE"
  }
}
```

**推送数据**：
```json
{
  "type": "quote",
  "data": {
    "symbol": "rb2401.SHFE",
    "price": 3850.0,
    "open": 3800.0,
    "high": 3860.0,
    "low": 3790.0,
    "prev_close": 3820.0,
    "volume": 125000,
    "open_interest": 250000,
    "bid_price": 3849.0,
    "ask_price": 3851.0,
    "bid_volume": 100,
    "ask_volume": 200,
    "change": 30.0,
    "change_pct": 0.78,
    "timestamp": "2026-06-19T10:30:00Z"
  }
}
```

### 3.2 持仓频道 (`position`)

推送持仓变化。

**订阅**：
```json
{
  "action": "subscribe",
  "channel": "position",
  "params": {
    "account_id": "sim001"
  }
}
```

**推送数据**：
```json
{
  "type": "position",
  "data": {
    "account_id": "sim001",
    "positions": [
      {
        "symbol": "rb2401.SHFE",
        "direction": "long",
        "quantity": 10,
        "avg_price": 3800.0,
        "current_price": 3850.0,
        "unrealized_pnl": 500.0
      }
    ],
    "total_equity": 123456.78,
    "timestamp": "2026-06-19T10:30:00Z"
  }
}
```

### 3.3 订单频道 (`order`)

推送订单状态变化。

**订阅**：
```json
{
  "action": "subscribe",
  "channel": "order",
  "params": {
    "account_id": "sim001"
  }
}
```

**推送数据**：
```json
{
  "type": "order",
  "data": {
    "order_id": "ord_123456",
    "symbol": "rb2401.SHFE",
    "side": "buy",
    "quantity": 10,
    "price": 3800.0,
    "status": "filled",
    "filled_quantity": 10,
    "filled_price": 3800.0,
    "created_at": "2026-06-19T10:30:00Z",
    "updated_at": "2026-06-19T10:30:05Z"
  }
}
```

### 3.4 交易频道 (`trade`)

推送成交记录。

**订阅**：
```json
{
  "action": "subscribe",
  "channel": "trade",
  "params": {
    "account_id": "sim001"
  }
}
```

**推送数据**：
```json
{
  "type": "trade",
  "data": {
    "trade_id": "trd_123456",
    "order_id": "ord_123456",
    "symbol": "rb2401.SHFE",
    "side": "buy",
    "quantity": 10,
    "price": 3800.0,
    "commission": 50.0,
    "pnl": 0,
    "timestamp": "2026-06-19T10:30:05Z"
  }
}
```

### 3.5 信号频道 (`signal`)

推送策略信号。

**订阅**：
```json
{
  "action": "subscribe",
  "channel": "signal",
  "params": {
    "strategy_id": "trend_v1"
  }
}
```

**推送数据**：
```json
{
  "type": "signal",
  "data": {
    "strategy_id": "trend_v1",
    "symbol": "rb2401.SHFE",
    "signal_type": "breakout",
    "action": "buy",
    "price": 3800.0,
    "confidence": 0.85,
    "stop_loss": 3750.0,
    "target_price": 4000.0,
    "timestamp": "2026-06-19T10:30:00Z"
  }
}
```

### 3.6 风控频道 (`risk`)

推送风控事件。

**订阅**：
```json
{
  "action": "subscribe",
  "channel": "risk",
  "params": {
    "account_id": "sim001"
  }
}
```

**推送数据**：
```json
{
  "type": "risk",
  "data": {
    "event": "risk_rejected",
    "symbol": "rb2401.SHFE",
    "reason": "日内交易次数已达上限",
    "details": {
      "today_trades": 5,
      "max_daily_trades": 5
    },
    "timestamp": "2026-06-19T10:30:00Z"
  }
}
```

### 3.7 系统通知频道 (`system`)

推送系统通知。

**推送数据**：
```json
{
  "type": "system",
  "data": {
    "event": "service_started",
    "message": "服务已启动",
    "version": "5.2.0",
    "timestamp": "2026-06-19T10:30:00Z"
  }
}
```


## 四、错误码

| 错误码 | 说明 |
|--------|------|
| 10001 | 认证失败 |
| 10002 | 频道不存在 |
| 10003 | 订阅参数错误 |
| 10004 | 取消订阅失败 |


## 五、JavaScript 客户端示例

```javascript
// 连接 WebSocket
const ws = new WebSocket('ws://localhost:8000/ws?token=your_jwt_token');

// 连接成功
ws.onopen = function() {
    console.log('WebSocket 连接成功');

    // 订阅行情
    ws.send(JSON.stringify({
        action: 'subscribe',
        channel: 'quote',
        params: { symbol: 'rb2401.SHFE' }
    }));

    // 订阅持仓
    ws.send(JSON.stringify({
        action: 'subscribe',
        channel: 'position',
        params: { account_id: 'sim001' }
    }));
};

// 接收消息
ws.onmessage = function(event) {
    const data = JSON.parse(event.data);
    console.log('收到消息:', data);

    switch(data.type) {
        case 'quote':
            // 更新行情显示
            updateQuote(data.data);
            break;
        case 'position':
            // 更新持仓显示
            updatePosition(data.data);
            break;
        case 'order':
            // 更新订单状态
            updateOrder(data.data);
            break;
    }
};

// 断开连接
ws.onclose = function() {
    console.log('WebSocket 连接断开');
};

// 取消订阅
function unsubscribe(symbol) {
    ws.send(JSON.stringify({
        action: 'unsubscribe',
        channel: 'quote',
        params: { symbol: symbol }
    }));
}
```


## 六、Python 客户端示例

```python
import asyncio
import websockets
import json

async def connect_websocket():
    uri = "ws://localhost:8000/ws?token=your_jwt_token"

    async with websockets.connect(uri) as websocket:
        print("WebSocket 连接成功")

        # 订阅行情
        await websocket.send(json.dumps({
            "action": "subscribe",
            "channel": "quote",
            "params": {"symbol": "rb2401.SHFE"}
        }))

        # 接收消息
        async for message in websocket:
            data = json.loads(message)
            print(f"收到消息: {data}")

            if data["type"] == "quote":
                # 处理行情数据
                print(f"价格: {data['data']['price']}")

asyncio.run(connect_websocket())
```


## 七、注意事项

| 注意事项 | 说明 |
|----------|------|
| **连接保持** | 客户端需定期发送 Ping 保持连接，服务端默认 60 秒超时 |
| **重连机制** | 建议客户端实现自动重连，间隔建议 3-5 秒 |
| **订阅限制** | 单连接最多订阅 50 个品种 |
| **数据频率** | 行情数据推送频率为 1 秒/次 |
| **错误处理** | 连接异常时需重新认证 |

---
