# AgiQuant Data — 量化数据统一接口

将 `agiquant-cli.sh` 的全部数据查询功能提炼为可编程 Python API。

**不依赖 agiquant 的 `src/` 模块**，可拷贝到其他工程直接使用。

## 安装

```bash
pip install -e /path/to/tools/agiquant-data

# 如需期货分钟线支持（tqsdk）
pip install -e /path/to/tools/agiquant-data[futures]
```

## 核心依赖

- **pandas** — CSV 数据读写、重采样
- **akshare** — 实时行情、分钟线数据
- **tqsdk** (可选) — 期货分钟线（需 TQ_USERNAME/TQ_PASSWORD 环境变量）

## 数据目录要求

数据目录需包含以下结构（与 agiquant 项目的 `data/` 目录一致）：

```
data/
├── code/
│   ├── d/          # 日线 CSV
│   │   ├── shfe/rb/rb00_d.csv
│   │   ├── dce/jm/jm09_d.csv
│   │   ├── czce/MA/MA09_d.csv
│   │   ├── sse/600/600519_d.csv
│   │   ├── szse/000/000001_d.csv
│   │   └── idx/zs_0/zs_000001_d.csv
│   ├── w/          # 周线 CSV
│   └── m/          # 月线 CSV
├── base/
│   ├── future_config.csv    # 期货品种配置
│   ├── stock_codes.csv      # 股票代码
│   └── fund_codes.csv       # 基金代码
└── main/
    ├── main_future_shfe.json  # 主力合约映射
    ├── main_future_dce.json
    └── ...
```

## 快速开始

```python
from agiquant_data import AgiQuantData

# 初始化（自动检测数据目录）
aq = AgiQuantData()                    # 自动检测
aq = AgiQuantData("/path/to/data")     # 显式指定

# ---- K 线查询 ----

# 期货裸代码 → 自动解析主力合约
df = aq.kline("rb", limit=10)
df = aq.kline("jm", limit=5)

# 使用预设名称
df = aq.kline("maotai", start="2026-06-01")
df = aq.kline("hs300", limit=20)

# 完整品种代码
df = aq.kline("rb00.SHFE", frequency="1w", limit=10)
df = aq.kline("000001.SZ", start="2026-01-01", end="2026-06-30")

# 指定字段
df = aq.kline("au", limit=5, fields="open,high,low,close,volume")

# 批量查询
dfs = aq.kline(symbols=["000001.SZ", "600036.SH", "601318.SH"], limit=5)

# 快捷查询最近 N 条
df = aq.get_recent_kline("IF", n=20)

# ---- 分钟线 ----
df = aq.kline("rb", frequency="5m", limit=50)   # 期货用 tqsdk
df = aq.kline("maotai", frequency="15m", limit=30)  # 股票用 akshare

# ---- 分时图 ----
df = aq.intraday("000001.SZ", period=5)

# ---- 实时行情 ----
quotes = aq.quote("metals")          # 贵金属组合
quotes = aq.quote("blacks")          # 黑色系组合
quotes = aq.quick("futures")         # 期货主力一览
quotes = aq.quick("stocks")          # 核心股票行情

# ---- 信息查询 ----
name = aq.symbol_name("rb")          # "螺纹钢"
type_ = aq.symbol_type("000001.SZ")  # "stock"
```

## API 参考

### `AgiQuantData(data_root=None)`

| 方法 | 返回类型 | 说明 |
|------|---------|------|
| `kline(symbol, **opts)` | `DataFrame` / `Dict[str, DataFrame]` | K 线历史查询 |
| `get_recent_kline(symbol, n=10)` | `DataFrame` | 最近 N 条 K 线 |
| `intraday(symbol, period='1')` | `DataFrame` | 日内分时图 |
| `quote(symbols)` | `List[Dict]` | 实时行情（支持预设） |
| `quick(group)` | `List[Dict]` | 一键行情（futures/stocks/etfs） |
| `symbol_name(symbol)` | `str` | 查询中文名称 |
| `symbol_type(symbol)` | `str` | 查询品种类型 |

### kline 参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `symbol` | `str` | — | 单品种代码或预设名 |
| `symbols` | `List[str]` | — | 批量品种（与 symbol 互斥） |
| `frequency` | `str` | `"1d"` | K 线周期 |
| `start` | `str` | — | 开始日期 |
| `end` | `str` | — | 结束日期 |
| `limit` | `int` | 20 | 最近 N 条 |
| `fields` | `str` | — | 逗号分隔的字段名 |
| `head` | `int` | — | 前 N 条 |
| `tail` | `int` | — | 后 N 条 |

### 预设快捷方式

**K 线预设**: `maotai`, `pingan`, `byd`, `wly`, `zsyh`, `zgpa`, `ndsd`, `sz50`, `hs300`, `zz500`, `cyb`, `kc50`, `zs`, `shzs`, `szcz`, `cybz`

**行情预设**: `metals`, `blacks`, `oils`, `index_futures`, `etfs`

**一键行情**: `futures`, `stocks`, `etfs`

## 策略回测 & 数据更新

策略回测（`backtest`/`compare_strategies`）和数据更新（`data_update`）方法在独立使用时会抛出 `NotImplementedError`，因为它们依赖 agiquant 项目的 `src/` 模块。

如需使用这些功能，请通过 `agiquant-cli.sh` 或在完整 agiquant 项目中使用 `AgiQuantData.from_agiquant()` 工厂方法。

## 许可

AGPL-3.0-or-later
