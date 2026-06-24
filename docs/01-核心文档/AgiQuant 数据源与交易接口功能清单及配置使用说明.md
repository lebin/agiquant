# AgiQuant 数据源与交易接口功能清单及配置使用说明

**版本**：V6.0
**更新日期**：2026年6月23日
**系统版本**：AgiQuant V5.3.0


## 第一章：概述

### 1.1 功能定位

AgiQuant 通过**数据源适配器**和**交易执行器**两套独立的接口体系，实现行情数据获取与交易执行的解耦。所有适配器采用**懒加载**机制，系统启动时不加载任何第三方依赖，仅在首次调用时才动态导入。

### 1.2 设计原则

| 原则 | 说明 |
|------|------|
| **懒加载** | 启动时仅加载内置数据源，第三方适配器首次调用时动态导入 |
| **安全导入** | 缺少依赖包仅输出警告，不影响核心功能运行 |
| **故障自动切换** | 数据源连接失败时自动回退到内置数据源 |
| **配置加密存储** | 所有API密钥、密码等敏感信息使用AES-256-GCM加密 |


## 第二章：数据源适配器

### 2.1 数据源总览

| 数据源 | 市场覆盖 | 历史K线 | 实时行情 | 健康检查 | 自动重连 | 依赖包 |
|--------|---------|:-------:|:-------:|:-------:|:-------:|--------|
| **内置数据源** | 国内期货、A股 | ✅ | ✅ 模拟/新浪腾讯 | ✅ | ✅ | 无 |
| **TqSdk** | 国内期货 | ✅ | ✅ | ✅ | ✅ | `tqsdk>=3.7.1` |
| **miniQMT** (xtquant) | 股票/基金/指数/期权 | ✅ | ✅ | ✅ | ✅ | `xtquant>=250516.1.1` |
| **CTP** | 国内期货 | ❌ | ✅ | ✅ | ✅ | `vnpy_ctp>=6.7.11` |
| **MyQuant** | 股票/基金/期货 | ✅ | ✅ | ✅ | ✅ | `gm>=3.0.184` |
| **JoinQuant** | 股票/期货/基金 | ✅ | ❌ | ✅ | ✅ | `jqdatasdk>=1.0.0` |
| **RiceQuant** | 股票/期货 | ✅ | ✅ | ✅ | ✅ | `rqdatac>=2.0.0` |
| **Tushare** | 股票/期货/基金 | ✅ | ⚠️ Pro版 | ✅ | ✅ | `tushare>=1.4.0` |
| **AKShare** | 股票/期货/基金 | ✅ | ✅ | ✅ | ✅ | `akshare>=1.18.64` |
| **TickFlow** | 股票/期货（高频） | ✅ | ✅ 需API Key | ✅ | ✅ | `tickflow>=0.1.0` |
| **老虎证券** (Tiger) | 港股/美股/A股 | ✅ | ✅ | ✅ | ✅ | `tigeropen>=3.5.9` |
| **富途证券** (Futu) | 港股/美股/A股/基金 | ✅ | ✅ | ✅ | ✅ | `futu-api>=10.7.6708` |
| **盈透证券** (IB) | 全球股票/期货/外汇/期权 | ✅ | ✅ | ✅ | ✅ | `ib_insync>=0.9.86` |
| **宽睿OES** | 国内股票（极速） | ❌ | ✅ | ✅ | ✅ | 无（标准库） |

### 2.2 数据源详细说明

#### 2.2.1 内置数据源 (BuiltinDataSource)

**功能说明**：
- 系统默认数据源，开箱即用，无需任何第三方账号
- 历史数据优先从本地CSV文件加载（遵循《本地K线数据使用规范》）
- 数据不存在时自动生成模拟数据
- 实时行情通过新浪API（期货）和腾讯API（股票）获取

**数据路径**：
```
{DATA_ROOT}/
├── code/d/                    # K线数据目录
│   ├── {exchange}/            # 交易所目录
│   │   └── {sub_dir}/         # 子目录
│   │       └── {symbol}_d.csv # K线数据文件
│   └── ...
├── last/                      # 最后交易日数据
│   └── lk_{exchange}_d.csv
├── base/                      # 映射文件目录
│   ├── stock_codes.csv        # 股票映射
│   ├── fund_codes.csv         # 基金映射
│   ├── future_config.csv      # 期货品种配置
│   └── zscodes.csv            # 指数映射
└── holidays.json              # 节假日数据
```

