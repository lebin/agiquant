# AgiQuant 量化交易系统 API 文档

**版本：V2.0**
**基础 URL：`http://your-server:8000/api/v1`**
**制定日期：2026年6月19日**


## 第一章：通用说明

### 1.1 请求格式
- 所有请求使用 **JSON** 格式
- `Content-Type: application/json`

### 1.2 响应格式
```json
{
  "code": 0,
  "message": "success",
  "data": {...},
  "timestamp": "2026-06-19T10:30:00Z"
}
```

### 1.3 错误响应
```json
{
  "code": 1001,
  "message": "参数错误：symbol 不能为空",
  "timestamp": "2026-06-19T10:30:00Z"
}
```

### 1.4 鉴权
- 使用 **Bearer Token** 鉴权
- `Authorization: Bearer {token}`


## 第二章：投资组合 API (`/portfolio`)

### 2.1 获取投资组合概览

**接口**：`GET /portfolio/summary`

**响应示例**：
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "initial_capital": 100000.0,
    "total_equity": 123456.78,
    "cash": 45678.90,
    "market_value": 77777.88,
    "unrealized_pnl": 23456.78,
    "realized_pnl": 1234.56,
    "total_return": 23.46,
    "positions_count": 3,
    "trade_count": 45
  }
}
```

### 2.2 获取权益曲线

**接口**：`GET /portfolio/equity`

**参数**：

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `days` | int | 否 | 获取最近 N 天数据（默认 30） |

**响应示例**：
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "dates": ["2024-01-01", "2024-01-02", ...],
    "values": [100000, 100500, 101200, ...]
  }
}
```

### 2.3 获取当前持仓

**接口**：`GET /portfolio/positions`

**响应示例**：
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "rb2401.SHFE": {
      "qty": 10,
      "avg_price": 3800.0,
      "current_price": 3850.0,
      "unrealized_pnl": 500.0,
      "last_update": "2024-01-15T14:30:00"
    }
  }
}
```

### 2.4 获取交易记录

**接口**：`GET /portfolio/trades`

**参数**：

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `limit` | int | 否 | 返回记录数量（默认 50） |
| `symbol` | string | 否 | 按品种筛选 |
| `start_date` | string | 否 | 开始日期 (YYYY-MM-DD) |
| `end_date` | string | 否 | 结束日期 (YYYY-MM-DD) |

### 2.5 手动刷新快照

**接口**：`POST /portfolio/refresh`


## 第三章：策略管理 API (`/strategy`)

### 3.1 获取所有策略

**接口**：`GET /strategy/list`

**响应示例**：
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "trend_v1": {
      "status": "running",
      "symbol": "rb2401.SHFE",
      "mode": "sim",
      "enabled": true,
      "type": "builtin",
      "params": {"stop_loss": 3, "pyramid_step": 5}
    }
  }
}
```

### 3.2 获取策略状态

**接口**：`GET /strategy/{strategy_id}/status`

### 3.3 启动策略

**接口**：`POST /strategy/{strategy_id}/start`

**响应示例**：
```json
{
  "code": 0,
  "message": "策略已启动",
  "data": {
    "strategy_id": "trend_v1",
    "status": "running"
  }
}
```

### 3.4 停止策略

**接口**：`POST /strategy/{strategy_id}/stop`

### 3.5 暂停策略

**接口**：`POST /strategy/{strategy_id}/pause`

### 3.6 恢复策略

**接口**：`POST /strategy/{strategy_id}/resume`

### 3.7 切换策略模式

**接口**：`POST /strategy/{strategy_id}/mode`

**请求体**：
```json
{
  "mode": "real"
}
```

### 3.8 获取策略参数

**接口**：`GET /strategy/{strategy_id}/params`

**参数**：

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `mode` | string | 否 | `sim` 或 `real`（默认 `sim`） |

### 3.9 更新策略参数

**接口**：`POST /strategy/{strategy_id}/params`

**请求体**：
```json
{
  "mode": "sim",
  "params": {
    "stop_loss": 4,
    "pyramid_step": 6
  }
}
```

### 3.10 获取策略插件列表

**接口**：`GET /strategy/plugins`

**响应示例**：
```json
{
  "code": 0,
  "message": "success",
  "data": [
    {
      "id": "gann_time_cycle",
      "name": "江恩时间周期策略",
      "version": "1.0",
      "author": "Zheng Lie Bin"
    }
  ]
}
```


## 第四章：回测 API (`/backtest`)

### 4.1 执行回测（VectorBT）

**接口**：`POST /backtest/run`

**请求体**：
```json
{
  "symbol": "rb2401.SHFE",
  "start_date": "2023-01-01",
  "end_date": "2023-12-31",
  "engine": "vectorbt",
  "params": {
    "stop_loss": 3,
    "pyramid_step": 5
  }
}
```

