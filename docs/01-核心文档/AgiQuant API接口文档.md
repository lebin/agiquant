# AgiQuant API 接口文档

**版本：V1.0**
**制定日期：2026年6月27日**
**最后更新：2026年6月27日**
**项目名称：AgiQuant（吉宽）**
**系统版本：V5.3.0**

> 本文档为 AgiQuant 量化交易系统的完整 API 接口文档，包含所有端点的详细参数说明。
> 详细架构设计请参阅《AgiQuant 后端功能与接口说明书》。

---

## 第六章：API 接口详细文档

### 6.1 接口分类总览

#### 6.1.1 接口分类说明

| 分类 | 说明 | 认证方式 | 使用方 |
|------|------|----------|--------|
| **通用接口** | 所有端共享的业务接口 | JWT Token | Admin、App、小程序 |
| **App专用接口** | 移动端专用接口 | JWT Token / 无认证 | App、小程序 |
| **Admin专用接口** | 管理后台专用接口 | Django Session | Web管理后台 |
| **认证接口** | 登录/认证相关 | 无认证 / JWT Token | 所有端 |
| **WebSocket** | 实时通信 | 无认证 | 所有端 |

#### 6.1.2 通用请求头

| 请求头 | 说明 | 必填 |
|--------|------|:----:|
| `Authorization` | `Bearer {token}` | 是（除认证接口外） |
| `Content-Type` | `application/json` | 是（POST/PUT请求） |
| `Accept` | `application/json` | 否 |

#### 6.1.3 通用响应格式

**成功响应**：
```json
{
    "code": 0,
    "message": "success",
    "data": { ... }
}
```

**错误响应**：
```json
{
    "code": 10001,
    "message": "错误描述",
    "detail": "详细错误信息（可选）"
}
```

#### 6.1.4 错误码对照表

| 错误码 | 说明 | HTTP状态码 |
|:------:|------|:----------:|
| 0 | 成功 | 200 |
| 10001 | 参数错误 | 400 |
| 10002 | 未认证 | 401 |
| 10003 | 权限不足 | 403 |
| 10004 | 资源不存在 | 404 |
| 10005 | 数据冲突（乐观锁） | 409 |
| 10006 | 验证失败 | 422 |
| 10007 | 请求过于频繁 | 429 |
| 10008 | 服务器内部错误 | 500 |

### 6.2 认证接口

#### 6.2.1 App/小程序登录

**接口说明**：App/小程序用户登录，返回JWT Token。用户验证由Django统一管理。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/auth/login` |
| **方法** | POST |
| **认证** | 无 |
| **分类** | 认证接口 |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 | 示例 |
|------|------|:----:|------|------|
| `username` | string | ✅ | 用户名 | `"admin"` |
| `password` | string | ✅ | 密码 | `"123456"` |
| `device_id` | string | ❌ | 设备唯一标识 | `"device_001"` |

**请求示例**：
```json
{
    "username": "admin",
    "password": "123456",
    "device_id": "device_001"
}
```

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `token` | string | JWT Token，有效期30天 |
| `user_id` | integer | 用户ID |
| `username` | string | 用户名 |
| `is_staff` | boolean | 是否管理员 |
| `expires_in` | integer | 有效期（秒） |

**响应示例**：
```json
{
    "code": 0,
    "message": "登录成功",
    "data": {
        "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
        "user_id": 1,
        "username": "admin",
        "is_staff": true,
        "expires_in": 2592000
    }
}
```

**错误响应**：
```json
{
    "code": 10002,
    "message": "用户名或密码错误"
}
```

#### 6.2.2 刷新Token

**接口说明**：使用当前有效Token刷新，延长有效期。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/auth/refresh` |
| **方法** | POST |
| **认证** | JWT Token |
| **分类** | 认证接口 |

**请求参数**：无

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `token` | string | 新的JWT Token |
| `expires_in` | integer | 有效期（秒） |

**响应示例**：
```json
{
    "code": 0,
    "message": "刷新成功",
    "data": {
        "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
        "expires_in": 2592000
    }
}
```

#### 6.2.3 登出

**接口说明**：用户登出，使当前Token失效。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/auth/logout` |
| **方法** | POST |
| **认证** | JWT Token |
| **分类** | 认证接口 |

**请求参数**：无

**响应示例**：
```json
{
    "code": 0,
    "message": "登出成功"
}
```

### 6.3 通用业务接口

#### 6.3.1 投资组合概览

**接口说明**：获取当前投资组合的总资产、现金、持仓市值等概览信息。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/portfolio/summary` |
| **方法** | GET |
| **认证** | JWT Token |
| **分类** | 通用接口 |

