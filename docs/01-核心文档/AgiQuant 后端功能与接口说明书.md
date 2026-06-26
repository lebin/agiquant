# AgiQuant 后端功能与接口说明书

**文档版本**：V1.1
**制定日期**：2026年6月26日
**最后更新**：2026年6月26日
**项目名称**：AgiQuant（吉宽）
**系统版本**：V5.3.0
**技术方案**：FastAPI + Django Admin（统一用户管理）


## 第一章：文档概述

### 1.1 文档定位

本文档全面、系统地阐述 AgiQuant 量化交易系统后端的功能模块、API 接口、核心业务流程和架构设计。基于 **FastAPI + Django Admin 统一用户管理**方案，后端业务逻辑保持不变，用户认证由 Django 统一管理。

本文档合并了以下核心文档的内容：
- 后端功能模块与核心业务流程说明书（主体框架）
- 后端功能设计说明书（补充设计细节）
- 后端接口详细说明书（完整 API 接口文档）
- 数据源与交易接口功能清单及配置使用说明（数据源配置与依赖安装）
- 本地K线数据使用规范（K线数据规范）
- 前后端功能清单与使用说明书（后端功能清单）

### 1.2 技术架构总览

| 组件 | 技术 | 说明 |
|------|------|------|
| **Web框架** | FastAPI | 高性能异步API框架 |
| **管理后台** | Django Admin + django-simpleui | 内部管理界面 |
| **ORM** | SQLAlchemy + Django ORM | 共用同一数据库 |
| **认证** | Django 统一用户管理 | Admin 用 Session，App 用 JWT |
| **部署** | 单服务（FastAPI 挂载 Django） | 统一端口 8000 |
| **数据处理** | Pandas/NumPy | K线数据处理 |
| **回测** | VectorBT | 向量化高速回测 |
| **优化** | Optuna | 贝叶斯参数优化 |
| **加密** | cryptography | AES-256-GCM |

### 1.3 访问地址

| 服务 | 地址 | 说明 |
|------|------|------|
| 管理后台 | `http://localhost:8000/admin` | Django Admin 管理界面 |
| 后端 API | `http://localhost:8000/api/v1` | REST API 服务 |
| API 文档 | `http://localhost:8000/docs` | FastAPI 自动生成 Swagger |
| WebSocket | `ws://localhost:8000/api/v1/ws/market` | 实时行情推送 |

### 1.4 默认账号

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 超级管理员 | admin | 123456 |
| 运营人员 | operator | 123456 |
| 只读观察员 | viewer | 123456 |

> **说明**：用户由 Django Admin 统一管理，可在 `/admin/auth/user/` 中创建和修改。


## 第二章：系统架构

### 2.1 分层架构

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                             用户层                                         │
│         Web控制台  │  手机App  │  小程序  │  第三方系统                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                             接入层                                         │
│              REST API (FastAPI)  │  WebSocket  │  统一认证                  │
├─────────────────────────────────────────────────────────────────────────────┤
│                             业务层                                         │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐             │
│  │ 策略引擎 │ │ 回测引擎 │ │ 执行引擎 │ │ 风控引擎 │ │ 分析引擎 │             │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘ └─────────┘             │
├─────────────────────────────────────────────────────────────────────────────┤
│                             数据层                                         │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐                         │
│  │ 数据源   │ │ 存储层   │ │ 缓存层   │ │ 因子库   │                         │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                             集成层                                         │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐                         │
│  │ 数据源   │ │ 交易接口 │ │ 通知渠道 │ │ AI模型   │                         │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                             Django Admin（内部管理）                       │
│  用户管理  │  角色管理  │  业务数据管理  │  系统监控                        │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 2.2 核心设计原则

| 原则 | 说明 |
|------|------|
| **懒加载** | 第三方适配器仅在首次调用时初始化 |
| **安全导入** | 缺少依赖包仅警告，不阻断系统启动 |
| **插件化** | 策略、数据源、交易接口均可插拔扩展 |
| **多租户隔离** | 所有数据表包含 `user_id`，用户数据完全隔离 |
| **统一用户管理** | Django 统一管理用户，FastAPI 通过 JWT 调用 Django 认证 |
| **乐观锁** | 关键资源使用 `version` 字段防并发 |


## 第三章：统一认证架构

