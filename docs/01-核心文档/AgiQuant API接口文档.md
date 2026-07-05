# AgiQuant API 接口文档

**版本：V3.0**
**制定日期：2026年6月27日**
**最后更新：2026年7月5日**
**项目名称：AgiQuant（吉宽）**
**系统版本：V5.3.0**

> 本文档为 AgiQuant 量化交易系统的完整 API 接口文档，包含所有端点的详细参数说明。
> 详细架构设计请参阅《AgiQuant 系统设计与需求规格说明书》和《AgiQuant 后端架构与核心模块说明书》。
> V2.1 已修正所有API路径，与源码实际路由完全一致。

---

## 一、接口总览

### 1.1 接口分类说明

| 分类 | 说明 | 认证方式 | 使用方 |
|------|------|----------|--------|
| **通用接口** | 所有端共享的业务接口 | JWT Token | Admin、App、小程序 |
| **App专用接口** | 移动端专用接口 | JWT Token / 无认证 | App、小程序 |
| **Admin专用接口** | 管理后台专用接口 | JWT Token | Vue3 Web管理后台 |
| **认证接口** | 登录/认证相关 | 无认证 / JWT Token | 所有端 |
| **WebSocket** | 实时通信 | 无认证 | 所有端 |
| **公开接口** | 无需认证的公开接口 | 无 | 监控/健康检查 |

### 1.2 通用请求头

| 请求头 | 说明 | 必填 |
|--------|------|:----:|
| `Authorization` | `Bearer {token}` | 是（除认证/公开接口外） |
| `Content-Type` | `application/json` | 是（POST/PUT请求） |
| `Accept` | `application/json` | 否 |

### 1.3 通用响应格式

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

### 1.4 错误码对照表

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
| 10009 | 服务不可用 | 503 |
| 10010 | 数据源不可用 | 503 |
| 10011 | 交易接口错误 | 502 |
| 10012 | 回测任务失败 | 500 |

### 1.5 API 端点总览（31个文件）

| API 文件 | 主要端点 | 说明 |
|----------|---------|------|
| `auth_api.py` | `/api/auth/*` | JWT 认证（登录/刷新/登出/验证码） |
| `admin_api.py` | `/admin/*` | ★ 管理后台（30+端点） |
| `v1_api.py` | `/api/v1/*` | API v1 路由聚合 |
| `dependencies.py` | - | FastAPI 依赖注入 |
| `portfolio_api.py` | `/api/v1/portfolio/*` | 投资组合 |
| `strategy_api.py` | `/api/v1/strategy/*` | 策略管理 |
| `strategy_instance_api.py` | `/api/v1/strategy/instances/*` | 策略实例 |
| `backtest_api.py` | `/api/v1/backtest/*` | 回测管理 |
| `backtest_engine_api.py` | `/api/v1/backtest/*` | 回测引擎（含V9.5回测、汇总统计、交易明细） |
| `ws_market_api.py` | `ws://.../ws/market/*` | WebSocket 实时行情 |
| `ws_trade_api.py` | `ws://.../ws/trade` | WebSocket 实时交易 |
| `ws_monitor_api.py` | `ws://.../ws/monitor` | WebSocket 实时监控 |
| `optimizer_api.py` | `/api/v1/optimizer/*` | 参数优化 |
| `attribution_api.py` | `/api/v1/attribution/*` | 归因分析 |
| `report_api.py` | `/api/v1/report/*` | 报告生成 |
| `market_api.py` | `/api/v1/market/*` | 行情数据（17种K线周期） |
| `ws_market_api.py` | `ws://.../ws/market/*` | WebSocket 行情 |
| `symbol_api.py` | `/api/v1/symbol/*` | 品种管理 |
| `symbol_search_api.py` | `/api/v1/symbol/search/*` | 品种搜索 |
| `order_api.py` | `/api/v1/orders/*` | 订单管理 |
| `position_api.py` | `/api/v1/positions/*` | 持仓管理 |
| `account_api.py` | `/api/v1/accounts/*` | 账户管理 |
| `risk_api.py` | `/api/v1/risk/*` | 风控管理 |
| `factor_api.py` | `/api/v1/factor/*` | 因子库 |
| `fee_api.py` | `/api/v1/fee/*` | 费用计算 |
| `config_api.py` | `/api/v1/config/*` | 配置管理 |
| `config_status_api.py` | `/api/v1/config/status/*` | 配置状态 |
| `third_party_config_api.py` | `/api/v1/third-party/*` | 第三方配置 |
| `notification_api.py` | `/api/v1/notification/*` | 消息通知 |
| `export_api.py` | `/api/v1/export/*` | 策略导出 |
| `audit_api.py` | `/api/v1/audit/*` | 审计日志 |
| `health_api.py` | `/health` | 健康检查 |