**请求参数**：无

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `total_equity` | float | 总资产 |
| `cash` | float | 可用现金 |
| `market_value` | float | 持仓市值 |
| `unrealized_pnl` | float | 浮动盈亏 |
| `realized_pnl` | float | 已实现盈亏 |
| `total_return` | float | 总收益率（%） |
| `positions_count` | integer | 持仓品种数 |
| `trade_count` | integer | 交易次数 |

**响应示例**：
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "total_equity": 1234567.89,
        "cash": 666677.89,
        "market_value": 567890.00,
        "unrealized_pnl": 12345.67,
        "realized_pnl": 23456.78,
        "total_return": 23.45,
        "positions_count": 15,
        "trade_count": 42
    }
}
```

#### 6.3.2 权益曲线

**接口说明**：获取投资组合历史权益曲线数据。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/portfolio/equity` |
| **方法** | GET |
| **认证** | JWT Token |
| **分类** | 通用接口 |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 | 示例 |
|------|------|:----:|------|------|
| `days` | integer | ❌ | 查询天数（默认30天） | `90` |

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `dates` | array[string] | 日期列表 |
| `values` | array[float] | 权益值列表 |

**响应示例**：
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "dates": ["2026-01-01", "2026-01-02", "2026-01-03"],
        "values": [1000000.00, 1012000.00, 1025000.00]
    }
}
```

#### 6.3.3 持仓明细

**接口说明**：获取当前所有持仓明细。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/portfolio/positions` |
| **方法** | GET |
| **认证** | JWT Token |
| **分类** | 通用接口 |

**请求参数**：无

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `symbol` | string | 品种代码 |
| `qty` | float | 持仓数量 |
| `avg_price` | float | 持仓均价 |
| `current_price` | float | 当前价格 |
| `market_value` | float | 持仓市值 |
| `unrealized_pnl` | float | 浮动盈亏 |
| `pnl_pct` | float | 盈亏百分比 |

**响应示例**：
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "rb2501.SHFE": {
            "qty": 10,
            "avg_price": 3450.00,
            "current_price": 3500.00,
            "market_value": 35000.00,
            "unrealized_pnl": 500.00,
            "pnl_pct": 1.45
        },
        "cu2502.SHFE": {
            "qty": 5,
            "avg_price": 72000.00,
            "current_price": 72500.00,
            "market_value": 362500.00,
            "unrealized_pnl": 2500.00,
            "pnl_pct": 0.69
        }
    }
}
```

#### 6.3.4 策略列表

**接口说明**：获取所有内置策略列表（20个江恩策略）。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/strategy/list` |
| **方法** | GET |
| **认证** | JWT Token |
| **分类** | 通用接口 |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 | 示例 |
|------|------|:----:|------|------|
| `page` | integer | ❌ | 页码（默认1） | `1` |
| `page_size` | integer | ❌ | 每页数量（默认20） | `20` |
| `category` | string | ❌ | 策略类型筛选 | `"trend"` |
| `status` | string | ❌ | 状态筛选 | `"running"` |

**策略类型枚举**：
- `trend` - 趋势类
- `pattern` - 形态类
- `reversal` - 反转类
- `gann` - 江恩类
- `composite` - 综合类

**状态枚举**：
- `running` - 运行中
- `stopped` - 已停止
- `paused` - 暂停

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `id` | string | 策略ID（S01-S20） |
| `name` | string | 策略名称 |
| `category` | string | 策略类型 |
| `description` | string | 策略描述 |
| `status` | string | 运行状态 |
| `mode` | string | 运行模式（sim/real） |
| `signal_count` | integer | 今日信号数 |
| `win_rate` | float | 胜率（%） |
| `total_return` | float | 总收益率（%） |

**响应示例**：
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "total": 20,
        "page": 1,
        "page_size": 20,
        "items": [
            {
                "id": "s01_trend_follow",
                "name": "趋势跟随策略",
                "category": "trend",
                "description": "基于20日和50日移动平均线交叉",
                "status": "running",
                "mode": "sim",
                "signal_count": 5,
                "win_rate": 65.2,
                "total_return": 15.7
            }
        ]
    }
}
```

#### 6.3.5 启动策略

**接口说明**：启动指定的策略。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/strategy/{strategy_id}/start` |
| **方法** | POST |
| **认证** | JWT Token |
| **分类** | 通用接口 |

**路径参数**：

| 参数 | 类型 | 说明 | 示例 |
|------|------|------|------|
| `strategy_id` | string | 策略ID | `s01_trend_follow` |

**请求参数**：无