### 3.1 认证架构图

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          统一认证架构                                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                    Django 用户表 (auth_user)                         │    │
│  │  唯一用户来源：Admin 用户 + App 用户                                │    │
│  │  username │ password │ is_active │ is_staff │ is_superuser         │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                    │                                        │
│              ┌─────────────────────┴─────────────────────┐                  │
│              ▼                                           ▼                  │
│  ┌───────────────────────────┐       ┌───────────────────────────────┐     │
│  │      Django Admin         │       │      FastAPI JWT 认证         │     │
│  │  Session + Cookie 认证    │       │  authenticate(username, pwd)  │     │
│  │  用户: 运营/管理员        │       │  用户: App/小程序/第三方      │     │
│  └───────────────────────────┘       └───────────────────────────────┘     │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 3.2 认证方式对比

| 接入端 | 认证方式 | 用户来源 | 说明 |
|--------|----------|----------|------|
| **Web (Admin)** | Django Session + Cookie | Django `auth_user` | 浏览器管理后台 |
| **App/小程序** | JWT Token | Django `auth_user` | 移动端 API 调用 |
| **第三方系统** | API Key（预留） | Django `auth_user` | 系统间集成 |

### 3.3 用户角色与权限

| 角色 | 权限范围 | 说明 |
|------|----------|------|
| **超级管理员** | `is_superuser=True`, `is_staff=True` | 所有权限 |
| **运营人员** | `is_staff=True` | 管理业务数据 |
| **只读观察员** | `is_staff=True`, 只读权限 | 仅查看数据 |
| **App 用户** | `is_staff=False`, `is_active=True` | 仅 App 访问 |


## 第四章：应用入口与配置层

### 4.1 应用入口（src/main.py）

**职责**：FastAPI 应用创建、路由注册、Django Admin 挂载

**核心逻辑**：
```python
# 1. 创建 FastAPI 应用
app = FastAPI(title="AgiQuant", version="5.3.0")

# 2. CORS 中间件
app.add_middleware(CORSMiddleware, ...)

# 3. 注册 API 路由
app.include_router(v1_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(ws_market_router, prefix="/api/v1")

# 4. ★ 挂载 Django Admin
app.mount("/admin", WSGIMiddleware(django_app))

# 5. 健康检查
@app.get("/health")
async def health_check(): ...
```

**访问路径**：
| 路径 | 说明 |
|------|------|
| `/admin` | Django Admin 管理后台 |
| `/api/v1/*` | FastAPI 业务 API |
| `/api/auth/*` | 认证 API（App/小程序登录） |
| `/health` | 健康检查 |

### 4.2 配置管理（src/config/）

| 文件 | 职责 | 核心配置项 |
|------|------|------------|
| `settings.py` | 环境变量加载 | 数据库、日志、策略参数、第三方API密钥 |
| `admin_settings.py` | Django Admin 配置 | Admin 数据库、密钥、认证配置 |
| `config_center.py` | 数据源/交易接口路由 | 按品种动态切换数据源 |
| `trading_hours.py` | 交易时段管理 | 各市场交易时段、节假日判断 |
| `fee_calculator.py` | 费用计算 | 股票佣金/印花税、期货手续费/保证金 |
| `futures_config_manager.py` | 期货配置 | 保证金率、手续费、合约乘数 |

### 4.3 环境变量配置（.env文件）

完整的`.env`配置示例：

```env
# ==================== 核心配置 ====================
AITRADING_MASTER_KEY=your_master_key_here
DATABASE_URL=sqlite:///data/trading.db
DATA_ROOT=data/
STRATEGY_PLUGIN_DIR=src/strategies

# ==================== 服务器配置 ====================
SERVER_HOST=0.0.0.0
SERVER_PORT=8000

# ==================== 策略参数 ====================
INITIAL_CAPITAL=100000.0
MAX_RISK_PER_TRADE=0.05
STOP_LOSS_POINTS=3
MAX_DAILY_TRADES=5
MAX_DAILY_LOSS=5000.0
SIGNAL_CONFIRMATION_BARS=2
ORDER_TIMEOUT_SECONDS=30
MAX_RETRIES=3

# ==================== 日志配置 ====================
LOG_LEVEL=INFO

# ==================== 掘金量化 (token认证) ====================
GM_TOKEN=your_gm_token_here

# ==================== AI配置 ====================
USE_AI_CONFIRM=false
AI_MODEL_TYPE=sklearn
AI_CLASSIFIER_TYPE=random_forest

# ==================== TqSdk配置 ====================
TQ_USERNAME=your_tq_username
TQ_PASSWORD=your_tq_password
TQ_SIM_MODE=true

# ==================== miniQMT配置 ====================
XT_ACCOUNT_ID=your_xt_account_id
XT_PASSWORD=your_xt_password

# ==================== CTP配置 ====================
CTP_TD_ADDRESS=180.168.146.187:10100
CTP_MD_ADDRESS=180.168.146.187:10110
CTP_BROKER_ID=your_broker_id
CTP_USER_ID=your_user_id
CTP_PASSWORD=your_password
CTP_APP_ID=your_app_id
CTP_AUTH_CODE=your_auth_code

# ==================== Tushare配置 ====================
TUSHARE_TOKEN=your_tushare_token
```