**适用场景**：
- 系统初次部署测试
- 无第三方数据源账号时使用
- 回测数据验证

---

#### 2.2.2 TqSdk（天勤量化）

**功能说明**：
- 支持国内期货的完整历史数据（含Tick和K线）
- 支持实时行情
- 支持模拟交易（TqSim）和实盘交易（TqAccount）

**配置方式**（`.env`文件）：
```env
# TqSdk配置
TQ_USERNAME=your_username
TQ_PASSWORD=your_password
TQ_SIM_MODE=true   # true=模拟盘, false=实盘
```

**使用示例**：
```python
from src.core.data.data_source_factory import data_source_factory
source = data_source_factory.get_data_source("rb2501.SHFE")
# 首次调用时会自动加载TqSdk适配器并认证
df = source.get_history("rb2501.SHFE", "1d", "2025-01-01", "2025-12-31")
```

---

#### 2.2.3 miniQMT（XTQuant）

**功能说明**：
- 迅投miniQMT接口，覆盖股票、基金、指数、期权
- 支持全推行情和完整的查询接口
- 支持股票交易（下单、撤单、持仓查询）

**配置方式**（`.env`文件）：
```env
# miniQMT配置
XT_ACCOUNT_ID=your_account_id
XT_PASSWORD=your_password
```

**注意事项**：
- 需要安装迅投QMT客户端并登录
- 资金账号需在QMT中开通

---

#### 2.2.4 CTP（综合交易平台）

**功能说明**：
- 使用`vnpy_ctp`独立封装（不依赖完整vnpy框架）
- 支持国内期货的实时行情订阅（通过`CThostFtdcMdApi`）
- 支持期货交易（下单、撤单、持仓查询、资金查询）
- 支持穿透式监管（`app_id`和`auth_code`）
- **历史数据需通过其他数据源获取**

**支持版本**：
| 版本 | 包名 | 说明 |
|------|------|------|
| 标准版 | `vnpy_ctp` | CTP标准版（>=6.7.11） |
| 穿透式测试版 | `vnpy_ctptest` | CTP穿透式测试版（>=6.7.2.1） |
| Mini版 | `vnpy_mini` | CTP Mini简化版（>=1.6.3.3） |

**配置方式**（`.env`文件）：
```env
# CTP配置
CTP_TD_ADDRESS=180.168.146.187:10100    # 交易前置地址
CTP_MD_ADDRESS=180.168.146.187:10110    # 行情前置地址
CTP_BROKER_ID=your_broker_id            # 经纪商代码
CTP_USER_ID=your_user_id                # 用户ID
CTP_PASSWORD=your_password              # 密码
CTP_APP_ID=your_app_id                  # 应用ID（穿透式监管）
CTP_AUTH_CODE=your_auth_code            # 认证码（穿透式监管）
```

---

#### 2.2.5 MyQuant（掘金量化）

**功能说明**：
- 掘金量化SDK，使用**Token认证**（非用户名密码）
- 覆盖股票、基金、期货市场
- 支持历史数据、实时行情、模拟/实盘交易

**配置方式**（`.env`文件）：
```env
# 掘金量化配置（使用token认证）
GM_TOKEN=your_gm_token_here
```

**获取Token**：
1. 登录掘金量化官网
2. 进入个人中心 → API Token
3. 复制Token填入`.env`文件

**使用示例**：
```python
from src.core.data.data_source_factory import data_source_factory
source = data_source_factory.get_data_source("000001.SZ")
# 首次调用时会自动使用GM_TOKEN认证
```

---

#### 2.2.6 JoinQuant（聚宽）

**功能说明**：
- 聚宽量化平台数据接口
- 主要面向回测场景，**不支持实时行情**
- 使用用户名+密码认证

**配置方式**（`.env`文件）：
```env
# JoinQuant配置
JQ_USERNAME=your_username
JQ_PASSWORD=your_password
```

---

#### 2.2.7 RiceQuant（米筐）

**功能说明**：
- 米筐量化平台数据接口
- 使用License文件认证

**配置方式**（`.env`文件）：
```env
# RiceQuant配置
RQ_LICENSE_PATH=/path/to/ricequant/license
```

---

#### 2.2.8 Tushare

**功能说明**：
- Tushare Pro数据接口
- 使用Token认证
- 免费版仅限历史数据，实时行情需Pro版

**配置方式**（`.env`文件）：
```env
# Tushare配置
TUSHARE_TOKEN=your_tushare_token_here
```

