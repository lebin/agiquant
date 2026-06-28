# AgiQuant 本地K线数据使用规范

**版本：V2.0**
**制定日期：2026年6月26日**
**最后更新：2026年6月28日**
**项目名称：AgiQuant（吉宽）**
**系统版本：V5.3.0**


## 一、适用范围

所有基于本地K线数据进行量化分析的系统，包括：

- **AgiQuant**：量化交易系统
- **量化回测系统**：策略回测与绩效分析
- **实时监控系统**：行情监控与预警
- **数据服务系统**：统一数据网关


## 二、数据根目录

```
{DATA_ROOT} = data/（默认）
```

可通过 `.env` 文件中的 `DATA_ROOT` 配置自定义路径。


## 三、数据存储结构

```
{DATA_ROOT}/
├── code/                          # K线数据根目录
│   └── d/                         # 日线数据
│       ├── {exchange}/            # 交易所目录
│       │   ├── {sub_dir}/         # 子目录
│       │   │   └── {symbol}_d.csv # K线数据文件
│       │   └── ...
│       └── ...
├── last/                          # 最后交易日数据
│   ├── lk_{exchange}_d.csv        # 各交易所最后交易日数据
│   ├── last_date_klines.json      # 最后日期K线数据
│   └── last_download_klines.json  # 最后下载K线数据
├── main/                          # 主力合约数据
│   └── main_future_{exchange}.json # 各交易所主力合约映射
├── base/                          # 映射文件目录
│   ├── stock_codes.csv            # 股票映射
│   ├── fund_codes.csv             # 基金映射
│   ├── future_config.csv          # 期货品种配置
│   └── zscodes.csv                # 指数映射
├── equity/                        # 分红送股数据
│   ├── stock_equity_000.json
│   ├── stock_equity_600.json
│   └── ...
└── holidays.json                  # 节假日数据
```


## 四、数据文件格式

### 4.1 K线数据文件路径

**路径模板：**
```
{DATA_ROOT}/code/d/{exchange}/{sub_dir}/{symbol}_d.csv
```

**路径拼接规则：**

| 路径组成 | 来源 | 示例 |
|----------|------|------|
| `{DATA_ROOT}` | 系统配置 | `data/` |
| `code/d/` | 固定路径，表示日线K线数据 | `code/d/` |
| `{exchange}` | 交易所代码（小写） | `szse` |
| `{sub_dir}` | 根据品种类型从代码中截取 | `000` |
| `{symbol}` | 原代码或转换后的短代码 | `000001` |
| `_d.csv` | 固定后缀，`d` 表示日线周期 | `_d.csv` |

**sub_dir 截取规则：**

| 品种类型 | 规则 | 示例代码 | sub_dir |
|----------|------|----------|---------|
| 股票（A股） | 取代码前3位 | `000001` | `000` |
| 股票（A股） | 取代码前3位 | `600000` | `600` |
| 基金 | 取代码前3位 | `510050` | `510` |
| 期货 | 品种代码 | `rb2605` → `rb` | `rb` |
| 期货 | 品种代码 | `CF2505` → `CF` | `CF` |
| 指数 | 取代码前4位（含前缀） | `zs_000001` | `zs_0` |

**完整示例：**

| 品种 | 代码 | 交易所 | 文件路径 |
|------|------|--------|----------|
| 股票(A股) | 000001 | szse | `/code/d/szse/000/000001_d.csv` |
| 股票(A股) | 600000 | sse | `/code/d/sse/600/600000_d.csv` |
| 基金 | 510050 | sse | `/code/d/sse/510/510050_d.csv` |
| 期货 | rb2605 | shfe | `/code/d/shfe/rb/rb05_d.csv` |
| 期货 | CF2505 | czce | `/code/d/czce/CF/CF05_d.csv` |
| 指数 | zs_000001 | idx | `/code/d/idx/zs_0/zs_000001_d.csv` |

### 4.2 最后交易日数据路径

**路径模板：**
```
{DATA_ROOT}/last/lk_{exchange}_d.csv
```

**其他最后数据文件：**
- 主力合约映射：`{DATA_ROOT}/main/main_future_{exchange}.json`
- 最后日期K线：`{DATA_ROOT}/last/last_date_klines.json`
- 最后下载K线：`{DATA_ROOT}/last/last_download_klines.json`

**完整示例：**

| 交易所 | 文件名 | 完整路径 |
|--------|--------|----------|
| szse | `lk_szse_d.csv` | `/data/last/lk_szse_d.csv` |
| sse | `lk_sse_d.csv` | `/data/last/lk_sse_d.csv` |
| shfe | `lk_shfe_d.csv` | `/data/last/lk_shfe_d.csv` |