### 二、认证接口

#### 2.1 登录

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

#### 2.2 刷新Token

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

#### 2.3 登出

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

### 三、通用业务接口

#### 3.1 投资组合概览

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

#### 3.2 权益曲线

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

#### 3.3 持仓列表

**接口说明**：获取当前所有持仓明细。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/positions/list` |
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

#### 3.4 策略列表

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

#### 3.5 启动策略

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

#### 3.6 停止策略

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

#### 3.7 策略实例列表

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

#### 3.8 创建策略实例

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

#### 3.9 K线数据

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

#### 3.10 Tick数据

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

#### 3.11 品种列表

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

#### 3.12 创建订单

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

#### 3.13 订单列表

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

#### 3.14 撤销订单

**接口说明**：撤销指定的待成交订单。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/orders/{order_id}` |
| **方法** | DELETE |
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

#### 3.15 风控规则列表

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

#### 3.16 创建风控规则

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

#### 3.17 风控仪表盘（V9.5新增）

**接口说明**：获取风控仪表盘数据（N值、熔断状态、月度频率、盈亏比、板块敞口、绩效雷达图）。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/risk/dashboard` |
| **方法** | GET |
| **认证** | JWT Token |

**响应示例**：
```json
{
    "code": 0,
    "data": {
        "n_value": {"current": 100000, "ratio": 0.10, "is_reduced": false},
        "circuit_breaker": {"level": "normal", "account_dd": 0.0, "plan_dd": 0.0},
        "monthly_freq": {"count": 3, "max": 10},
        "sector_exposure": {},
        "performance_radar": {"total_score": 75}
    }
}
```

#### 3.18 强制提现检查（V9.5新增）

**接口说明**：检查是否需要强制提现。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/risk/withdrawal/check` |
| **方法** | POST |
| **认证** | JWT Token |

#### 3.19 因子列表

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

#### 3.18 因子评估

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

#### 3.19 执行回测

**接口说明**：创建并执行回测任务（VectorBT引擎）。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/backtest/tasks` |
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

#### 3.20 回测任务列表

**接口说明**：获取回测任务列表及状态。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/backtest/tasks` |
| **方法** | GET |
| **认证** | JWT Token |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|:----:|------|
| `page` | integer | ❌ | 页码 |
| `page_size` | integer | ❌ | 每页数量 |
| `status` | string | ❌ | 状态筛选（pending/running/completed/failed） |

#### 3.21 回测任务详情

**接口说明**：获取回测任务详细结果（含18项绩效指标和交易明细）。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/backtest/tasks/{task_id}` |
| **方法** | GET |
| **认证** | JWT Token |

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `task_id` | string | 任务ID |
| `status` | string | 任务状态 |
| `total_return` | float | 总收益率 |
| `annualized_return` | float | 年化收益率 |
| `sharpe_ratio` | float | 夏普比率 |
| `sortino_ratio` | float | 索提诺比率 |
| `calmar_ratio` | float | 卡尔玛比率 |
| `max_drawdown` | float | 最大回撤 |
| `win_rate` | float | 胜率 |
| `profit_factor` | float | 盈亏比 |
| `total_trades` | integer | 总交易次数 |
| `trades` | array | 交易明细列表 |
| `equity_curve` | object | 权益曲线 |

#### 3.21b V9.5 策略回测

**接口说明**：使用 V9.5 策略进行事件驱动回测，集成 TradePipeline 风控全链路。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/backtest/v95` |
| **方法** | POST |
| **认证** | JWT Token（可选） |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|:----:|------|
| `strategy_id` | string | ✅ | V9.5策略ID（如 `s_v95_long_rule1_support`） |
| `symbol` | string | ✅ | 品种代码（如 `rb2501`） |
| `start_date` | string | ✅ | 开始日期 YYYY-MM-DD |
| `end_date` | string | ✅ | 结束日期 YYYY-MM-DD |
| `initial_capital` | float | ❌ | 初始资金（默认100000） |
| `params` | object | ❌ | 策略参数 |

