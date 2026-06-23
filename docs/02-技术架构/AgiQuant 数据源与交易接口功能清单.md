## AgiQuant 数据源与交易接口功能清单

基于项目代码和配置文档，以下是 AgiQuant 中所有已实现的数据源和交易接口及其功能详情。


### 一、数据源适配器

| 数据源 | 市场覆盖 | 历史K线 | 实时行情 | 健康检查 | 自动重连 | 依赖包 |
|--------|---------|:-------:|:-------:|:-------:|:-------:|--------|
| **内置数据源** (Builtin) | 国内期货、A股 | ✅ | ✅ 模拟/新浪腾讯 | ✅ | ✅ | 无 |
| **TqSdk** | 国内期货 | ✅ | ✅ | ✅ | ✅ | `tqsdk>=3.7.1` |
| **miniQMT** (xtquant) | 股票/基金/指数/期权 | ✅ | ✅ | ✅ | ✅ | `xtquant>=250516.1.1` |
| **CTP** | 国内期货 | ❌ | ✅ | ✅ | ✅ | `vnpy_ctp>=6.7.11` |
| **MyQuant** | 股票/基金 | ✅ | ✅ | ✅ | ✅ | `myquant>=0.1.0` |
| **JoinQuant** | 股票/期货/基金 | ✅ | ❌ | ✅ | ✅ | `joinquant>=1.0.0` |
| **RiceQuant** | 股票/期货 | ✅ | ✅ | ✅ | ✅ | `ricequant>=1.0.0` |
| **Tushare** | 股票/期货/基金 | ✅ | ⚠️ Pro版 | ✅ | ✅ | `tushare>=1.4.0` |
| **TickFlow** | 股票/期货（高频） | ✅ | ✅ 需API Key | ✅ | ✅ | `tickflow>=0.1.0` |
| **老虎证券** (Tiger) | 港股/美股/A股 | ✅ | ✅ | ✅ | ✅ | `tigeropen>=1.0.0` |
| **富途证券** (Futu) | 港股/美股/A股/基金 | ✅ | ✅ | ✅ | ✅ | `futu-api>=6.0.0` |
| **盈透证券** (IB) | 全球股票/期货/外汇/期权 | ✅ | ✅ | ✅ | ✅ | `ib_insync>=0.9.86` |
| **宽睿OES** | 国内股票（极速） | ❌ | ✅ | ✅ | ✅ | 无（标准库） |

#### 各数据源功能详情

- **内置数据源 (BuiltinDataSource)**：系统默认数据源，开箱即用。历史数据优先从本地CSV文件（遵循《本地K线数据使用规范》）读取，不存在时自动生成模拟数据；实时行情通过新浪API（期货）和腾讯API（股票）获取，无需任何第三方账号。

- **TqSdk**：天勤量化SDK，支持国内期货的完整历史数据（含Tick和K线）、实时行情和模拟交易。

- **miniQMT (xtquant)**：迅投miniQMT接口，覆盖股票、基金、指数、期权，支持全推行情和完整的查询接口。

- **CTP**：使用`vnpy_ctp`独立封装（不依赖完整vnpy框架），支持国内期货的实时行情订阅（通过`CThostFtdcMdApi`）。历史数据需通过其他数据源获取。

- **JoinQuant**：主要面向回测场景，不支持实时行情。

- **Tushare**：需Pro版Token支持实时行情，免费版仅限历史数据。

- **TickFlow**：支持高频行情，免费模式仅限历史K线查询，完整模式需API Key。

- **宽睿OES**：仅支持国内股票实时行情，基于Socket直连，无历史数据功能。


### 二、交易接口（执行器）

| 交易接口 | 适用市场 | 下单 | 撤单 | 持仓查询 | 资金查询 | 穿透式监管 | 依赖包 |
|----------|---------|:---:|:---:|:-------:|:-------:|:---------:|--------|
| **TqSdk** | 国内期货 | ✅ | ✅ | ✅ | ✅ | ❌ | `tqsdk>=3.7.1` |
| **CTP** | 国内期货 | ✅ | ✅ | ✅ | ✅ | ✅ | `vnpy_ctp>=6.7.11` |
| **miniQMT** (xtquant) | 国内股票/基金/指数/期权 | ✅ | ✅ | ✅ | ✅ | ❌ | `xtquant>=250516.1.1` |
| **MyQuant** | 国内股票/基金 | ✅ | ✅ | ✅ | ✅ | ❌ | `myquant>=0.1.0` |
| **老虎证券** (Tiger) | 港股/美股/A股 | ✅ | ✅ | ✅ | ❌ | ❌ | `tigeropen>=1.0.0` |
| **富途证券** (Futu) | 港股/美股/A股/基金 | ✅ | ✅ | ✅ | ❌ | ❌ | `futu-api>=6.0.0` |
| **盈透证券** (IB) | 全球市场 | ✅ | ✅ | ✅ | ✅ | ❌ | `ib_insync>=0.9.86` |
| **宽睿OES** | 国内股票 | ✅ | ✅ | ✅ | ❌ | ❌ | 无（标准库） |

#### 各交易接口功能详情

- **TqSdk**：支持模拟交易（TqSim）和实盘交易（TqAccount），基于`insert_order`接口实现下单。

- **CTP**：完整实现穿透式监管（支持`app_id`和`auth_code`），使用`vnpy_ctp.api`的`vnctptd`模块，支持`CThostFtdcTraderApi`的全部核心接口：下单（`ReqOrderInsert`）、撤单（`ReqOrderAction`）、持仓查询（`ReqQryInvestorPosition`）、资金查询（`ReqQryTradingAccount`）。

- **miniQMT**：通过`xt_trader`模块实现完整的股票交易功能，支持`order_stock`和`cancel_order`。

- **宽睿OES**：基于TCP Socket直连，适合极速交易场景，仅支持股票交易，下单和撤单通过JSON协议通信。


### 三、安全导入机制

所有数据源和交易接口均采用**安全导入（lazy loading）**模式：

```python
try:
    from tqsdk import TqApi
    _TQSDK_AVAILABLE = True
except ImportError:
    TqApi = None
    _TQSDK_AVAILABLE = False
    logger.debug("TqSdk 不可用，请安装: pip install tqsdk")
```

- **数据库初始化**时不会加载任何第三方数据源或交易接口
- 仅在首次调用时才动态加载对应的适配器
- 缺少依赖仅输出警告，不影响核心功能运行