### 4.3 K线数据字段说明

| 列名 | 类型 | 说明 |
|------|------|------|
| 日期 | date | 交易日期 |
| 代码 | string | 证券代码 |
| 交易所 | string | 交易所代码 |
| 前收 | float | 前日收盘价 |
| 前均 | float | 前日均价 |
| 开盘 | float | 开盘价 |
| 最高 | float | 最高价 |
| 最低 | float | 最低价 |
| 收盘 | float | 收盘价 |
| 平均 | float | 均价（成交额/成交量） |
| 涨跌 | float | 涨跌额（收盘-前收） |
| 均价涨跌 | float | 均价涨跌额 |
| 换手率 | float | 换手率 |
| 成交量 | int | 成交量（股/手） |
| 持仓量 | int | 股票：流通股本（手）；期货：持仓量（手） |
| 仓差 | int | 持仓量变化 |
| 成交金额 | float | 成交金额 |
| 持仓市值 | float | 股票：流通市值；期货：持仓市值 |
| 涨跌幅度 | float | 涨跌幅（%） |
| 均价涨跌幅度 | float | 均价涨跌幅（%） |
| 振动价格 | float | 最高-最低 |
| 振动幅度 | float | 振动幅度（%） |
| secType | string | 证券类型（s=股票, d=基金, f=期货, i=指数） |
| period | string | 周期（d=日线） |

### 4.4 持仓量与持仓市值说明

| 证券类型 | 持仓量含义 | 持仓市值含义 |
|----------|------------|--------------|
| **股票（s）** | 流通股本（手） | 流通市值 |
| **基金（d）** | 基金份额（手） | 基金规模（元） |
| **期货（f）** | 持仓量（手） | 持仓市值（元） |
| **指数（i）** | — | — |


## 五、映射文件规范

### 5.1 股票映射 `stock_codes.csv`

| 列名 | 类型 | 说明 | 示例 |
|------|------|------|------|
| 证券代码 | string | 股票代码 | 000001 |
| 证券名称 | string | 股票名称 | 平安银行 |
| 证券类型 | string | s=股票 | s |
| 交易所代码 | string | 交易所 | szse |
| 交易状态 | string | E=正常, D=退市 | E |

### 5.2 基金映射 `fund_codes.csv`

| 列名 | 类型 | 说明 | 示例 |
|------|------|------|------|
| 证券代码 | string | 基金代码 | 510050 |
| 证券名称 | string | 基金名称 | 50ETF |
| 证券类型 | string | d=基金 | d |
| 交易所代码 | string | 交易所 | sse |
| 交易状态 | string | E=正常, D=退市 | E |

### 5.3 期货品种配置 `future_config.csv`

| 列名 | 类型 | 说明 | 示例 |
|------|------|------|------|
| 品种名称 | string | 品种名称 | 螺纹钢 |
| 品种代码 | string | 品种代码（大写） | rb |
| 交易所代码 | string | 交易所代码 | SHFE |
| 挂牌上市日期 | date | 挂牌上市日期 | 20090327 |
| 交易状态 | string | E=正常 | E |
| 连续交易时段 | string | 完整交易时段 | 09:00-10:15,10:30-11:30,13:30-15:00,21:00-23:00 |
| 保证金比率 | float | 保证金比例 | 0.10 |
| 报价单位 | string | 价格单位 | 元/吨 |
| 最小变动价格 | float | 最小价格变动 | 1 |
| 交易单位 | string | 每手数量代码 | TON10 |
| 涨跌停板幅度 | float | 涨跌停比例 | 0.08 |
| 手续费方式 | int | 0=按手, 1=按比例 | 0 |
| 手续费率 | float | 手续费金额或费率 | 5.0 |
| 平今折扣率 | float | 平今手续费折扣 | 1 |
| 禁止交易 | string | Y=禁止 | N |
| 最少交易数量 | int | 最小交易手数 | 1 |

### 5.4 指数映射 `zscodes.csv`

| 列名 | 类型 | 说明 | 示例 |
|------|------|------|------|
| 股指代码 | string | 指数代码 | zs_000001 |
| 股指名称 | string | 指数名称 | 上证指数 |


## 六、证券类型枚举（SecType）

| 枚举值 | 中文 | 英文 |
|--------|------|------|
| `s` | 股票 | stock |
| `d` | 基金 | fund |
| `f` | 期货 | future |
| `i` | 指数 | index |


## 七、品种识别规则