**支持的 V9.5 策略 ID**：

| 类别 | 策略ID | 名称 |
|------|--------|------|
| 做多 | `s_v95_long_rule1_support` | 规则1: 老底支撑买入 |
| 做多 | `s_v95_long_rule2_trend` | 规则2: 趋势确认买入 |
| 做多 | `s_v95_long_rule3_breakout` | 规则3: 突破回调买入 |
| 做多 | `s_v95_long_rule6_runaway` | 规则6: 脱缰野马 |
| 做多 | `s_v95_long_rule7_halfback` | 规则7: 50%回撤买入 |
| 做多 | `s_v95_long_rule8_double_bottom` | 规则8: 双底买入 |
| 做多 | `s_v95_long_rule9_exhaustion` | 规则9: 衰竭缺口 |
| 做空 | `s_v95_short_rule1_resistance` | 规则1: 老顶阻力卖出 |
| 做空 | `s_v95_short_rule2_trend` | 规则2: 趋势确认卖出 |
| 做空 | `s_v95_short_rule6_breakout` | 规则6: 突破追空 |
| 做空 | `s_v95_short_rule10_limit_reversal` | 规则10: 涨停反转 |
| 辅助 | `s_v95_volume` | 成交量确认 |
| 辅助 | `s_v95_market_strength` | 市场强弱4阶段 |

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `task_id` | string | 回测任务ID |
| `result.total_return` | float | 总收益率（%） |
| `result.annualized_return` | float | 年化收益率（%） |
| `result.final_equity` | float | 最终权益 |
| `result.total_trades` | integer | 总交易次数 |
| `result.orders` | array | 订单列表 |
| `result.pipeline_stats` | object | 风控管道统计 |

#### 3.21c V9.5 策略列表

**接口说明**：获取所有可用的 V9.5 策略。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/backtest/v95/strategies` |
| **方法** | GET |
| **认证** | 无 |

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `strategies` | array | 策略列表 |
| `strategies[].id` | string | 策略ID |
| `strategies[].name` | string | 策略名称 |
| `strategies[].short_id` | string | 短ID（不带s_前缀） |

#### 3.21d 回测汇总统计

**接口说明**：获取当前用户的回测汇总统计，包含专业量化分析指标。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/backtest/summary` |
| **方法** | GET |
| **认证** | 可选（JWT Token） |

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `overview` | object | 概览统计 |
| `overview.total_tasks` | integer | 总回测任务数 |
| `overview.total_trades` | integer | 总交易笔数 |
| `overview.completed_tasks` | integer | 已完成任务数 |
| `returns` | object | 收益指标 |
| `returns.total_return` | float | 累计总收益率（%） |
| `returns.avg_return` | float | 平均收益率（%） |
| `returns.median_return` | float | 收益率中位数（%） |
| `returns.std_return` | float | 收益率标准差（%） |
| `returns.best_return` | float | 最佳单次收益率（%） |
| `returns.worst_return` | float | 最差单次收益率（%） |
| `risk` | object | 风险指标 |
| `risk.avg_drawdown` | float | 平均最大回撤（%） |
| `risk.max_drawdown` | float | 历史最大回撤（%） |
| `risk.volatility` | float | 波动率（%） |
| `risk.sharpe_ratio` | float | 夏普比率（无风险利率3%） |
| `risk.sortino_ratio` | float | 索提诺比率 |
| `risk.calmar_ratio` | float | 卡玛比率（收益/回撤） |
| `trades` | object | 交易统计 |
| `trades.winning_trades` | integer | 盈利交易次数 |
| `trades.losing_trades` | integer | 亏损交易次数 |
| `trades.win_rate` | float | 胜率（%） |
| `trades.avg_profit` | float | 平均盈利金额 |
| `trades.avg_loss` | float | 平均亏损金额 |
| `trades.profit_loss_ratio` | float | 盈亏比 |
| `trades.max_profit` | float | 最大单笔盈利 |
| `trades.max_loss` | float | 最大单笔亏损 |
| `trades.expectancy` | float | 期望值（每笔交易预期收益） |
| `efficiency` | object | 效率指标 |
| `efficiency.return_drawdown_ratio` | float | 收益回撤比 |
| `efficiency.profit_factor` | float | 盈利因子 |
| `best_backtest` | object | 最佳回测记录 |
| `worst_backtest` | object | 最差回测记录 |
| `strategy_distribution` | array | 策略使用分布 |