### 4.4 依赖包安装

#### 最小安装（仅内置数据源）

```bash
pip install fastapi uvicorn sqlalchemy pandas numpy loguru cryptography
```

#### 完整安装

```bash
pip install -r requirements.txt
```

#### 按需安装

| 数据源/接口 | 安装命令 |
|-------------|----------|
| TqSdk | `pip install tqsdk>=3.7.1` |
| miniQMT | `pip install xtquant>=250516.1.1` |
| CTP | `pip install vnpy_ctp>=6.7.11` |
| MyQuant（掘金量化） | `pip install gm>=3.0.184` |
| JoinQuant | `pip install jqdatasdk>=1.0.0` |
| RiceQuant | `pip install rqdatac>=2.0.0` |
| Tushare | `pip install tushare>=1.4.0` |
| AKShare | `pip install akshare>=1.18.64` |
| 老虎证券 | `pip install tigeropen>=3.5.9` |
| 富途证券 | `pip install futu-api>=10.7.6708` |
| 盈透证券 | `pip install ib_insync>=0.9.86` |


## 第五章：API 接口层

### 5.1 API 模块总览（28个）

| 模块 | 文件 | 核心功能 |
|------|------|----------|
| 认证 | `auth_api.py` | JWT Token 认证（App/小程序） |
| 投资组合 | `portfolio_api.py` | 组合概览/权益曲线/持仓 |
| 策略管理 | `strategy_api.py` | 策略列表/启停/参数 |
| 策略实例 | `strategy_instance_api.py` | 实例CRUD/激活/回测 |
| 自定义策略 | `custom_strategy_api.py` | 在线编辑/验证/部署 |
| 配置管理 | `config_api.py` | 数据源/交易接口切换 |
| 配置状态 | `config_status_api.py` | 13数据源+8交易接口状态 |
| 第三方配置 | `third_party_config_api.py` | 加密配置管理 |
| 行情数据 | `market_api.py` | K线/分时/Tick数据 |
| WebSocket | `ws_market_api.py` | 实时行情推送 |
| 订单管理 | `order_api.py` | 创建/撤单/查询（幂等） |
| 持仓管理 | `position_api.py` | 持仓查询/同步 |
| 风控管理 | `risk_api.py` | 规则管理/熔断/监控 |
| 回测 | `backtest_api.py` | 回测执行/结果查询 |
| 参数优化 | `optimizer_api.py` | Optuna优化/组合优化 |
| 归因分析 | `attribution_api.py` | Brinson/品种/信号归因 |
| 报告生成 | `report_api.py` | 多格式报告/定时报告 |
| 通知管理 | `notification_api.py` | 消息列表/已读/配置 |
| 因子管理 | `factor_api.py` | 因子列表/评估/注册 |
| 审计日志 | `audit_api.py` | 日志查询/导出 |
| 健康检查 | `health_api.py` | 组件健康状态 |
| 策略导出 | `export_api.py` | JSON/Backtrader/vnpy/miniQMT |
| 账户管理 | `account_api.py` | 账户CRUD/同步余额/同步持仓 |
| 费用计算 | `fee_api.py` | 交易费用/保证金计算 |
| 品种管理 | `symbol_api.py` | 品种列表/搜索/统计 |
| 消息通知 | `notification_api.py` | 消息管理/配置 |
| 因子管理 | `factor_api.py` | 因子库管理 |
| 审计日志 | `audit_api.py` | 日志查询/导出 |

### 5.2 认证模块（auth_api.py）

**职责**：App/小程序 JWT Token 认证

**核心流程**：
```
App 登录 → 调用 Django authenticate() → 验证用户 → 生成 JWT Token → 返回
后续请求 → 携带 Bearer Token → 解析 JWT → 获取用户
```

**接口**：
| 方法 | 路径 | 说明 |
|:----:|------|------|
| POST | `/api/auth/login` | 用户登录，返回 JWT Token |
| POST | `/api/auth/refresh` | 刷新 Token |
| POST | `/api/auth/logout` | 用户登出 |