**响应示例**：
```json
{
    "code": 0,
    "message": "策略启动成功",
    "data": {
        "strategy_id": "s01_trend_follow",
        "status": "running"
    }
}
```

#### 6.3.6 停止策略

**接口说明**：停止指定的策略。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/strategy/{strategy_id}/stop` |
| **方法** | POST |
| **认证** | JWT Token |
| **分类** | 通用接口 |

**路径参数**：

| 参数 | 类型 | 说明 | 示例 |
|------|------|------|------|
| `strategy_id` | string | 策略ID | `s01_trend_follow` |

**请求参数**：无

**响应示例**：
```json
{
    "code": 0,
    "message": "策略已停止",
    "data": {
        "strategy_id": "s01_trend_follow",
        "status": "stopped"
    }
}
```

#### 6.3.7 策略实例列表

**接口说明**：获取当前用户的所有策略实例。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/strategy/instances` |
| **方法** | GET |
| **认证** | JWT Token |
| **分类** | 通用接口 |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 | 示例 |
|------|------|:----:|------|------|
| `page` | integer | ❌ | 页码（默认1） | `1` |
| `page_size` | integer | ❌ | 每页数量（默认20） | `20` |
| `status` | string | ❌ | 状态筛选 | `"active"` |
| `strategy_code` | string | ❌ | 策略代码筛选 | `"s01_trend_follow"` |

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `id` | integer | 实例ID |
| `name` | string | 实例名称 |
| `strategy_code` | string | 策略代码 |
| `symbols` | array[string] | 交易品种列表 |
| `parameters` | object | 策略参数 |
| `initial_capital` | float | 初始资金 |
| `status` | string | 状态（active/inactive） |
| `description` | string | 描述 |
| `created_at` | string | 创建时间 |
| `updated_at` | string | 更新时间 |

**响应示例**：
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "total": 15,
        "page": 1,
        "page_size": 20,
        "items": [
            {
                "id": 1,
                "name": "趋势_v1",
                "strategy_code": "s01_trend_follow",
                "symbols": ["rb2501.SHFE"],
                "parameters": {"fast": 10, "slow": 30},
                "initial_capital": 100000.00,
                "status": "active",
                "description": "趋势跟随策略实例",
                "created_at": "2026-01-01T10:00:00",
                "updated_at": "2026-01-15T14:30:00"
            }
        ]
    }
}
```

#### 6.3.8 创建策略实例

**接口说明**：创建新的策略实例。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/strategy/instances` |
| **方法** | POST |
| **认证** | JWT Token |
| **分类** | 通用接口 |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 | 示例 |
|------|------|:----:|------|------|
| `name` | string | ✅ | 实例名称 | `"趋势_v1"` |
| `strategy_code` | string | ✅ | 策略代码 | `"s01_trend_follow"` |
| `symbols` | array[string] | ✅ | 交易品种列表 | `["rb2501.SHFE"]` |
| `parameters` | object | ❌ | 策略参数 | `{"fast": 10, "slow": 30}` |
| `initial_capital` | float | ❌ | 初始资金（默认100000） | `100000.00` |
| `start_date` | string | ❌ | 回测开始日期 | `"2025-01-01"` |
| `end_date` | string | ❌ | 回测结束日期 | `"2025-12-31"` |
| `description` | string | ❌ | 描述 | `"趋势跟随策略实例"` |

**请求示例**：
```json
{
    "name": "趋势_v1",
    "strategy_code": "s01_trend_follow",
    "symbols": ["rb2501.SHFE"],
    "parameters": {"fast": 10, "slow": 30},
    "initial_capital": 100000.00,
    "description": "趋势跟随策略实例"
}
```

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `id` | integer | 实例ID |
| `message` | string | 创建结果消息 |

**响应示例**：
```json
{
    "code": 0,
    "message": "策略实例创建成功",
    "data": {
        "id": 16
    }
}
```

#### 6.3.9 K线数据