**响应示例**：

```json
{
    "overview": {
        "total_tasks": 15,
        "total_trades": 128,
        "completed_tasks": 15
    },
    "returns": {
        "total_return": 78.5,
        "avg_return": 5.23,
        "median_return": 4.8,
        "std_return": 3.2,
        "best_return": 15.6,
        "worst_return": -2.3
    },
    "risk": {
        "avg_drawdown": 8.5,
        "max_drawdown": 12.3,
        "volatility": 3.2,
        "sharpe_ratio": 0.69,
        "sortino_ratio": 0.98,
        "calmar_ratio": 0.43
    },
    "trades": {
        "winning_trades": 72,
        "losing_trades": 56,
        "win_rate": 56.25,
        "avg_profit": 1250.0,
        "avg_loss": 800.0,
        "profit_loss_ratio": 1.56,
        "max_profit": 5000.0,
        "max_loss": -2500.0,
        "expectancy": 328.75
    },
    "efficiency": {
        "return_drawdown_ratio": 0.62,
        "profit_factor": 1.82
    },
    "best_backtest": {
        "task_id": "V9520260705120000ABC123",
        "symbol": "rb2501",
        "strategy_id": "s_v95_long_rule1_support",
        "total_return": 15.6,
        "sharpe_ratio": 1.2,
        "max_drawdown": -5.2
    },
    "strategy_distribution": [
        {"strategy_id": "s_v95_long_rule1_support", "count": 8},
        {"strategy_id": "s_v95_short_rule1_resistance", "count": 5}
    ]
}
```

**指标说明**：

| 指标 | 公式 | 说明 |
|------|------|------|
| 夏普比率 | (R - Rf) / σ | 衡量单位风险的超额收益 |
| 索提诺比率 | (R - Rf) / σd | 只考虑下行风险的夏普比率 |
| 卡玛比率 | R / MaxDD | 收益与最大回撤的比值 |
| 盈亏比 | AvgProfit / AvgLoss | 平均盈利与平均亏损的比值 |
| 期望值 | WinRate × AvgProfit - LossRate × AvgLoss | 每笔交易的预期收益 |
| 盈利因子 | GrossProfit / GrossLoss | 总盈利与总亏损的比值 |

#### 3.21e 回测交易明细查询

**接口说明**：查询回测交易明细列表，支持按任务ID、品种、方向筛选。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/backtest/trades` |
| **方法** | GET |
| **认证** | 可选（JWT Token） |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|:----:|------|
| `task_id` | string | ❌ | 按回测任务ID筛选 |
| `symbol` | string | ❌ | 按品种代码筛选 |
| `direction` | string | ❌ | 按交易方向筛选（long/short） |
| `page` | integer | ❌ | 页码（默认1） |
| `page_size` | integer | ❌ | 每页条数（默认20，最大100） |

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `total` | integer | 总记录数 |
| `page` | integer | 当前页码 |
| `page_size` | integer | 每页条数 |
| `items` | array | 交易明细列表 |
| `items[].trade_id` | string | 交易ID |
| `items[].task_id` | string | 回测任务ID |
| `items[].symbol` | string | 品种代码 |
| `items[].entry_date` | string | 开仓日期 |
| `items[].exit_date` | string | 平仓日期 |
| `items[].entry_price` | float | 开仓价格 |
| `items[].exit_price` | float | 平仓价格 |
| `items[].size` | float | 交易数量 |
| `items[].pnl` | float | 盈亏金额 |
| `items[].return_pct` | float | 收益率（%） |
| `items[].direction` | string | 交易方向（long/short） |

**响应示例**：

```json
{
    "total": 25,
    "page": 1,
    "page_size": 20,
    "items": [
        {
            "trade_id": "V95_abc123_def456",
            "task_id": "V9520260705120000ABC123",
            "symbol": "rb2501",
            "entry_date": "2025-01-15",
            "exit_date": "2025-01-20",
            "entry_price": 3500.0,
            "exit_price": 3600.0,
            "size": 10,
            "pnl": 1000.0,
            "return_pct": 2.86,
            "direction": "long"
        }
    ]
}
```

#### 3.21f 回测净值曲线

**接口说明**：获取回测任务的净值曲线数据，用于绘制净值走势图。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/backtest/equity/{task_id}` |
| **方法** | GET |
| **认证** | 可选（JWT Token） |