**用户验证**：
```python
from django.contrib.auth import authenticate

@router.post("/login")
async def app_login(username: str, password: str):
    user = authenticate(username=username, password=password)
    if not user:
        raise HTTPException(401, "用户名或密码错误")
    # 生成 JWT Token
    token = jwt.encode({"user_id": user.id, "username": user.username}, JWT_SECRET)
    return {"token": token}
```

### 5.3 WebSocket 行情模块（ws_market_api.py）

**功能**：
- 实时行情推送（10Hz）
- 按需订阅机制
- 断线自动重连

**订阅管理**：
```python
_subscribers: Dict[str, Set[WebSocket]]  # symbol → websocket集合
_push_tasks: Dict[str, asyncio.Task]     # symbol → 推送任务
```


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


## 第七章：回测引擎

### 7.1 模块总览

| 文件 | 说明 |
|------|------|
| `vectorbt_runner.py` | VectorBT向量化回测（高速） |
| `event_driven_engine.py` | 事件驱动回测（逐K线精准模拟） |
| `portfolio_backtest.py` | 组合回测（多品种权重优化） |
| `slippage_model.py` | 动态滑点模型 |
| `backtest_compare.py` | 多策略回测对比 |
| `data_loader.py` | 回测数据加载器 |
| `bar_generator.py` | K线生成器（17种周期） |
| `event_bus.py` | 事件总线 |
| `order_executor.py` | 模拟订单执行器 |
| `position_manager.py` | 模拟持仓管理器 |

### 7.2 回测指标

| 指标 | 说明 |
|------|------|
| 总收益率 | 回测期间总收益率 |
| 年化收益率 | 年化收益率 |
| 夏普比率 | 风险调整后收益 |
| 最大回撤 | 历史最大亏损幅度 |
| 胜率 | 盈利交易占比 |
| VaR | 在险价值 |
| CVaR | 条件在险价值 |
| 索提诺比率 | 只考虑下行风险 |
| 卡玛比率 | 年化收益/最大回撤 |

### 7.3 组合回测

**权重策略**：
- 等权重（Equal）
- 信号强度加权（Signal Weight）
- 风险平价（Risk Parity）
- 最大夏普（Max Sharpe）


## 第八章：策略引擎

### 8.1 20个内置策略

| 编号 | 策略名称 | 类型 |
|:----:|----------|------|
| S01 | TrendFollowStrategy | 趋势跟随 |
| S02 | TrendReversalStrategy | 趋势反转 |
| S03 | DoubleBottomStrategy | 双底交易 |
| S04 | BreakoutStrategy | 突破策略 |
| S05 | RDPTopStrategy | 顶部反转 |
| S06 | RDPBottomStrategy | 底部反转 |
| S07 | ExhaustionGapStrategy | 衰竭缺口 |
| S08 | FiftyPercentRetracementStrategy | 50%回调 |
| S09 | VolumeConfirmationStrategy | 成交量确认 |
| S10 | GannTimeCycleStrategy | 江恩时间周期 |
| S11 | GannAnglesStrategy | 江恩角度线 |
| S12 | SingleBottomStrategy | 单底买入 |
| S13 | TripleBottomStrategy | 三底买入 |
| S14 | PercentageRetracementStrategy | 百分比买卖 |
| S15 | ThreeWeekRuleStrategy | 三星期规则 |
| S16 | FiveSevenPointStrategy | 5/7点规则 |
| S17 | NewHighLowStrategy | 新高/新低追市 |
| S18 | SafestEntryStrategy | 最安全买卖点 |
| S19 | FastMarketStrategy | 快速市场价位 |
| S20 | ResonanceStrategy | 波动法则/共振 |

### 8.2 策略基类

```python
class BaseStrategy(ABC):
    STRATEGY_ID: str
    STRATEGY_NAME: str

    @abstractmethod
    def on_bar(self, bar: Bar) -> Optional[TradingSignal]:
        """K线事件处理 - 子类必须实现"""
        pass
```

### 8.3 信号检测器

| 检测方法 | 说明 |
|----------|------|
| `detect_top_reversal_day()` | 顶部反转信号日 |
| `detect_bottom_reversal_day()` | 底部反转信号日 |
| `detect_double_bottom()` | 双底形态 |
| `detect_breakout()` | 突破老顶 |
| `detect_exhaustion_gap()` | 衰竭缺口 |