**接口说明**：获取品种的K线数据，支持17种周期。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/market/kline/{symbol}` |
| **方法** | GET |
| **认证** | JWT Token |
| **分类** | 通用接口 |

**路径参数**：

| 参数 | 类型 | 说明 | 示例 |
|------|------|------|------|
| `symbol` | string | 品种代码 | `rb2501.SHFE` |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 | 示例 |
|------|------|:----:|------|------|
| `period` | string | ❌ | K线周期（默认1d） | `"1d"` |
| `start_date` | string | ❌ | 开始日期 | `"2025-01-01"` |
| `end_date` | string | ❌ | 结束日期 | `"2025-12-31"` |
| `limit` | integer | ❌ | 返回条数（默认500） | `100` |

**支持的周期**：
```
tick, 1m, 3m, 5m, 15m, 30m, 45m, 1h, 2h, 4h, 6h, 12h, 1d, 1w, 1M, 3M, 1Y
```

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `symbol` | string | 品种代码 |
| `period` | string | K线周期 |
| `count` | integer | 数据条数 |
| `data` | array[object] | K线数据列表 |
| `data[].timestamp` | string | 时间戳 |
| `data[].open` | float | 开盘价 |
| `data[].high` | float | 最高价 |
| `data[].low` | float | 最低价 |
| `data[].close` | float | 收盘价 |
| `data[].volume` | float | 成交量 |
| `data[].amount` | float | 成交额 |

**响应示例**：
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "symbol": "rb2501.SHFE",
        "period": "1d",
        "count": 50,
        "data": [
            {
                "timestamp": "2026-01-01T00:00:00",
                "open": 3450.00,
                "high": 3520.00,
                "low": 3440.00,
                "close": 3500.00,
                "volume": 125000,
                "amount": 437500000.00
            }
        ]
    }
}
```

#### 6.3.10 Tick数据

**接口说明**：获取品种的最新实时行情快照。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/market/tick/{symbol}` |
| **方法** | GET |
| **认证** | JWT Token |
| **分类** | 通用接口 |

**路径参数**：

| 参数 | 类型 | 说明 | 示例 |
|------|------|------|------|
| `symbol` | string | 品种代码 | `rb2501.SHFE` |

**请求参数**：无

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `symbol` | string | 品种代码 |
| `price` | float | 最新价 |
| `bid_price` | float | 买一价 |
| `ask_price` | float | 卖一价 |
| `volume` | integer | 成交量 |
| `high` | float | 最高价 |
| `low` | float | 最低价 |
| `open` | float | 开盘价 |
| `close` | float | 收盘价 |
| `prev_close` | float | 前收盘价 |
| `change` | float | 涨跌额 |
| `change_pct` | float | 涨跌幅（%） |
| `timestamp` | string | 时间戳 |

**响应示例**：
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "symbol": "rb2501.SHFE",
        "price": 3850.00,
        "bid_price": 3849.00,
        "ask_price": 3851.00,
        "volume": 125000,
        "high": 3860.00,
        "low": 3840.00,
        "open": 3850.00,
        "close": 3850.00,
        "prev_close": 3845.00,
        "change": 5.00,
        "change_pct": 0.13,
        "timestamp": "2026-01-15T10:30:00"
    }
}
```

#### 6.3.11 品种列表

**接口说明**：获取所有可交易品种列表，支持分页和搜索。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/symbol/list` |
| **方法** | GET |
| **认证** | JWT Token |
| **分类** | 通用接口 |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 | 示例 |
|------|------|:----:|------|------|
| `keyword` | string | ❌ | 搜索关键词 | `"rb"` |
| `market` | string | ❌ | 市场类型 | `"futures"` |
| `page` | integer | ❌ | 页码（默认1） | `1` |
| `page_size` | integer | ❌ | 每页数量（默认20） | `20` |

**市场类型枚举**：
- `stock` - 股票
- `futures` - 期货
- `fund` - 基金
- `index` - 指数

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `symbol` | string | 品种代码 |
| `name` | string | 品种名称 |
| `type` | string | 品种类型 |
| `exchange` | string | 交易所 |
| `status` | string | 交易状态 |
| `last_price` | float | 最新价 |
| `change_pct` | float | 涨跌幅（%） |
| `volume` | integer | 成交量 |

**响应示例**：
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "total": 120,
        "page": 1,
        "page_size": 20,
        "items": [
            {
                "symbol": "rb2501.SHFE",
                "name": "螺纹钢",
                "type": "futures",
                "exchange": "SHFE",
                "status": "E",
                "last_price": 3850.00,
                "change_pct": 1.23,
                "volume": 125000
            }
        ]
    }
}
```

#### 6.3.12 创建订单