**响应示例**：
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "symbol": "rb2401.SHFE",
    "total_return": 23.45,
    "sharpe_ratio": 1.82,
    "max_drawdown": -8.23,
    "win_rate": 65.2,
    "total_trades": 42,
    "profit_factor": 1.78,
    "equity_curve": {
      "dates": ["2023-01-01", ...],
      "values": [100000, 100500, ...]
    }
  }
}
```

### 4.2 执行事件驱动回测

**接口**：`POST /backtest/event_driven`

**请求体**：
```json
{
  "symbol": "rb2401.SHFE",
  "start_date": "2023-01-01",
  "end_date": "2023-12-31",
  "frequency": "1d",
  "strategy_id": "gann_time_cycle",
  "params": {
    "stop_loss": 3
  }
}
```

### 4.3 执行回测对比

**接口**：`POST /backtest/compare`

**请求体**：
```json
{
  "symbol": "rb2401.SHFE",
  "start_date": "2023-01-01",
  "end_date": "2023-12-31",
  "param_groups": [
    {
      "id": "group_1",
      "params": {"stop_loss": 3, "pyramid_step": 5}
    },
    {
      "id": "group_2",
      "params": {"stop_loss": 5, "pyramid_step": 10}
    }
  ]
}
```


## 第五章：参数优化 API (`/optimizer`)

### 5.1 执行参数优化

**接口**：`POST /optimizer/run`

**请求体**：
```json
{
  "symbol": "rb2401.SHFE",
  "param_ranges": {
    "stop_loss": [2, 10],
    "pyramid_step": [5, 20]
  },
  "target_metric": "sharpe_ratio",
  "n_trials": 50,
  "start_date": "2023-01-01",
  "end_date": "2023-12-31"
}
```

**响应示例**：
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "best_params": {
      "stop_loss": 4,
      "pyramid_step": 8
    },
    "best_value": 1.92,
    "n_trials": 50
  }
}
```


## 第六章：配置管理 API (`/config`)

### 6.1 获取所有数据源信息

**接口**：`GET /config/sources`

**响应示例**：
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "builtin": {"data": true, "trade": false, "markets": ["futures", "stock"]},
    "tqsdk": {"data": true, "trade": true, "markets": ["futures"]}
  }
}
```

### 6.2 获取品种数据源

**接口**：`GET /config/data_source/{symbol}`

### 6.3 设置品种数据源

**接口**：`POST /config/data_source/{symbol}`

**请求体**：
```json
{
  "source_name": "tqsdk"
}
```

### 6.4 获取品种交易接口

**接口**：`GET /config/trading_source/{symbol}`

### 6.5 设置品种交易接口

**接口**：`POST /config/trading_source/{symbol}`

**请求体**：
```json
{
  "source_name": "ctp"
}
```


## 第七章：费用计算 API (`/fee`)

### 7.1 计算费用

**接口**：`POST /fee/calculate`

**请求体**：
```json
{
  "symbol": "rb2401.SHFE",
  "quantity": 10,
  "price": 3800.0,
  "side": "buy"
}
```

**响应示例**：
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "commission": 50.0,
    "margin": 38000.0,
    "total_cost": 50.0
  }
}
```


## 第八章：账户管理 API (`/accounts`)

### 8.1 列出所有账户

**接口**：`GET /accounts/`

### 8.2 获取指定账户

**接口**：`GET /accounts/{account_id}`

### 8.3 创建账户

**接口**：`POST /accounts/`

**请求体**：
```json
{
  "id": "real001",
  "name": "实盘账号",
  "type": "real",
  "broker": "CTP",
  "account_number": "12345678"
}
```

### 8.4 更新账户

**接口**：`PUT /accounts/{account_id}`

### 8.5 删除账户

**接口**：`DELETE /accounts/{account_id}`

### 8.6 同步账户资金

**接口**：`POST /accounts/{account_id}/sync/balance`

### 8.7 同步账户持仓

**接口**：`POST /accounts/{account_id}/sync/positions`


## 第九章：第三方配置 API (`/config/third_party`)

### 9.1 获取配置模板

**接口**：`GET /config/third_party/template/{source_type}`

### 9.2 列出配置

**接口**：`GET /config/third_party/list`

### 9.3 获取配置

**接口**：`GET /config/third_party/get/{source_type}/{config_name}`

### 9.4 更新配置

**接口**：`POST /config/third_party/update`

**请求体**：
```json
{
  "source_type": "tqsdk",
  "config_name": "default",
  "config_data": {
    "auth_type": "username+password",
    "username": "your_username",
    "password": "your_password"
  }
}
```

### 9.5 验证配置

**接口**：`POST /config/third_party/verify/{source_type}`


## 第十章：代码规范 API (`/symbol`)

### 10.1 解析内部代码

**接口**：`GET /symbol/parse/{symbol}`

### 10.2 获取品种类型

**接口**：`GET /symbol/type/{symbol}`

### 10.3 转换代码格式

**接口**：`GET /symbol/convert`

**参数**：

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `internal_symbol` | string | 是 | 内部代码 |
| `target` | string | 是 | `tqsdk` / `xtquant` / `vectorbt` |


## 第十一章：归因分析 API (`/attribution`)

### 11.1 获取完整归因报告

**接口**：`GET /attribution/report`

### 11.2 按品种归因

**接口**：`GET /attribution/by_symbol`

### 11.3 按信号类型归因

**接口**：`GET /attribution/by_signal_type`

### 11.4 按多空方向归因

**接口**：`GET /attribution/by_direction`


## 附录：状态码说明

| 状态码 | 说明 |
|--------|------|
| 200 | 请求成功 |
| 400 | 参数错误 |
| 401 | 未授权 |
| 403 | 禁止访问 |
| 404 | 资源不存在 |
| 500 | 服务器内部错误 |

---