### 8.4 多策略组合

| 模式 | 说明 |
|------|------|
| `PARALLEL` | 所有策略独立运行，加权综合 |
| `VOTING` | 多数一致才执行 |
| `MASTER_SLAVE` | 主策略定方向，从策略定仓位 |
| `HIERARCHICAL` | 根据市场状态选择主导策略 |


## 第九章：交易执行层

### 9.1 模块总览（9个执行器）

| 执行器 | 适用市场 | 下单 | 撤单 | 持仓 | 资金 | 穿透式监管 | 依赖包 |
|--------|---------|:---:|:---:|:---:|:---:|:---------:|--------|
| TqSdk | 国内期货 | ✅ | ✅ | ✅ | ✅ | ❌ | `tqsdk>=3.7.1` |
| CTP | 国内期货 | ✅ | ✅ | ✅ | ✅ | ✅ | `vnpy_ctp>=6.7.11` |
| XTQuant | 国内股票 | ✅ | ✅ | ✅ | ✅ | ❌ | `xtquant>=250516.1.1` |
| MyQuant | 国内股票/期货 | ✅ | ✅ | ✅ | ✅ | ❌ | `gm>=3.0.184` |
| 老虎证券 | 港股/美股 | ✅ | ✅ | ✅ | ❌ | ❌ | `tigeropen>=3.5.9` |
| 富途证券 | 港股/美股 | ✅ | ✅ | ✅ | ❌ | ❌ | `futu-api>=10.7.6708` |
| 盈透证券 | 全球市场 | ✅ | ✅ | ✅ | ✅ | ❌ | `ib_insync>=0.9.86` |
| 宽睿OES | 国内股票 | ✅ | ✅ | ✅ | ❌ | ❌ | 无（标准库） |

### 9.2 执行器工厂（executor_factory.py）

与数据源工厂采用相同的懒加载机制，按品种自动路由到对应的交易接口。

### 9.3 交易接口详细说明

#### 9.3.1 CTP 交易执行器

**功能说明**：
- 完整实现穿透式监管（支持`app_id`和`auth_code`）
- 使用`vnpy_ctp.api`的`vnctptd`模块
- 支持`CThostFtdcTraderApi`全部核心接口

**支持操作**：
- 下单：`ReqOrderInsert`
- 撤单：`ReqOrderAction`
- 持仓查询：`ReqQryInvestorPosition`
- 资金查询：`ReqQryTradingAccount`

#### 9.3.2 TqSdk 交易执行器

**功能说明**：
- 支持模拟交易（TqSim）和实盘交易（TqAccount）
- 基于`insert_order`接口实现下单
- 自动连接天勤量化服务器

#### 9.3.3 miniQMT 交易执行器

**功能说明**：
- 通过`xt_trader`模块实现完整的股票交易功能
- 支持`order_stock`和`cancel_order`
- 需要QMT客户端运行

#### 9.3.4 MyQuant 交易执行器

**功能说明**：
- 掘金量化交易接口，使用Token认证
- 支持股票、期货交易
- 支持模拟和实盘

#### 9.3.5 宽睿OES 交易执行器

**功能说明**：
- 基于TCP Socket直连
- 适合极速交易场景
- 仅支持股票交易
- 下单和撤单通过JSON协议通信

**配置方式**（代码中配置）：
```python
executor = OESExecutor(
    host="127.0.0.1",
    port=9000,
    user_id="your_user_id",
    password="your_password",
    account_id="your_account_id"
)
```

### 9.4 订单监控器

**核心功能**：
1. 监控待成交订单（每5秒检查）
2. 超时自动撤单（默认30秒）
3. 自动重发（最多3次）


## 第十章：风控管理

### 10.1 风控规则类型（6种）

| 规则类型 | 说明 | 参数 |
|----------|------|------|
| `position_limit` | 仓位限制 | `max_position_ratio`, `max_single_position` |
| `max_order_value` | 单笔最大金额 | `max_value` |
| `daily_max_loss` | 每日最大亏损 | `max_loss`, `max_loss_ratio` |
| `trade_frequency_limit` | 交易频率限制 | `max_trades`, `time_window` |
| `blacklist` | 黑名单管理 | `blacklist_symbols` |
| `stop_loss_profit` | 止损止盈 | `stop_loss_ratio`, `take_profit_ratio` |

### 10.2 熔断机制（4级）