**接口说明**：创建新订单（限价单或市价单），支持幂等性。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/orders` |
| **方法** | POST |
| **认证** | JWT Token |
| **分类** | 通用接口 |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 | 示例 |
|------|------|:----:|------|------|
| `account_id` | string | ✅ | 账户ID | `"test_account"` |
| `symbol` | string | ✅ | 品种代码 | `"rb2501.SHFE"` |
| `side` | string | ✅ | 买卖方向 | `"buy"` |
| `type` | string | ✅ | 订单类型 | `"limit"` |
| `quantity` | float | ✅ | 交易数量 | `10` |
| `price` | float | 限价单必填 | 交易价格 | `3500.00` |
| `idempotent_key` | string | ❌ | 幂等键 | `"idem_xxx"` |

**side 枚举**：
- `buy` - 买入
- `sell` - 卖出

**type 枚举**：
- `limit` - 限价单
- `market` - 市价单

**请求示例**：
```json
{
    "account_id": "test_account",
    "symbol": "rb2501.SHFE",
    "side": "buy",
    "type": "limit",
    "quantity": 10,
    "price": 3500.00
}
```

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `id` | integer | 订单ID |
| `order_id` | string | 订单号 |
| `message` | string | 创建结果消息 |

**响应示例**：
```json
{
    "code": 0,
    "message": "订单创建成功",
    "data": {
        "id": 101,
        "order_id": "ORD20260115103001"
    }
}
```

#### 6.3.13 订单列表

**接口说明**：获取当前用户的订单列表，支持分页和筛选。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/orders` |
| **方法** | GET |
| **认证** | JWT Token |
| **分类** | 通用接口 |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 | 示例 |
|------|------|:----:|------|------|
| `page` | integer | ❌ | 页码（默认1） | `1` |
| `page_size` | integer | ❌ | 每页数量（默认20） | `20` |
| `status` | string | ❌ | 状态筛选 | `"pending"` |
| `symbol` | string | ❌ | 品种筛选 | `"rb2501.SHFE"` |
| `account_id` | string | ❌ | 账户筛选 | `"test_account"` |

**状态枚举**：
- `pending` - 待成交
- `partial` - 部分成交
- `filled` - 已成交
- `cancelled` - 已撤销
- `rejected` - 已拒绝

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `id` | integer | 订单ID |
| `order_id` | string | 订单号 |
| `account_id` | string | 账户ID |
| `symbol` | string | 品种代码 |
| `side` | string | 买卖方向 |
| `order_type` | string | 订单类型 |
| `quantity` | float | 委托数量 |
| `price` | float | 委托价格 |
| `filled_quantity` | float | 已成交数量 |
| `filled_price` | float | 成交均价 |
| `status` | string | 订单状态 |
| `created_at` | string | 创建时间 |
| `updated_at` | string | 更新时间 |

**响应示例**：
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "total": 50,
        "page": 1,
        "page_size": 20,
        "items": [
            {
                "id": 101,
                "order_id": "ORD20260115103001",
                "account_id": "test_account",
                "symbol": "rb2501.SHFE",
                "side": "buy",
                "order_type": "limit",
                "quantity": 10,
                "price": 3500.00,
                "filled_quantity": 0,
                "filled_price": 0,
                "status": "pending",
                "created_at": "2026-01-15T10:30:00",
                "updated_at": "2026-01-15T10:30:00"
            }
        ]
    }
}
```

#### 6.3.14 撤销订单

**接口说明**：撤销指定的待成交订单。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/orders/{order_id}/cancel` |
| **方法** | POST |
| **认证** | JWT Token |
| **分类** | 通用接口 |

**路径参数**：

| 参数 | 类型 | 说明 | 示例 |
|------|------|------|------|
| `order_id` | integer | 订单ID | `101` |

**请求参数**：无

**响应示例**：
```json
{
    "code": 0,
    "message": "订单已撤销"
}
```

#### 6.3.15 风控规则列表

**接口说明**：获取当前用户的所有风控规则。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/risk/rules` |
| **方法** | GET |
| **认证** | JWT Token |
| **分类** | 通用接口 |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 | 示例 |
|------|------|:----:|------|------|
| `page` | integer | ❌ | 页码（默认1） | `1` |
| `page_size` | integer | ❌ | 每页数量（默认20） | `20` |
| `rule_type` | string | ❌ | 规则类型筛选 | `"position_limit"` |

**规则类型枚举**：
- `position_limit` - 仓位限制
- `max_order_value` - 单笔最大金额
- `daily_max_loss` - 每日最大亏损
- `trade_frequency_limit` - 交易频率限制
- `blacklist` - 黑名单管理
- `stop_loss_profit` - 止损止盈

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `id` | integer | 规则ID |
| `name` | string | 规则名称 |
| `rule_type` | string | 规则类型 |
| `parameters` | object | 规则参数 |
| `is_active` | boolean | 是否启用 |
| `priority` | integer | 优先级 |
| `description` | string | 描述 |
| `version` | integer | 乐观锁版本号 |
| `created_at` | string | 创建时间 |
| `updated_at` | string | 更新时间 |

**响应示例**：
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "total": 5,
        "page": 1,
        "page_size": 20,
        "items": [
            {
                "id": 1,
                "name": "单笔限制",
                "rule_type": "max_order_value",
                "parameters": {"max_value": 1000000},
                "is_active": true,
                "priority": 10,
                "description": "单笔订单金额不超过100万",
                "version": 1,
                "created_at": "2026-01-01T10:00:00",
                "updated_at": "2026-01-01T10:00:00"
            }
        ]
    }
}
```