**路径参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|:----:|------|
| `task_id` | string | ✅ | 回测任务ID |

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `task_id` | string | 回测任务ID |
| `symbol` | string | 品种代码 |
| `strategy_id` | string | 策略ID |
| `dates` | array | 日期序列 |
| `equity` | array | 净值序列 |
| `daily_returns` | array | 每日收益率（%） |
| `metrics` | object | 关键绩效指标 |
| `metrics.initial_capital` | float | 初始资金 |
| `metrics.current_equity` | float | 当前净值 |
| `metrics.total_return` | float | 总收益率（%） |
| `metrics.annualized_return` | float | 年化收益率（%） |
| `metrics.max_drawdown` | float | 最大回撤（%） |
| `metrics.volatility` | float | 波动率（%） |
| `metrics.sharpe_ratio` | float | 夏普比率 |
| `metrics.trading_days` | integer | 交易天数 |

#### 3.22 参数优化

**接口说明**：执行策略参数优化（Optuna引擎）。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/optimizer/run` |
| **方法** | POST |
| **认证** | JWT Token |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|:----:|------|
| `strategy_id` | string | ✅ | 策略ID |
| `symbol` | string | ✅ | 品种代码 |
| `param_ranges` | object | ✅ | 参数搜索范围 |
| `trials` | integer | ❌ | 试验次数（默认100） |
| `objective` | string | ❌ | 优化目标（sharpe_ratio/max_return/min_drawdown） |

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `task_id` | string | 优化任务ID |
| `best_params` | object | 最优参数 |
| `best_score` | float | 最优得分 |
| `trials_history` | array | 试验历史 |

#### 3.23 归因分析

**接口说明**：查询 Brinson 绩效归因分析报告。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/attribution/report` |
| **方法** | POST |
| **认证** | JWT Token |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|:----:|------|
| `start_date` | string | ✅ | 开始日期 |
| `end_date` | string | ✅ | 结束日期 |
| `benchmark` | string | ❌ | 基准（默认沪深300） |

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `allocation_effect` | float | 配置效应 |
| `selection_effect` | float | 选择效应 |
| `interaction_effect` | float | 交互效应 |
| `total_excess_return` | float | 总超额收益 |

#### 3.24 报告生成

**接口说明**：生成交易/回测报告。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/report/generate` |
| **方法** | POST |
| **认证** | JWT Token |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|:----:|------|
| `report_type` | string | ✅ | 报告类型（daily/weekly/monthly/backtest） |
| `start_date` | string | ❌ | 开始日期 |
| `end_date` | string | ❌ | 结束日期 |
| `task_id` | string | ❌ | 回测任务ID（回测报告时使用） |

#### 3.25 通知列表

**接口说明**：获取系统通知消息。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/notification/list` |
| **方法** | GET |
| **认证** | JWT Token |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|:----:|------|
| `type` | string | ❌ | 类型筛选（system/strategy/risk/audit） |
| `is_read` | boolean | ❌ | 已读/未读筛选 |
| `page` | integer | ❌ | 页码 |

#### 3.26 审计日志

**接口说明**：查询操作审计日志。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/audit/logs` |
| **方法** | GET |
| **认证** | JWT Token |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|:----:|------|
| `user_id` | string | ❌ | 用户筛选 |
| `module` | string | ❌ | 模块筛选 |
| `action` | string | ❌ | 操作类型 |
| `start_date` | string | ❌ | 开始日期 |
| `end_date` | string | ❌ | 结束日期 |
| `page` | integer | ❌ | 页码 |

#### 3.27 策略导出

**接口说明**：导出策略配置（JSON格式）。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/export/strategy` |
| **方法** | POST |
| **认证** | JWT Token |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|:----:|------|
| `format` | string | ❌ | 导出格式（默认json） |