| 级别 | 动作 |
|:----:|------|
| 预警 | 仅通知 |
| 限制 | 禁止新开仓 |
| 暂停 | 禁止所有交易 |
| 紧急 | 强制平仓 |

### 10.3 乐观锁并发控制

```sql
UPDATE risk_rules 
SET is_active = 1, version = version + 1
WHERE id = :id AND version = :version
```


## 第十一章：AI模块

### 11.1 模块总览

| 文件 | 说明 |
|------|------|
| `base_ai_model.py` | AI模型基类 |
| `sklearn_model.py` | scikit-learn模型（默认） |
| `lstm_model.py` | PyTorch LSTM（可选） |
| `kronos_adapter.py` | Kronos金融大模型适配器 |

### 11.2 信号预测流程

```
K线数据 → 特征工程 → 模型预测 → 信号转换 → 策略确认
```


## 第十二章：因子层

### 12.1 内置因子（33个）

**技术面因子（17个）**：
RSI, MACD, BOLL, ADX, ATR, CCI, KDJ, BIAS, DMI, TRIX, PSY, MOMENTUM, MFI, OBV, VOL_RATIO, BB_WIDTH, Aroon

**基本面因子（16个）**：
PE_TTM, PB, PS_TTM, PCF, PEG, ROE, ROA, GrossMargin, NetMargin, DebtRatio, RevenueGrowth, ProfitGrowth, MarketCap, FloatCap, FreeFloat, DividendYield

### 12.2 因子评估

| 指标 | 说明 |
|------|------|
| IC (Rank IC) | 因子值与未来收益的秩相关系数 |
| IC (Pearson) | 皮尔逊相关系数 |
| 分组收益 | 按因子值分5组的平均收益 |
| 单调性 | 分组收益是否单调 |


## 第十三章：通知层

### 13.1 支持的事件类型

| 事件 | 触发条件 |
|------|----------|
| `trade_filled` | 订单成交 |
| `trade_cancelled` | 订单撤销 |
| `risk_triggered` | 风控触发 |
| `strategy_started` | 策略启动 |
| `strategy_stopped` | 策略停止 |
| `system_alert` | 系统告警 |

### 13.2 支持的通知渠道

| 渠道 | 状态 | 说明 |
|------|:----:|------|
| 站内通知 | ✅ | 消息中心 |
| 企业微信 | ✅ | Webhook Markdown 消息 |
| 钉钉 | ✅ | Webhook + 签名支持 |
| 邮件 | ✅ | SMTP 异步发送 |
| 短信 | ✅ | 预留接口 |
| Webhook | ✅ | 自定义 Webhook |
| Telegram | ✅ | 预留接口 |


## 第十四章：存储层

### 14.1 数据库表清单（16张表）

| 表名 | 说明 |
|------|------|
| `orders` | 订单表 |
| `trades` | 交易记录表 |
| `positions` | 持仓快照表 |
| `daily_equity` | 每日权益表 |
| `funding_accounts` | 资金账户表 |
| `third_party_config` | 第三方配置表 |
| `strategy_instances` | 策略实例表 |
| `risk_rules` | 风控规则表 |
| `backtest_tasks` | 回测任务表 |
| `user_strategies` | 自定义策略表 |
| `factor_definitions` | 因子定义表 |
| `notifications` | 通知消息表 |
| `notification_configs` | 通知配置表 |
| `audit_logs` | 审计日志表 |
| `strategy_params` | 策略参数表 |
| `optimization_runs` | 优化运行记录表 |

### 14.2 数据库会话管理

**文件**：`src/core/storage/session.py`

```python
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI 依赖注入，提供数据库会话"""
    async with db_manager.get_async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
```


## 第十五章：Django Admin 集成

### 15.1 概述

Django Admin 作为 AgiQuant 的内部管理后台，提供用户管理、角色管理和业务数据管理功能。

### 15.2 目录结构

```
src/admin/
├── __init__.py
├── manage.py                      # Django 管理工具
├── apps.py                        # Django 应用配置
├── admin.py                       # Admin 注册（12个模型）
├── models.py                      # Django ORM 模型（与 FastAPI 共用数据库）
├── views.py                       # 自定义视图（39个视图/API函数）
├── config/
│   ├── __init__.py
│   ├── settings.py                # Django 配置（含 SimpleUI 品牌/LOGO）
│   ├── urls.py                    # URL 路由（59条路由）
│   └── wsgi.py                    # WSGI 入口
├── templates/                     # HTML 模板（17个文件）
│   ├── base_site.html
│   ├── dashboard.html
│   └── ...（共17个模板文件）
└── static/                        # 静态文件
    ├── css/
    │   └── custom.css
    ├── js/
    │   ├── dashboard.js
    │   └── kline.js
    └── img/
        ├── logo.png
        └── login_logo.png
```