#### 6.3.16 创建风控规则

**接口说明**：创建新的风控规则。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/risk/rules` |
| **方法** | POST |
| **认证** | JWT Token |
| **分类** | 通用接口 |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 | 示例 |
|------|------|:----:|------|------|
| `name` | string | ✅ | 规则名称 | `"仓位限制"` |
| `rule_type` | string | ✅ | 规则类型 | `"position_limit"` |
| `parameters` | object | ✅ | 规则参数 | `{"max_position_ratio": 0.8}` |
| `priority` | integer | ❌ | 优先级（默认0） | `20` |
| `description` | string | ❌ | 描述 | `"总仓位不超过80%"` |

**请求示例**：
```json
{
    "name": "仓位限制",
    "rule_type": "position_limit",
    "parameters": {"max_position_ratio": 0.8},
    "priority": 20,
    "description": "总仓位不超过80%"
}
```

**响应示例**：
```json
{
    "code": 0,
    "message": "风控规则创建成功",
    "data": {
        "id": 6
    }
}
```

#### 6.3.17 因子列表

**接口说明**：获取所有因子列表（33个内置因子 + 自定义因子）。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/factor/list` |
| **方法** | GET |
| **认证** | JWT Token |
| **分类** | 通用接口 |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 | 示例 |
|------|------|:----:|------|------|
| `category` | string | ❌ | 分类筛选 | `"technical"` |

**分类枚举**：
- `technical` - 技术面
- `fundamental` - 基本面
- `custom` - 自定义

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `name` | string | 因子名称 |
| `category` | string | 分类 |
| `description` | string | 描述 |
| `params_schema` | object | 参数定义 |
| `is_builtin` | boolean | 是否内置 |

**响应示例**：
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "total": 33,
        "categories": {
            "technical": 17,
            "fundamental": 16,
            "custom": 0
        },
        "items": [
            {
                "name": "RSI",
                "category": "technical",
                "description": "相对强弱指标",
                "params_schema": {"period": 14},
                "is_builtin": true
            },
            {
                "name": "ROE",
                "category": "fundamental",
                "description": "净资产收益率",
                "params_schema": {},
                "is_builtin": true
            }
        ]
    }
}
```

#### 6.3.18 因子评估

**接口说明**：评估因子的有效性（IC/IR/分组收益）。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/factor/evaluate` |
| **方法** | POST |
| **认证** | JWT Token |
| **分类** | 通用接口 |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 | 示例 |
|------|------|:----:|------|------|
| `factor_name` | string | ✅ | 因子名称 | `"RSI"` |
| `symbol` | string | ✅ | 品种代码 | `"rb2501.SHFE"` |
| `start_date` | string | ✅ | 开始日期 | `"2025-01-01"` |
| `end_date` | string | ✅ | 结束日期 | `"2025-12-31"` |
| `params` | object | ❌ | 因子参数 | `{"period": 14}` |
| `period` | integer | ❌ | 预测窗口（默认5） | `5` |

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `factor_name` | string | 因子名称 |
| `ic_rank` | float | 秩相关系数IC |
| `ic_pearson` | float | 皮尔逊相关系数IC |
| `group_returns` | object | 分组收益（5组） |
| `is_monotonic` | boolean | 是否单调 |
| `signal_count` | integer | 有效信号数量 |

**响应示例**：
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "factor_name": "RSI",
        "ic_rank": 0.12,
        "ic_pearson": 0.08,
        "group_returns": {
            "1": 1.2,
            "2": 0.8,
            "3": 0.3,
            "4": -0.2,
            "5": -0.8
        },
        "is_monotonic": true,
        "signal_count": 245
    }
}
```

#### 6.3.19 执行回测

**接口说明**：执行策略回测（VectorBT引擎）。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/backtest/run` |
| **方法** | POST |
| **认证** | JWT Token |
| **分类** | 通用接口 |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 | 示例 |
|------|------|:----:|------|------|
| `symbol` | string | ✅ | 品种代码 | `"rb2501.SHFE"` |
| `start_date` | string | ✅ | 开始日期 | `"2025-01-01"` |
| `end_date` | string | ✅ | 结束日期 | `"2025-12-31"` |
| `params` | object | ❌ | 策略参数 | `{"fast": 5, "slow": 20}` |
| `strategy_id` | string | ❌ | 策略ID | `"s01_trend_follow"` |

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `task_id` | string | 回测任务ID |
| `result` | object | 回测结果 |
| `result.total_return` | float | 总收益率（%） |
| `result.sharpe_ratio` | float | 夏普比率 |
| `result.max_drawdown` | float | 最大回撤（%） |
| `result.win_rate` | float | 胜率（%） |
| `result.total_trades` | integer | 交易次数 |
| `result.equity_curve` | object | 权益曲线 |