**获取Token**：
1. 注册Tushare账号
2. 登录后获取Token
3. 填入`.env`文件

---

#### 2.2.9 AKShare

**功能说明**：
- 开源数据接口，无需认证
- 支持股票、期货、基金历史数据和实时行情
- 部分接口需要新浪财经Cookie

**依赖安装**：
```bash
pip install akshare>=1.18.64
```

**注意事项**：
- 免费公开API，可能随时变更
- 生产环境建议使用正式数据源

---

#### 2.2.10 其他数据源

| 数据源 | 认证方式 | 配置说明 |
|--------|----------|----------|
| **TickFlow** | API Key | 免费模式仅历史数据，完整模式需API Key |
| **老虎证券** | tiger_id + private_key | RSA私钥认证 |
| **富途证券** | host + port | 需运行富途牛牛客户端 |
| **盈透证券** | host + port + client_id | 需运行IB TWS/Gateway |
| **宽睿OES** | user_id + password | Socket直连，适合极速交易场景 |


## 第三章：交易接口（执行器）

### 3.1 交易接口总览

| 交易接口 | 适用市场 | 下单 | 撤单 | 持仓查询 | 资金查询 | 穿透式监管 | 依赖包 |
|----------|---------|:---:|:---:|:-------:|:-------:|:---------:|--------|
| **TqSdk** | 国内期货 | ✅ | ✅ | ✅ | ✅ | ❌ | `tqsdk>=3.7.1` |
| **CTP** | 国内期货 | ✅ | ✅ | ✅ | ✅ | ✅ | `vnpy_ctp>=6.7.11` |
| **miniQMT** | 国内股票/基金/指数/期权 | ✅ | ✅ | ✅ | ✅ | ❌ | `xtquant>=250516.1.1` |
| **MyQuant** | 国内股票/基金 | ✅ | ✅ | ✅ | ✅ | ❌ | `gm>=3.0.184` |
| **老虎证券** | 港股/美股/A股 | ✅ | ✅ | ✅ | ❌ | ❌ | `tigeropen>=3.5.9` |
| **富途证券** | 港股/美股/A股/基金 | ✅ | ✅ | ✅ | ❌ | ❌ | `futu-api>=10.7.6708` |
| **盈透证券** | 全球市场 | ✅ | ✅ | ✅ | ✅ | ❌ | `ib_insync>=0.9.86` |
| **宽睿OES** | 国内股票 | ✅ | ✅ | ✅ | ❌ | ❌ | 无（标准库） |

### 3.2 交易接口详细说明

#### 3.2.1 CTP 交易执行器

**功能说明**：
- 完整实现穿透式监管（支持`app_id`和`auth_code`）
- 使用`vnpy_ctp.api`的`vnctptd`模块
- 支持`CThostFtdcTraderApi`全部核心接口

**支持操作**：
- 下单：`ReqOrderInsert`
- 撤单：`ReqOrderAction`
- 持仓查询：`ReqQryInvestorPosition`
- 资金查询：`ReqQryTradingAccount`

**配置方式**：同数据源CTP配置（见2.2.4节）

---

#### 3.2.2 TqSdk 交易执行器

**功能说明**：
- 支持模拟交易（TqSim）和实盘交易（TqAccount）
- 基于`insert_order`接口实现下单
- 自动连接天勤量化服务器

**配置方式**：同数据源TqSdk配置（见2.2.2节）

---

#### 3.2.3 miniQMT 交易执行器

**功能说明**：
- 通过`xt_trader`模块实现完整的股票交易功能
- 支持`order_stock`和`cancel_order`
- 需要QMT客户端运行

**配置方式**：同数据源miniQMT配置（见2.2.3节）

---

#### 3.2.4 MyQuant 交易执行器

**功能说明**：
- 掘金量化交易接口，使用Token认证
- 支持股票、期货交易
- 支持模拟和实盘

**配置方式**：同数据源MyQuant配置（见2.2.5节）

---

#### 3.2.5 宽睿OES 交易执行器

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


## 第四章：配置管理

### 4.1 环境变量配置（.env文件）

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

### 4.2 数据源路由配置

系统支持按品种动态切换数据源，配置存储在`data/config.json`：

```json
{
  "default_data_source": {
    "futures": "tqsdk",
    "stock": "xtquant"
  },
  "default_trading_source": {
    "futures": "ctp",
    "stock": "xtquant"
  },
  "current_data_source": {
    "rb2501.SHFE": "builtin",
    "000001.SZ": "tushare"
  },
  "source_support": {
    "builtin": {"data": true, "trade": false},
    "tqsdk": {"data": true, "trade": true},
    "ctp": {"data": true, "trade": true}
  }
}
```