#### 3.28 品种搜索

**接口说明**：智能品种搜索（模糊匹配/自动补全）。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/symbol-search/search` |
| **方法** | GET |
| **认证** | JWT Token |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|:----:|------|
| `q` | string | ✅ | 搜索关键词 |
| `market` | string | ❌ | 市场类型 |
| `limit` | integer | ❌ | 返回数量（默认10） |

#### 3.29 费用计算

**接口说明**：计算交易费用（手续费/滑点/印花税）。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/fee/calculate` |
| **方法** | POST |
| **认证** | JWT Token |

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|:----:|------|
| `symbol` | string | ✅ | 品种代码 |
| `price` | float | ✅ | 交易价格 |
| `quantity` | float | ✅ | 交易数量 |
| `side` | string | ✅ | 买卖方向 |
| `account_mode` | string | ❌ | 账户模式（sim/real） |

### 四、App专用接口

#### 4.1 用户注册

**接口说明**：用户自助注册（使用统一认证接口）。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/auth/register` |
| **方法** | POST |
| **认证** | 无 |
| **分类** | 认证接口 |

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

#### 4.2 获取用户资料

**接口说明**：获取当前用户的资料信息。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/auth/me` |
| **方法** | GET |
| **认证** | JWT Token |
| **分类** | 认证接口 |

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

#### 4.3 更新用户资料