**响应示例**：
```json
{
    "code": 0,
    "message": "回测完成",
    "data": {
        "task_id": "BT20260115103001",
        "result": {
            "total_return": 15.2,
            "annualized_return": 18.5,
            "sharpe_ratio": 1.82,
            "max_drawdown": -8.23,
            "win_rate": 62.5,
            "total_trades": 42,
            "equity_curve": {
                "2025-01-01": 100000,
                "2025-01-02": 100500,
                "2025-01-03": 101200
            }
        }
    }
}
```

### 6.4 App专用接口

#### 6.4.1 用户注册（App）

**接口说明**：App用户自助注册。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/app/register` |
| **方法** | POST |
| **认证** | 无 |
| **分类** | App专用 |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 | 示例 |
|------|------|:----:|------|------|
| `username` | string | ✅ | 用户名 | `"app_user"` |
| `password` | string | ✅ | 密码（至少6位） | `"password123"` |
| `email` | string | ❌ | 邮箱 | `"user@example.com"` |
| `phone` | string | ❌ | 手机号 | `"13800138000"` |

**响应示例**：
```json
{
    "code": 0,
    "message": "注册成功",
    "data": {
        "user_id": 100,
        "username": "app_user"
    }
}
```

#### 6.4.2 获取用户资料（App）

**接口说明**：获取当前App用户的资料信息。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/app/profile` |
| **方法** | GET |
| **认证** | JWT Token |
| **分类** | App专用 |

**请求参数**：无

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `user_id` | integer | 用户ID |
| `username` | string | 用户名 |
| `email` | string | 邮箱 |
| `phone` | string | 手机号 |
| `is_active` | boolean | 是否激活 |
| `created_at` | string | 注册时间 |

**响应示例**：
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "user_id": 100,
        "username": "app_user",
        "email": "user@example.com",
        "phone": "13800138000",
        "is_active": true,
        "created_at": "2026-01-15T10:00:00"
    }
}
```

#### 6.4.3 更新用户资料（App）

**接口说明**：更新App用户资料。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/app/profile` |
| **方法** | PUT |
| **认证** | JWT Token |
| **分类** | App专用 |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 | 示例 |
|------|------|:----:|------|------|
| `email` | string | ❌ | 邮箱 | `"new@example.com"` |
| `phone` | string | ❌ | 手机号 | `"13900139000"` |

**响应示例**：
```json
{
    "code": 0,
    "message": "更新成功"
}
```

### 6.5 Admin专用接口

Admin专用接口由 Django Admin 自动生成，通过 `/admin/` 路径访问。

#### 6.5.1 用户管理

| 方法 | 路径 | 功能 | 请求参数 |
|:----:|------|------|----------|
| GET | `/admin/auth/user/` | 用户列表 | `?q=搜索词` |
| POST | `/admin/auth/user/add/` | 创建用户 | `username`, `password`, `email`, `is_staff`, `is_superuser` |
| GET | `/admin/auth/user/{id}/change/` | 用户详情 | - |
| POST | `/admin/auth/user/{id}/change/` | 更新用户 | `username`, `email`, `is_staff`, `is_active` |
| POST | `/admin/auth/user/{id}/delete/` | 删除用户 | - |

#### 6.5.2 角色管理

| 方法 | 路径 | 功能 |
|:----:|------|------|
| GET | `/admin/auth/group/` | 角色列表 |
| POST | `/admin/auth/group/add/` | 创建角色 |
| GET | `/admin/auth/group/{id}/change/` | 角色详情 |
| POST | `/admin/auth/group/{id}/change/` | 更新角色 |
| POST | `/admin/auth/group/{id}/delete/` | 删除角色 |

#### 6.5.3 业务数据管理

所有业务数据管理通过 Django Admin 自动生成，支持：

| 功能 | 说明 |
|------|------|
| 列表展示 | 分页、排序、筛选 |
| 详情查看 | 完整字段展示 |
| 搜索 | 按指定字段搜索 |
| 创建 | 表单创建 |
| 编辑 | 表单编辑 |
| 删除 | 确认删除 |