### 4.3 通过API配置数据源

```bash
# 获取品种当前数据源
curl http://localhost:8000/api/v1/config/data_source/rb2501.SHFE

# 设置品种数据源
curl -X POST http://localhost:8000/api/v1/config/data_source/rb2501.SHFE \
  -H "Content-Type: application/json" \
  -d '{"source_name": "tqsdk"}'

# 获取品种当前交易接口
curl http://localhost:8000/api/v1/config/trading_source/rb2501.SHFE

# 设置品种交易接口
curl -X POST http://localhost:8000/api/v1/config/trading_source/rb2501.SHFE \
  -H "Content-Type: application/json" \
  -d '{"source_name": "ctp"}'
```


## 第五章：依赖包安装

### 5.1 最小安装（仅内置数据源）

```bash
pip install fastapi uvicorn sqlalchemy pandas numpy loguru cryptography
```

### 5.2 完整安装

```bash
pip install -r requirements.txt
```

### 5.3 按需安装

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


## 第六章：安全导入机制说明

### 6.1 设计原理

所有数据源和交易接口采用**安全导入（lazy loading）**模式：

```python
# 示例：TqSdk适配器
try:
    from tqsdk import TqApi, TqAuth
    _TQSDK_AVAILABLE = True
except ImportError:
    TqApi = None
    TqAuth = None
    _TQSDK_AVAILABLE = False
    logger.debug("TqSdk 不可用，请安装: pip install tqsdk")
```

### 6.2 优势

| 特性 | 说明 |
|------|------|
| **启动速度快** | 不加载未使用的第三方库 |
| **按需安装** | 用户只需安装需要的数据源 |
| **避免版本冲突** | 如protobuf等依赖包冲突 |
| **数据库初始化安全** | `init_db.py`不依赖任何第三方包 |

### 6.3 验证数据源可用性

```bash
# 验证TqSdk可用性
python3 -c "from src.core.data.tqsdk_adapter import TqSdkDataSource; print('TqSdk OK')"

# 验证miniQMT可用性
python3 -c "from src.core.data.xtquant_adapter import XtQuantDataSource; print('XTQuant OK')"

# 查看所有数据源状态
curl http://localhost:8000/api/v1/config/data_sources
```


## 第七章：故障排查

### 7.1 常见问题

| 问题 | 可能原因 | 解决方案 |
|------|----------|----------|
| 数据源连接失败 | Token/密码错误 | 检查`.env`配置 |
| 依赖包未安装 | ImportError | 安装对应的依赖包 |
| 历史数据为空 | 数据源不支持历史数据 | 使用内置数据源或其他数据源 |
| 实时行情不更新 | WebSocket连接断开 | 检查网络连接，启用自动重连 |
| 认证失败 | Token过期 | 重新获取Token |

### 7.2 日志查看

```bash
# 查看系统日志
./sh/manage.sh logs

# 查看数据源健康检查日志
grep "健康检查" ~/dev/app/logs/trading.log
```

### 7.3 测试数据源连接

```bash
# 通过API测试
curl -X POST http://localhost:8000/api/v1/config/data_sources/TqSdk/check

# 查看数据源状态
curl http://localhost:8000/api/v1/config/data_sources
```


## 附录A：数据源市场代码对照

### A.1 交易所代码

| 市场 | 交易所代码 | 说明 |
|------|-----------|------|
| 上海证券交易所 | `SSE` | A股主板 |
| 深圳证券交易所 | `SZSE` | A股主板/创业板 |
| 北京证券交易所 | `BSE` | 北交所 |
| 上海期货交易所 | `SHFE` | 期货 |
| 大连商品交易所 | `DCE` | 期货 |
| 郑州商品交易所 | `CZCE` | 期货 |
| 中国金融期货交易所 | `CFFEX` | 金融期货 |
| 上海国际能源交易中心 | `INE` | 能源期货 |
| 广州期货交易所 | `GFEX` | 期货 |

### A.2 品种代码格式

```python
# 内部代码格式: {code}.{exchange}
# 示例:
# 期货: rb2501.SHFE, IF2503.CFFEX
# 股票: 000001.SZ, 600000.SH
# 基金: 510050.SSE
# 指数: zs_000001
```

---

**文档版本**：V1.0
**更新日期**：2026年6月23日
**维护者**：AgiQuant Team
