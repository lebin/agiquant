# AgiQuant Data - 独立行情数据工具包

从 agiquant 系统抽取的、经过**验证可正确使用**的 K 线和实时行情数据查询工具模块。

`tools/agiquant_data/` 是一个**无内部依赖**的独立 Python 包，可被复制到任何项目直接使用。

---

## 快速开始

```bash
pip install requests pandas          # 必需
pip install akshare>=1.18.64         # 可选（AKShare 数据源）
```

```python
from agiquant_data import get_kline, get_realtime_quote

# K线 - 股票日线（新浪，免费无需注册）
df = get_kline("000001", market="stock", frequency="1d", source="sina")

# K线 - 期货日线（AKShare）
df = get_kline("jm2609.DCE", market="future", frequency="1d", source="akshare")

# 实时行情 - 股票（腾讯）
quotes = get_realtime_quote(["000001.SZ", "600000.SH"], market="stock")

# 实时行情 - 期货（新浪）
quotes = get_realtime_quote(["jm2609", "rb2605"], market="future")
```

---

## 数据源一览

### K线数据源

| 数据源 | 零依赖 | 期货 | 股票 | 基金 | 指数 | 支持频率 |
|--------|:---:|:---:|:---:|:---:|:---:|----------|
| **sina** | ✓ | - | ✓ | ✓ | ✓ | 1d/1w/1M/1h/30m/15m/5m/1m |
| **akshare** | ✗ | ✓ | ✓ | ✓ | ✓ | 1d/1w/1M + 股票分钟线 |
| **sohu_his** | ✓ | - | ✓ | ✓ | - | 1d（历史日线） |
| **exchange** | ✓ | ✓ | - | - | - | 1d（交易所官网） |

### 实时行情数据源

| 数据源 | 零依赖 | 期货 | 股票 | 基金 | 指数 | 说明 |
|--------|:---:|:---:|:---:|:---:|:---:|------|
| **sina** | ✓ | ✓ | - | - | - | 新浪期货实盘，最稳定 |
| **tencent** | ✓ | - | ✓ | ✓ | - | 腾讯证券，数据最全 |
| **sohu** | ✓ | - | - | - | ✓ | 搜狐指数，带60s缓存 |
| **akshare** | ✗ | ✓ | ✓ | ✓ | ✓ | 全市场覆盖 |

> **"零依赖"** = 仅需 `requests`+`pandas`，不依赖第三方金融SDK，无认证配置。

---

## API 参考

### K线查询

```python
from agiquant_data import get_kline
from agiquant_data.kline import get_stock_kline, get_future_kline, get_index_kline

# 通用接口
get_kline(symbol, market="stock", frequency="1d", source="sina",
          start_date=None, end_date=None) -> pd.DataFrame

# 便捷接口（自动选择默认数据源）
get_stock_kline("000001")           # → sina, 1d
get_future_kline("jm2609.DCE")      # → akshare, 1d
get_index_kline("000001")           # → sina, 1d
get_fund_kline("159919")            # → sina, 1d

# 支持的 frequency
# 1d / 1w / 1M              - sina & akshare 全市场
# 1h / 60m / 30m / 15m / 5m / 1m - sina (股票/指数/基金)

# 返回 DataFrame 格式
#                         open   high    low  close    volume      amount
# datetime
# 2026-06-01            10.50  10.80  10.20  10.60  1234567  13000000.0
```

### 实时行情查询

```python
from agiquant_data import get_realtime_quote
from agiquant_data.realtime import (
    get_future_realtime, get_stock_realtime, get_index_realtime
)

# 通用接口
get_realtime_quote(symbols, market="stock", source="tencent") -> Dict[str, Quote]

# 便捷接口
get_future_realtime(["jm2609", "rb2605"])                # → sina
get_stock_realtime(["000001.SZ", "600000.SH"])          # → tencent
get_index_realtime(["zs_000001", "zs_399001"])          # → sohu
get_fund_realtime(["159919", "510050"])                 # → tencent

# Quote 对象属性
q.last_price    # 最新价
q.open          # 今开
q.high / q.low  # 最高/最低
q.volume        # 成交量
q.change_pct    # 涨跌幅(%)
q.turnover_rate # 换手率（股票）
q.open_interest # 持仓量（期货）
q.bid_price     # 买一价（部分数据源）
q.pe / q.pb     # 市盈率/市净率（akshare）
```

### 底层模块直接调用

```python
# K线 - 各数据源独立调用
from agiquant_data.kline.sina_kline import get_sina_kline
from agiquant_data.kline.akshare_kline import get_akshare_kline
from agiquant_data.kline.sohu_kline import get_sohu_kline
from agiquant_data.kline.exchange_kline import get_exchange_kline

# 实时行情 - 底层独立调用
from agiquant_data.realtime.sina_futures import get_future_realtime_batch
from agiquant_data.realtime.tencent_stock import get_stock_realtime_batch
from agiquant_data.realtime.sohu_index import get_all_index_realtime_sohu
from agiquant_data.realtime.akshare_realtime import get_realtime_batch_akshare
```

---

## 市场与代码格式