**数据模型对应路径**：
- 策略实例：`/admin/agiquant/strategyinstance/`
- 订单：`/admin/agiquant/order/`
- 交易记录：`/admin/agiquant/trade/`
- 每日权益：`/admin/agiquant/dailyequity/`
- 持仓快照：`/admin/agiquant/position/`
- 资金账户：`/admin/agiquant/fundingaccount/`
- 回测任务：`/admin/agiquant/backtesttask/`
- 风控规则：`/admin/agiquant/riskrule/`
- 第三方配置：`/admin/agiquant/thirdpartyconfig/`
- 通知消息：`/admin/agiquant/notification/`
- 审计日志：`/admin/agiquant/auditlog/`


### 6.6 WebSocket 接口

#### 6.6.1 实时行情 WebSocket

**接口说明**：实时行情推送（10Hz），按需订阅。

| 项目 | 内容 |
|------|------|
| **连接地址** | `ws://localhost:8000/api/v1/ws/market/{symbol}` |
| **协议** | WebSocket |
| **认证** | 无（连接后自动订阅） |

**连接参数**：

| 参数 | 说明 | 示例 |
|------|------|------|
| `symbol` | 品种代码 | `rb2501.SHFE` |

**服务端推送消息**：

| 字段 | 类型 | 说明 |
|------|------|------|
| `type` | string | 消息类型（`market_data` / `heartbeat`） |
| `symbol` | string | 品种代码 |
| `data` | object | 行情数据 |
| `data.last_price` | float | 最新价 |
| `data.bid_price` | float | 买一价 |
| `data.ask_price` | float | 卖一价 |
| `data.volume` | integer | 成交量 |
| `data.high` | float | 最高价 |
| `data.low` | float | 最低价 |
| `data.open` | float | 开盘价 |
| `data.close` | float | 收盘价 |
| `data.timestamp` | string | 时间戳 |
| `timestamp` | string | 推送时间 |

**推送示例**：
```json
{
    "type": "market_data",
    "symbol": "rb2501.SHFE",
    "data": {
        "last_price": 3850.00,
        "bid_price": 3849.00,
        "ask_price": 3851.00,
        "volume": 125000,
        "high": 3860.00,
        "low": 3840.00,
        "open": 3850.00,
        "close": 3850.00,
        "timestamp": "2026-01-15T10:30:00.000"
    },
    "timestamp": "2026-01-15T10:30:00.100"
}
```

**客户端发送消息**：

```json
// 订阅其他品种
{"action": "subscribe", "symbol": "cu2502.SHFE"}

// 取消订阅
{"action": "unsubscribe", "symbol": "cu2502.SHFE"}
```

### 6.7 公开接口

#### 6.7.1 健康检查

**接口说明**：系统健康检查，不依赖任何认证。

| 项目 | 内容 |
|------|------|
| **路径** | `/health` |
| **方法** | GET |
| **认证** | 无 |
| **分类** | 公开接口 |

**请求参数**：无

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `status` | string | 状态（ok） |
| `version` | string | 系统版本 |

**响应示例**：
```json
{
    "status": "ok",
    "version": "5.3.0"
}
```

### 6.8 接口分类汇总表

| 模块 | 通用接口 | Admin专用 | App专用 | WebSocket | 公开 |
|------|:-------:|:---------:|:-------:|:---------:|:----:|
| 认证登录 | | | ✅ | | |
| Token刷新 | | | ✅ | | |
| 投资组合 | ✅ | | | | |
| 策略管理 | ✅ | | | | |
| 策略实例 | ✅ | | | | |
| 自定义策略 | ✅ | | | | |
| 行情数据 | ✅ | | | | |
| 品种管理 | ✅ | | | | |
| 回测分析 | ✅ | | | | |
| 订单管理 | ✅ | | | | |
| 持仓管理 | ✅ | | | | |
| 风控管理 | ✅ | | | | |
| 账户管理 | ✅ | | | | |
| 配置管理 | ✅ | | | | |
| 第三方配置 | ✅ | | | | |
| 因子管理 | ✅ | | | | |
| 策略导出 | ✅ | | | | |
| 参数优化 | ✅ | | | | |
| 归因分析 | ✅ | | | | |
| 报告生成 | ✅ | | | | |
| 通知管理 | ✅ | | | | |
| 费用计算 | ✅ | | | | |
| 用户管理 | | ✅ | | | |
| 角色管理 | | ✅ | | | |
| App注册 | | | ✅ | | |
| App资料管理 | | | ✅ | | |
| 实时行情 | | | | ✅ | |
| 健康检查 | | | | | ✅ |
| 审计日志 | ✅ | ✅ | | | |