| 代码特征 | 类型 | 交易所 | 说明 |
|----------|------|--------|------|
| `zs_` 开头 | 指数 | idx | 股票指数 |
| 6位数字，0/3/6/8/9开头 | 股票 | sse/szse/bse | A股 |
| 6位数字，1/5开头 | 基金 | sse/szse | 基金 |
| 字母+数字，非00结尾 | 期货 | 各期货交易所 | 期货合约 |
| 字母+00结尾 | 期货指数 | 各期货交易所 | 价格加权指数（自动过滤） |


## 八、节假日数据

### 8.1 文件路径

```
{DATA_ROOT}/holidays.json
```

### 8.2 文件格式

按年份分组，日期格式 YYYY-MM-DD：

```json
{
  "2025": ["2025-01-01", "2025-01-28"],
  "2026": ["2026-01-01", "2026-01-02"]
}
```


## 九、交易所代码对照

| 市场 | 交易所代码 | K线数据路径 | 最后交易日文件名 |
|------|-----------|-------------|------------------|
| 上海证券交易所 | `sse` | `/code/d/sse/{sub_dir}/` | `lk_sse_d.csv` |
| 深圳证券交易所 | `szse` | `/code/d/szse/{sub_dir}/` | `lk_szse_d.csv` |
| 北京证券交易所 | `bse` | `/code/d/bse/{sub_dir}/` | `lk_bse_d.csv` |
| 上海期货交易所 | `shfe` | `/code/d/shfe/{sub_dir}/` | `lk_shfe_d.csv` |
| 大连商品交易所 | `dce` | `/code/d/dce/{sub_dir}/` | `lk_dce_d.csv` |
| 郑州商品交易所 | `czce` | `/code/d/czce/{sub_dir}/` | `lk_czce_d.csv` |
| 中国金融期货交易所 | `cffex` | `/code/d/cffex/{sub_dir}/` | `lk_cffex_d.csv` |
| 上海国际能源交易中心 | `ine` | `/code/d/ine/{sub_dir}/` | `lk_ine_d.csv` |
| 广州期货交易所 | `gfex` | `/code/d/gfex/{sub_dir}/` | `lk_gfex_d.csv` |


## 十、配置路径汇总

| 配置项 | 路径 | 说明 |
|--------|------|------|
| `DATA_ROOT` | `data/`（默认） | 数据存储根目录 |
| `KLINE_DATA_ROOT` | `{DATA_ROOT}/code/` | K线数据根目录 |
| `LAST_DATA_ROOT` | `{DATA_ROOT}/last/` | 最后交易日数据 |
| `MAIN_DATA_ROOT` | `{DATA_ROOT}/main/` | 主力合约数据 |
| `BASE_DATA_ROOT` | `{DATA_ROOT}/base/` | 映射文件目录 |
| `EQUITY_ROOT` | `{DATA_ROOT}/equity/` | 分红送股数据 |
| `HOLIDAY_JSON_FILE` | `{DATA_ROOT}/holidays.json` | 节假日数据 |
| `STOCK_CODES_FILE` | `{DATA_ROOT}/base/stock_codes.csv` | 股票映射 |
| `FUND_CODES_FILE` | `{DATA_ROOT}/base/fund_codes.csv` | 基金映射 |
| `FUTURE_CONFIG_FILE` | `{DATA_ROOT}/base/future_config.csv` | 期货品种配置 |
| `INDEX_CODES_FILE` | `{DATA_ROOT}/base/zscodes.csv` | 指数映射 |

## 十一、代码引用

本地K线数据由 `src/core/data/local_data/` 模块统一管理：

| 模块 | 文件 | 功能 |
|------|------|------|
| 数据加载 | `data_loader.py` | 从CSV文件加载K线数据到 DataFrame |
| 数据生成 | `data_generator.py` | 生成模拟K线数据 |
| 数据仿真 | `data_simulator.py` | 仿真历史行情回放 |
| 数据写入 | `data_writer.py` | 将数据写入CSV文件 |
| 数据更新 | `data_updater.py` | 增量更新本地K线数据 |
| 周期转换 | `kline_convert.py` | K线周期转换（1m→1d等17种周期） |
| K线下载 | `kline_download.py` | 从外部数据源下载K线 |
| 主力合约 | `main_future.py` | 主力合约切换管理 |
| 分红更新 | `equity_update.py` | 股票分红送股数据更新 |
| 实时仿真 | `realtime_simulator.py` | 基于历史数据的实时行情仿真 |

> **注意**：`simulated_adapter.py` 已重命名为 `builtin_adapter.py`，旧文件保留为 `.bak` 备份。

---

**文档结束**