### 15.3 管理功能

| 模块 | 功能 | 访问路径 |
|------|------|----------|
| 用户管理 | CRUD、角色分配 | `/admin/auth/user/` |
| 策略实例 | 查看、搜索、筛选 | `/admin/agiquant/strategyinstance/` |
| 订单管理 | 查看、搜索、筛选 | `/admin/agiquant/order/` |
| 交易记录 | 查看交易明细 | `/admin/agiquant/trade/` |
| 每日权益 | 查看权益曲线 | `/admin/agiquant/dailyequity/` |
| 持仓快照 | 查看持仓历史 | `/admin/agiquant/position/` |
| 资金账户 | CRUD | `/admin/agiquant/fundingaccount/` |
| 回测任务 | 查看回测记录 | `/admin/agiquant/backtesttask/` |
| 风控规则 | CRUD | `/admin/agiquant/riskrule/` |
| 审计日志 | 查看（只读） | `/admin/agiquant/auditlog/` |

### 15.4 数据共享

Django ORM 与 FastAPI SQLAlchemy 共用同一数据库：
- 表结构由 SQLAlchemy 定义（`src/core/storage/orm/models.py`）
- Django 模型与之对应（`src/admin/models.py`）
- 两者共用 `data/trading.db`


## 第十六章：安全设计

### 16.1 加密体系

```
主密钥 (AITRADING_MASTER_KEY)
    ↓ PBKDF2 (100000次迭代, Salt)
AES-256-GCM 密钥
    ↓ 加密
第三方配置 / 账户密码 / 自定义策略代码
```

### 16.2 认证体系

| 接入端 | 认证方式 | 用户来源 |
|--------|----------|----------|
| Web (Admin) | Django Session + Cookie | Django `auth_user` |
| App/小程序 | JWT Token | Django `auth_user` |
| 第三方 | API Key（预留） | Django `auth_user` |

### 16.3 多租户隔离

所有用户数据表包含 `user_id` 字段，API 查询强制添加 `user_id = current_user.id` 条件。


## 第十七章：扩展机制

### 17.1 新增数据源

```python
class NewDataSource(BaseDataSource):
    def get_history(self, ...): ...
    def get_full_tick(self, ...): ...

# 注册到工厂
_adapter_imports.append(('new_source', 'module.path', 'NewDataSource'))
```

### 17.2 新增策略插件

```python
class MyStrategy(BaseStrategy):
    STRATEGY_ID = "my_strategy"
    def on_bar(self, bar): ...

# 系统自动加载（PluginLoader）
```

### 17.3 新增通知渠道

```python
class NewNotifier(BaseNotifier):
    async def send(self, ...): ...

# 注册到网关
notification_gateway.register_notifier('new_channel', NewNotifier())
```


## 第十八章：性能优化

| 优化类型 | 实现方式 |
|----------|----------|
| 因子计算 | LRU Cache |
| 品种注册表 | 内存缓存 |
| 数据库查询 | SQLAlchemy 连接池 |
| 第三方适配器 | 懒加载 |
| 通知发送 | 异步并行 |


## 第十九章：核心业务流程

### 19.1 完整交易闭环

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                            完整交易闭环流程                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                    1. 行情获取 (Data Layer)                          │    │
│  │  数据源工厂 → 模拟/第三方数据源 → 实时行情WebSocket → K线数据缓存    │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                    │                                        │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                    2. 信号生成 (Strategy Layer)                      │    │
│  │  策略引擎 → 信号检测器 (RDP/双底/突破/缺口) → 信号确认器 → AI确认   │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                    │                                        │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                    3. 风控检查 (Risk Layer)                         │    │
│  │  仓位限制 → 单笔最大金额 → 每日亏损 → 交易频率 → 黑名单 → 熔断     │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                    │                                        │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                    4. 订单执行 (Execution Layer)                    │    │
│  │  执行器工厂 → TqSdk/CTP/XTQuant/IB → 订单路由 → 成交回报            │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                    │                                        │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                    5. 持仓管理 (Position Layer)                     │    │
│  │  持仓更新 → 盈亏计算 → 权益曲线 → 每日快照                          │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                    │                                        │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                    6. 绩效分析 (Analysis Layer)                     │    │
│  │  归因分析 → Brinson归因 → 风险指标 → 报告生成 → 通知推送             │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 19.2 策略生命周期