**接口说明**：更新App用户资料。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/auth/me` |
| **方法** | PUT |
| **认证** | JWT Token |
| **分类** | 认证接口 |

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

### 五、Admin 管理后台接口

管理后台 API 由 `src/api/admin_api.py` 提供，Vue3 SPA 通过 `/api/v1/admin/*` 路径访问，使用 JWT Token 认证。

#### 5.1 仪表盘统计

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/admin/dashboard/stats` |
| **方法** | GET |
| **认证** | JWT Token |
| **说明** | 获取仪表盘概览数据（账户总览、今日收益、持仓统计等） |
| **分类** | Admin专用 |
| **使用方** | Vue3 Web管理后台 |

#### 5.2 用户管理

| 方法 | 路径 | 功能 |
|:----:|------|------|
| GET | `/api/auth/users` | 用户列表 |
| POST | `/api/v1/admin/users` | 创建用户 |
| PUT | `/api/v1/admin/users/{id}` | 更新用户 |
| DELETE | `/api/v1/admin/users/{id}` | 删除用户 |

#### 5.3 角色权限管理

| 方法 | 路径 | 功能 |
|:----:|------|------|
| GET | `/api/v1/admin/roles` | 角色列表 |
| POST | `/api/v1/admin/roles` | 创建角色 |
| PUT | `/api/v1/admin/roles/{id}` | 更新角色 |
| DELETE | `/api/v1/admin/roles/{id}` | 删除角色 |

#### 5.4 数据源管理

| 方法 | 路径 | 功能 |
|:----:|------|------|
| GET | `/api/v1/admin/datasource/list` | 数据源列表（含健康状态） |
| POST | `/api/v1/admin/datasource/{name}/check` | 健康检查 |
| POST | `/api/v1/admin/datasource/{name}/enable` | 启用数据源 |
| POST | `/api/v1/admin/datasource/{name}/disable` | 禁用数据源 |
| PUT | `/api/v1/admin/datasource/{name}/config` | 保存数据源配置 |

#### 5.5 交易接口管理

| 方法 | 路径 | 功能 |
|:----:|------|------|
| GET | `/api/v1/admin/trading-interface/list` | 交易接口列表 |
| POST | `/api/v1/admin/trading-interface-configs` | 创建接口配置 |
| PUT | `/api/v1/admin/trading-interface-configs/{id}` | 更新接口配置 |
| DELETE | `/api/v1/admin/trading-interface-configs/{id}` | 删除接口配置 |
| POST | `/api/v1/admin/trading-interface/{name}/check` | 测试连接 |

#### 5.6 策略实例管理

| 方法 | 路径 | 功能 |
|:----:|------|------|
| GET | `/api/v1/admin/strategy/instances` | 策略实例列表 |
| POST | `/api/v1/admin/strategy/instances` | 创建策略实例 |
| PUT | `/api/v1/admin/strategy/instances/{id}` | 更新策略实例 |
| DELETE | `/api/v1/admin/strategy/instances/{id}` | 删除策略实例 |

#### 5.7 回测任务管理

| 方法 | 路径 | 功能 |
|:----:|------|------|
| GET | `/api/v1/admin/backtest/tasks` | 回测任务列表 |
| GET | `/api/v1/admin/backtest/tasks/{id}` | 回测任务详情 |
| DELETE | `/api/v1/admin/backtest/tasks/{id}` | 删除回测任务 |

#### 5.8 AI 模型管理

| 方法 | 路径 | 功能 |
|:----:|------|------|
| GET | `/api/v1/admin/ai/models/external` | 外部AI模型列表 |
| POST | `/api/v1/admin/ai/models/external` | 添加外部模型 |
| DELETE | `/api/v1/admin/ai/models/external/{id}` | 删除外部模型 |

> **注意**：Kronos 是内嵌预测模型，属于内部功能模块，**不需要心跳检查**。此处仅管理外部 AI 模型（DeepSeek、OpenAI 等）。

#### 5.9 其他管理接口

| 方法 | 路径 | 功能 |
|:----:|------|------|
| GET | `/api/v1/audit/logs` | 审计日志列表 |
| GET | `/api/v1/admin/config/list` | 系统配置状态 |
| GET | `/api/v1/notification/list` | 通知消息列表 |
| POST | `/api/v1/notification/read` | 标记已读 |


### 六、WebSocket 接口

#### 6.1 实时行情 WebSocket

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

#### 6.2 实时交易 WebSocket

**接口说明**：交易信号、订单状态、持仓变动实时推送。

| 项目 | 内容 |
|------|------|
| **连接地址** | `ws://localhost:8000/api/v1/ws/trade` |
| **协议** | WebSocket |
| **认证** | 无（连接后自动订阅所有交易主题） |

**自动订阅主题**：
- `trade.signal` — 交易信号（新增/审批/拒绝）
- `trade.order` — 订单状态变更（成交/撤销）
- `trade.position` — 持仓变动

**服务端推送消息**：

| 字段 | 类型 | 说明 |
|------|------|------|
| `type` | string | 固定 `event` |
| `topic` | string | 事件主题 |
| `data` | object | 事件数据 |
| `timestamp` | string | 推送时间 |

**推送示例（新信号）**：
```json
{
    "type": "event",
    "topic": "trade.signal",
    "data": {
        "event": "new",
        "symbol": "rb2501",
        "action": "buy",
        "price": 3850.0,
        "strategy_id": "s_v95_long_rule1_support",
        "mode": "live_manual"
    },
    "timestamp": "2026-07-05T10:30:00"
}
```

**推送示例（订单成交）**：
```json
{
    "type": "event",
    "topic": "trade.order",
    "data": {
        "event": "filled",
        "symbol": "rb2501",
        "side": "buy",
        "quantity": 2,
        "price": 3850.0
    },
    "timestamp": "2026-07-05T10:30:01"
}
```

**客户端命令**：

```json
// 订阅特定主题
{"action": "subscribe", "topic": "trade.signal"}

// 取消订阅
{"action": "unsubscribe", "topic": "trade.order"}

// 心跳
{"action": "ping"}
```

#### 6.3 实时监控 WebSocket

**接口说明**：风控事件、策略状态、系统通知实时推送。

| 项目 | 内容 |
|------|------|
| **连接地址** | `ws://localhost:8000/api/v1/ws/monitor` |
| **协议** | WebSocket |
| **认证** | 无（连接后自动订阅所有监控主题） |

**自动订阅主题**：
- `risk.circuit_breaker` — 熔断状态变更
- `risk.alert` — 风控告警
- `risk.dashboard` — 仪表盘数据更新
- `monitor.strategy` — 策略状态变更
- `monitor.system` — 系统状态
- `notification` — 通知消息

**推送示例（熔断事件）**：
```json
{
    "type": "event",
    "topic": "risk.circuit_breaker",
    "data": {
        "level": "L1_BREAK",
        "account_dd": 0.12,
        "plan_dd": 0.08
    },
    "timestamp": "2026-07-05T10:30:00"
}
```

**客户端命令**：

```json
// 订阅通配符（所有风控主题）
{"action": "subscribe", "topic": "risk.*"}

// 订阅特定主题
{"action": "subscribe", "topic": "monitor.strategy"}
```

### 七、公开接口

#### 7.1 健康检查

**接口说明**：系统健康检查，不依赖任何认证。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/health/` |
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

### 七B、仿真/实盘净值曲线 API

#### 3.23f 仿真/实盘净值曲线

**接口说明**：获取仿真或实盘交易计划的净值曲线数据。

| 项目 | 内容 |
|------|------|
| **路径** | `/api/v1/strategy/equity/{plan_id}` |
| **方法** | GET |
| **认证** | 可选（JWT Token） |

**路径参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|:----:|------|
| `plan_id` | string | ✅ | 交易计划ID |

**响应参数**：

| 参数 | 类型 | 说明 |
|------|------|------|
| `plan_id` | string | 交易计划ID |
| `plan_name` | string | 计划名称 |
| `mode` | string | 交易模式（simulation/live_auto/live_manual） |
| `status` | string | 计划状态 |
| `dates` | array | 日期序列 |
| `equity` | array | 净值序列 |
| `daily_returns` | array | 每日收益率（%） |
| `metrics` | object | 关键绩效指标 |
| `metrics.initial_capital` | float | 初始资金 |
| `metrics.current_equity` | float | 当前净值 |
| `metrics.total_return` | float | 总收益率（%） |
| `metrics.annualized_return` | float | 年化收益率（%） |
| `metrics.max_drawdown` | float | 最大回撤（%） |
| `metrics.volatility` | float | 波动率（%） |
| `metrics.trading_days` | integer | 交易天数 |

**响应示例**：

```json
{
    "plan_id": "SIM2026070513393305BF66",
    "plan_name": "仿真-s_v95_long_rule1_support-rb2501",
    "mode": "simulation",
    "status": "active",
    "dates": ["2026-06-05", "2026-06-06", "..."],
    "equity": [100000, 100500, "..."],
    "daily_returns": [0.5, "..."],
    "metrics": {
        "initial_capital": 100000,
        "current_equity": 102489,
        "total_return": 2.49,
        "annualized_return": 30.2,
        "max_drawdown": 8.07,
        "volatility": 14.75,
        "trading_days": 30
    }
}
```

### 八、接口分类汇总表

| 模块 | 通用接口 | Admin专用 | App专用 | WebSocket | 公开 |
|------|:-------:|:---------:|:-------:|:---------:|:----:|
| 认证登录 | | | ✅ | | |
| Token刷新 | | | ✅ | | |
| 登出 | | | ✅ | | |
| 仪表盘 | | ✅ | | | |
| 投资组合 | ✅ | | | | |
| 策略管理 | ✅ | ✅ | | | |
| 策略实例 | ✅ | ✅ | | | |
| 自定义策略 | ✅ | | | | |
| 策略导出 | ✅ | | | | |
| 行情数据 | ✅ | | | | |
| 品种管理 | ✅ | | | | |
| 品种搜索 | ✅ | | | | |
| 回测执行 | ✅ | | | | |
| 回测任务 | ✅ | ✅ | | | |
| 参数优化 | ✅ | | | | |
| 归因分析 | ✅ | | | | |
| 报告生成 | ✅ | | | | |
| 订单管理 | ✅ | | | | |
| 持仓管理 | ✅ | | | | |
| 风控管理 | ✅ | | | | |
| 账户管理 | ✅ | | | | |
| 费用计算 | ✅ | | | | |
| 因子管理 | ✅ | | | | |
| 配置管理 | ✅ | ✅ | | | |
| 第三方配置 | ✅ | | | | |
| 通知管理 | ✅ | | | | |
| 审计日志 | ✅ | ✅ | | | |
| 数据源管理 | | ✅ | | | |
| 交易接口管理 | | ✅ | | | |
| AI模型管理 | | ✅ | | | |
| 用户管理 | | ✅ | | | |
| 角色管理 | | ✅ | | | |
| App注册 | | | ✅ | | |
| App资料管理 | | | ✅ | | |
| 实时行情 | | | | ✅ | |
| 实时交易 | | | | ✅ | |
| 实时监控 | | | | ✅ | |
| V9.5回测 | ✅ | | | | |
| 健康检查 | | | | | ✅ |