| 市场 | 代码示例 | 说明 |
|------|----------|------|
| stock | `"000001"`, `"000001.SZ"`, `"600000.SH"` | 6位纯数字，或带交易所后缀 |
| future | `"jm2609"`, `"rb2605.SHFE"`, `"jm2609.DCE"` | 品种+年月，或带交易所后缀 |
| index | `"000001"`, `"399001"`, `"zs_000001"` | 6位纯数字，`zs_`前缀可选 |
| fund | `"159919"`, `"510050"` | 6位纯数字（ETF/LOF识别） |

---

## 数据源能力详情

### sina（新浪财经）
- **K线**: 股票/指数/基金的1d~1m全周期K线
- **实时**: 期货实盘行情（新浪专用接口）
- **优势**: 免费、稳定、多周期覆盖、零配置
- **限制**: K线不支持期货品种

### tencent（腾讯证券）
- **实时**: 股票/基金实时行情（数据最全，含盘口/流通股本/换手率）
- **优势**: 免费、一次请求可批量获取多只
- **限制**: 仅提供实时行情，不提供历史K线

### sohu（搜狐财经）
- **实时**: 指数实时行情（一次请求获取全部主要指数，带60秒内存缓存）
- **K线**: 股票历史日线（`sohu_his`源）
- **优势**: 免费、指数行情最方便
- **限制**: 仅指数实时 + 股票日线历史

### akshare（开源金融数据库）
- **K线**: 全市场日线/周线/月线 + 股票分钟线
- **实时**: 全市场实时行情
- **优势**: 覆盖最全、多源自动降级（东方财富→新浪→专有接口）
- **限制**: 需安装 `akshare` 包，部分接口有频率限制

### exchange（交易所官网）
- **K线**: 6个期货交易所日线数据（DCE/CZCE/SHFE/INE/CFFEX/GFEX）
- **优势**: 官方数据源，数据最权威
- **限制**: 仅期货日线，逐日下载较慢

---

## 数据结构

### Kline（K线）

```python
@dataclass
class Kline:
    date: datetime          # K线日期
    symbol: str             # 证券代码
    name: str               # 证券名称
    market: str             # 市场: stock/future/index/fund
    exchange: str           # 交易所: SH/SZ/DCE/...
    open: Decimal           # 开盘价
    high: Decimal           # 最高价
    low: Decimal            # 最低价
    close: Decimal          # 收盘价
    volume: Decimal         # 成交量（手）
    amount: Decimal         # 成交金额（万元）
    pre_close: Decimal      # 前收盘
    change_pct: Decimal     # 涨跌幅(%)
    turnover_rate: Decimal  # 换手率
    open_interest: Decimal  # 持仓量（期货）
```

### Quote（实时行情，继承 Kline）

```python
@dataclass
class Quote(Kline):
    last_price: Decimal     # 最新价
    bid_price: Decimal      # 买一价
    ask_price: Decimal      # 卖一价
    bid_volume: Decimal     # 买一量
    ask_volume: Decimal     # 卖一量
    amplitude: Decimal      # 振幅
    total_shares: Decimal   # 总股本（股票）
    float_shares: Decimal   # 流通股本（股票）
    pe: Decimal             # 市盈率
    pb: Decimal             # 市净率
    timestamp: datetime     # 行情时间戳
```

---

## 文件结构

```
agiquant_data/
├── __init__.py              # 包入口，导出顶层 API
├── models.py                # Kline / Quote 数据模型
├── kline/
│   ├── __init__.py          # K线统一入口 + 便捷函数
│   ├── sina_kline.py        # 新浪K线（股票/指数/基金，全周期）
│   ├── akshare_kline.py     # AKShare K线（全市场，1d/1w/1M）
│   ├── sohu_kline.py        # 搜狐历史日线（股票/基金）
│   └── exchange_kline.py    # 交易所官网日线（期货，6个交易所）
├── realtime/
│   ├── __init__.py          # 实时行情统一入口 + 便捷函数
│   ├── sina_futures.py      # 新浪期货实时行情
│   ├── tencent_stock.py     # 腾讯股票/基金实时行情
│   ├── sohu_index.py        # 搜狐指数实时行情
│   └── akshare_realtime.py  # AKShare 全市场实时行情
└── README.md                # 本文档
```

---

## 在外部项目中使用

### 方式1: 直接复制目录

```bash
cp -r tools/agiquant_data /path/to/your_project/
```

```python
# 在项目中导入
from agiquant_data import get_kline, get_realtime_quote
```

### 方式2: pip install（未来）

```bash
pip install /path/to/agiquant/tools/agiquant_data/
```

---

## 与其他项目的对比

| 特性 | agiquant_data | akshare | tushare | baostock |
|------|:---:|:---:|:---:|:---:|
| 零认证配置 | ✓ | ✓ | ✗(需token) | ✓ |
| 期货K线 | ✓(多源) | ✓ | ✓ | ✗ |
| 股票多周期K线 | ✓(1d~1m) | ✓ | ✓ | ✗ |
| 期货实时行情 | ✓(新浪) | ✓ | ✗ | ✗ |
| 股票实时行情 | ✓(腾讯) | ✓ | ✓ | ✗ |
| 交易所官网数据 | ✓ | ✗ | ✗ | ✗ |
| 零第三方SDK | ✓(3/4源) | ✗ | ✗ | ✗ |
| 数据源自动降级 | ✓ | ✗ | ✗ | ✗ |
| 纯Python无C依赖 | ✓ | ✓ | ✗ | ✓ |