```
创建(实例化) → 配置(参数) → 激活(启动) → 运行(监控)
                    ↓              ↓            ↓
                 回测(验证)     实盘(模拟)   暂停(维护)
                                              ↓
                                           停止(退出)

状态流转: draft → verified → active → running → paused → stopped → inactive
```

### 19.3 数据流

```
外部数据源 → 数据源适配器 → 数据源工厂 → 策略引擎
(Tushare/    (标准化接口)    (自动路由)   (信号计算)
 AKShare/                         |
 TqSdk)                           ▼
                             订单
用户配置 → 配置中心 → 策略实例 → 执行器工厂 → 交易接口
(品种/参数) (路由管理)  (运行态)   (按品种路由) (CTP/TqSdk)
                              |
成交回报 → 订单管理 → 持仓管理 → 投资组合 → 数据库
(WebSocket) (状态更新)  (盈亏计算)  (权益汇总)  (持久化)
                              |
历史数据 → 回测引擎 → 绩效分析 → 报告生成 → 通知推送
(本地CSV)   (VectorBT)  (归因)     (PDF/Excel) (企微/钉钉/邮件)
```


## 第二十章：后端功能清单

### 20.1 总体完成度

| 模块类别 | 功能数量 | 状态 |
|---------|:--------:|:----:|
| 用户认证与权限 | 12项 | ✅ |
| 行情数据中心 | 15项 | ✅ |
| 策略管理体系 | 18项 | ✅ |
| 回测分析引擎 | 16项 | ✅ |
| 投资组合管理 | 10项 | ✅ |
| 交易执行系统 | 12项 | ✅ |
| 风险控制管理 | 14项 | ✅ |
| 账户管理系统 | 10项 | ✅ |
| 配置管理中心 | 12项 | ✅ |
| 报告中心 | 10项 | ✅ |
| 归因分析 | 8项 | ✅ |
| 系统监控运维 | 10项 | ✅ |
| 数据管理 | 8项 | ✅ |
| 消息通知 | 9项 | ✅ |
| 因子与指标库 | 12项 | ✅ |
| AI大模型集成 | 6项 | ✅ |
| 策略导出与互操作 | 8项 | ✅ |
| **总计** | **180项** | **✅ 100%** |

### 20.2 技术规格

#### 支持的K线周期（17种）

| 分类 | 周期 |
|------|------|
| 分笔 | tick |
| 分钟 | 1m, 3m, 5m, 15m, 30m, 45m |
| 小时 | 1h, 2h, 4h, 6h, 12h |
| 日线 | 1d |
| 周线 | 1w |
| 月线 | 1M |
| 季线 | 3M |
| 年线 | 1Y |

#### 订单状态

| 状态 | 说明 |
|------|------|
| 待成交 | 等待成交 |
| 部分成交 | 部分成交 |
| 已成交 | 全部成交 |
| 已撤销 | 用户撤销 |
| 已拒绝 | 风控拒绝 |


## 第二十一章：总结

| 能力 | 说明 |
|------|------|
| **数据层** | 16个数据源 + 17种K线周期 + 合规仿真 |
| **策略层** | 20个内置策略 + 自定义策略 + 多策略组合 |
| **回测层** | VectorBT + 事件驱动双引擎 + 组合回测 |
| **执行层** | 9个交易接口 + 订单幂等 + 超时监控 |
| **风控层** | 6种规则 + 4级熔断 + 乐观锁 |
| **因子层** | 33个内置因子 + IC/IR评估 |
| **通知层** | 7个渠道 + 事件驱动自动触发 |
| **管理层** | Django Admin + django-simpleui + RBAC |
| **接口层** | 28个API模块 + WebSocket实时行情 |

### 功能统计

| 类别 | 功能数 | 状态 |
|------|:------:|:----:|
| 后端 API | 80+ | ✅ |
| 管理页面 | 17 | ✅ |
| 策略实现 | 20 | ✅ |
| 数据源适配器 | 16 | ✅ |
| 交易执行器 | 9 | ✅ |
| 通知渠道 | 7 | ✅ |
| K线周期 | 17 | ✅ |
| 技术因子 | 17 | ✅ |
| 基本面因子 | 16 | ✅ |
| 风控规则 | 6 | ✅ |
| 熔断级别 | 4 | ✅ |
| 数据库表 | 16 | ✅ |


**文档结束**
