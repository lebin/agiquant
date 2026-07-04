# AgiQuant 本地K线数据使用规范

**版本：V3.1**
**制定日期：2026年6月26日**
**最后更新：2026年7月4日**
**项目名称：AgiQuant（吉宽）**
**系统版本：V5.3.0**



## 一、适用范围

所有基于本地K线数据进行量化分析的系统，包括：

- **AgiQuant**：量化交易系统（策略回测、实盘交易、特征提取）
- **数据下载与转换管线**：定时任务自动更新本地数据
- **实时监控系统**：行情监控与预警
- **数据服务系统**：统一数据网关


## 二、数据根目录

```
{DATA_ROOT} = data/（默认）
```

可通过 `.env` 文件中的 `DATA_ROOT` 配置自定义路径。


## 三、数据存储结构

### 3.1 完整目录结构

```
{DATA_ROOT}/
├── code/                              # K线数据根目录
│   ├── d/                             # 日线数据（1d）
│   │   ├── {exchange}/                # 交易所目录
│   │   │   ├── {sub_dir}/             # 子目录（按代码前缀分组）
│   │   │   │   └── {symbol}_d.csv     # 标准化K线CSV文件
│   │   │   └── ...
│   │   └── ...
│   ├── w/                             # 周线数据（1w）
│   │   └── {exchange}/...             # 结构与日线相同
│   └── m/                             # 月线/分钟线数据
│       └── {exchange}/...             # 结构与日线相同
├── last/                              # 最后交易日数据
│   ├── lk_{exchange}_{period}.csv     # 最后交易日行情快照
│   ├── last_date_klines.json          # 交易所级别最后转换日期
│   └── last_download_klines.json      # 品种级别最后下载日期
├── main/                              # 主力合约数据
│   └── main_future_{exchange}.json    # 各交易所主力合约映射
├── base/                              # 映射文件目录
│   ├── stock_codes.csv                # 股票代码映射
│   ├── fund_codes.csv                 # 基金代码映射
│   ├── future_config.csv              # 期货品种配置（含保证金、手续费等）
│   ├── futures_config_temp.csv        # 期货动态配置（运行时生成）
│   └── zscodes.csv                    # 指数代码映射
├── equity/                            # 分红送股数据
│   ├── stock_equity_000.json
│   ├── stock_equity_600.json
│   └── ...
├── original/                          # 原始下载数据
│   └── new/
│       └── d/
│           └── {exchange}/
│               └── {year}/
│                   └── {exchange}_d_{YYYYMMDD}.txt  # 各交易所原始文件
├── bak/                               # 备份目录（历史数据快照）
│   ├── code/d/...、code/w/...、code/m/...
│   ├── base/、last/、main/、equity/
│   └── ...
└── holidays.json                      # 节假日数据
```

### 3.2 多周期支持

| 周期代码 | 目录 | 后缀 | 说明 |
|----------|------|------|------|
| `1d` / `d` | `code/d/` | `_d.csv` | 日线 |
| `1w` / `w` | `code/w/` | `_w.csv` | 周线 |
| `1m` / `m` | `code/m/` | `_m.csv` | 月线（分钟线也用 m） |

> **注意**：`data_loader.py` 的 `freq_suffix_map` 定义了 `{'1d': 'd', '1h': 'h', '1m': 'm'}`，但实际数据转换管线目前只生成 d/w/m 三种周期。小时线（h）预留但未实现。


## 四、数据文件格式

### 4.1 K线数据文件路径

**路径模板：**
```
{DATA_ROOT}/code/{period}/{exchange}/{sub_dir}/{symbol}_{period}.csv
```

**路径拼接规则：**

| 路径组成 | 来源 | 示例 |
|----------|------|------|
| `{DATA_ROOT}` | 系统配置 | `data/` |
| `{period}` | 周期代码（d/w/m） | `d` |
| `{exchange}` | 交易所代码（**小写**） | `szse` |
| `{sub_dir}` | 品种分组目录 | `000` |
| `{symbol}` | 证券简化代码（见下方规则） | `000001` |
| `_{period}.csv` | 周期后缀 | `_d.csv` |

**{symbol} 命名规则：**

| 品种类型 | 规则 | 示例 |
|----------|------|------|
| 股票/基金/指数 | 使用**原代码** | `000001` → `000001_d.csv` |
| 期货合约 | 品种代码 + **2位月份编号**（非4位年份+月份） | `rb2605` → `rb05_d.csv` |
| 期货加权 | 品种代码 + `00` | `rb00_d.csv` |
| 指数 | 去掉 `zs_` 后缀后的代码 | `zs_000001` → `zs_000001_d.csv` |

> **重要**：期货合约文件名为 `品种代码+2位月份`（如 `rb05_d.csv`），而非 `品种代码+4位年月`（如 `rb2605_d.csv`）。这是为了将同一月份的不同年份合约（如 rb2605、rb2705）合并到同一文件中，便于主力合约切换。

**sub_dir 截取规则：**

| 品种类型 | 规则 | 示例代码 | sub_dir |
|----------|------|----------|---------|
| 股票（A股） | 取代码前3位 | `000001` | `000` |
| 股票（A股） | 取代码前3位 | `600000` | `600` |
| 基金 | 取代码前3位 | `510050` | `510` |
| 期货 | 品种代码，大小写按交易所约定 | `rb2605` → `rb` | `rb`（小写） |
| 期货（CZCE/CFFEX） | 品种代码，大写 | `CF2505` → `CF` | `CF`（大写） |
| 指数 | 代码前4位（含前缀） | `zs_000001` | `zs_0` |

**完整示例：**

| 品种 | 代码 | 交易所 | 文件路径 |
|------|------|--------|----------|
| 股票 | 000001 | szse | `code/d/szse/000/000001_d.csv` |
| 股票 | 600000 | sse | `code/d/sse/600/600000_d.csv` |
| 基金 | 510050 | sse | `code/d/sse/510/510050_d.csv` |
| 期货 | rb2605 | shfe | `code/d/shfe/rb/rb05_d.csv` |
| 期货 | CF2505 | czce | `code/d/czce/CF/CF05_d.csv` |
| 指数 | zs_000001 | idx | `code/d/idx/zs_0/zs_000001_d.csv` |

### 4.2 K线数据字段说明（标准CSV）

| 列名 | 类型 | 说明 |
|------|------|------|
| 日期 | date | 交易日期（YYYYMMDD） |
| 代码 | string | 证券代码 |
| 交易所 | string | 交易所代码（小写） |
| 前收 | float | 前日收盘价 |
| 前均 | float | 前日均价 |
| 开盘 | float | 开盘价 |
| 最高 | float | 最高价 |
| 最低 | float | 最低价 |
| 收盘 | float | 收盘价 |
| 平均 | float | 均价（成交金额/成交量） |
| 涨跌 | float | 涨跌额（收盘 - 前收） |
| 均价涨跌 | float | 均价涨跌额 |
| 换手率 | float | 换手率（%） |
| 成交量 | int | 成交量（股/手） |
| 持仓量 | int | 流通股本/持仓量（手） |
| 仓差 | int | 持仓量变化 |
| 成交金额 | float | 成交金额（元） |
| 持仓市值 | float | 流通市值/持仓市值 |
| 涨跌幅度 | float | 涨跌幅（%） |
| 均价涨跌幅度 | float | 均价涨跌幅（%） |
| 振动价格 | float | 最高 - 最低 |
| 振动幅度 | float | 振动幅度（%） |
| secType | string | 证券类型（s/d/f/i） |
| period | string | 周期（d/w/m） |

### 4.3 持仓量与持仓市值说明

| 证券类型 | 持仓量含义 | 持仓市值含义 |
|----------|------------|--------------|
| 股票（s） | 流通股本（手） | 流通市值（元） |
| 基金（d） | 基金份额（手） | 基金规模（元） |
| 期货（f） | 持仓量（手） | 持仓市值（元） |
| 指数（i） | — | — |

### 4.4 数据写入时的去重与合并

`DataWriter.append_to_csv()` 采用**按日期去重（keep='last'）**策略：
- 若目标CSV已存在，先读取已有数据，与新数据合并后按日期去重，保留最新记录
- 若目标CSV不存在，直接写入新数据
- 通过 `AUTO_SAVE_CSV` 配置开关控制是否自动写入


## 五、数据管道全链路

### 5.1 核心数据流

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│ 下载原始数据  │ ──→ │  格式转换    │ ──→ │  写入CSV    │ ──→ │  加载使用    │
│ kline_down-  │     │ kline_convert│     │ data_writer │     │ data_loader │
│ load.py      │     │ .py          │     │ .py         │     │ .py         │
└─────────────┘     └─────────────┘     └─────────────┘     └─────────────┘
        │                   │                   │                   │
   original/new/d/     data/code/d/       data/code/d/         回测/策略/
   {ex}/{date}.txt     {ex}/{sub_dir}/    {ex}/{sub_dir}/       特征提取
                       {symbol}_d.csv     {symbol}_d.csv
```

### 5.2 分品种管线差异

#### 期货管线（完整：下载→转换→写入→加载）

```
kline_download.py          kline_convert.py           data_loader.py
┌────────────────┐        ┌────────────────┐        ┌────────────────┐
│ 交易所API下载    │        │ parse_kline_*  │        │ BuiltinData-   │
│ (DCE/CZCE/     │ ──→   │ 解析原始txt     │ ──→   │ Loader         │
│  SHFE/INE/     │        │ 生成标准CSV     │        │ 加载CSV到df    │
│  CFFEX/GFEX)   │        │ (23个字段)      │        │ 缓存+时间筛选   │
└────────────────┘        └────────────────┘        └────────────────┘
        │                          │
  original/new/d/           data/code/d/{ex}/
  {ex}/{date}.txt           {sub_dir}/{sym}_d.csv
```

- 下载日期记录在 `last_download_klines.json`（键: `{exchange}_{period}`）
- 转换日期记录在 `last_date_klines.json`（键: `{exchange}_{period}`）

#### 股票历史管线（与期货类似，但有中间格式）

```
kline_download.py          kline_convert.py           data_loader.py
┌────────────────┐        ┌────────────────┐        ┌────────────────┐
│ 搜狐API逐只下载  │        │ parse_and_gen- │        │ BuiltinData-   │
│ 写入中间CSV     │ ──→   │ erate_stock_*  │ ──→   │ Loader         │
│ (13个字段)      │        │ 补充计算字段     │        │ 加载CSV到df    │
│                │        │ 输出标准CSV     │        │                │
└────────────────┘        └────────────────┘        └────────────────┘
        │                          │
  original/new/d/           data/code/d/{ex}/
  {ex}/{date}.txt           {sub_dir}/{sym}_d.csv
```

- 下载日期记录在 `last_download_klines.json`（键: `{exchange}_{period}_{code}`）
- 转换日期记录在 `last_date_klines.json`（键: `{exchange}_{period}`）

#### 股票当日管线（增量，需外部触发转换）

```
kline_download.py          kline_convert.py           data_loader.py
┌────────────────┐        ┌────────────────┐        ┌────────────────┐
│ 腾讯/新浪API     │        │ parse_and_gen- │        │ BuiltinData-   │
│ 获取当日行情      │ ──→   │ erate_stock_*  │ ──→   │ Loader         │
│ 写入中间CSV     │        │ 整合到已有CSV   │        │ 加载CSV到df    │
└────────────────┘        └────────────────┘        └────────────────┘
```

> **注意**：股票当日下载完成后，需要调用 `DataUpdater.convert_stock_klines()` 才会执行转换步骤。这在 `DataUpdater.download_today_stock_klines()` 中已自动串联。

### 5.3 管线调度入口

`DataUpdater` 类（`data_updater.py`）是统一调度入口，支持 CLI 和代码调用：

| 任务 | 方法 | 定时建议 |
|------|------|----------|
| 除权除息更新 | `update_equity_data()` | 每日 5:00-6:00 |
| 股票历史K线 | `download_his_stock_klines()` | 每日 5:00-6:00 |
| 指数历史K线 | `download_his_zs_klines()` | 每日 5:00-6:00 |
| 期货日线下载+转换 | `download_and_convert_future_klines()` | 收盘后 17:00-20:00 |
| 今日股票K线 | `download_today_stock_klines()` | 收盘后 17:00-20:00 |
| 今日指数K线 | `download_today_zs_kline()` | 收盘后 17:00-20:00 |
| 主力合约更新 | `update_main_future()` | 每日 19:00-20:00 |
| 早间全量 | `update_all_morning()` | 5:00-6:00 |
| 晚间全量 | `update_all_evening()` | 17:00-20:00 |
| 数据状态检查 | `check_status()` | 随时 |

```bash
# CLI 使用
python -m src.core.data.data_updater --task=future_kline
python -m src.core.data.data_updater --task=check
python -m src.core.data.data_updater --task=all
```


## 六、映射文件规范

### 6.1 股票映射 `stock_codes.csv`

| 列名 | 类型 | 说明 | 示例 |
|------|------|------|------|
| 证券代码 | string | 6位数字代码 | 000001 |
| 证券名称 | string | 股票名称 | 平安银行 |
| 证券类型 | string | s=股票 | s |
| 交易所代码 | string | sse/szse/bse | szse |
| 交易状态 | string | E=正常, D=退市 | E |

### 6.2 基金映射 `fund_codes.csv`

| 列名 | 类型 | 说明 | 示例 |
|------|------|------|------|
| 证券代码 | string | 6位数字代码 | 510050 |
| 证券名称 | string | 基金名称 | 50ETF |
| 证券类型 | string | d=基金 | d |
| 交易所代码 | string | sse/szse | sse |
| 交易状态 | string | E=正常, D=退市 | E |

### 6.3 期货品种配置 `future_config.csv`

| 列名 | 类型 | 说明 | 示例 |
|------|------|------|------|
| 品种名称 | string | 品种名称 | 螺纹钢 |
| 品种代码 | string | 品种代码（**大写**） | rb |
| 交易所代码 | string | 交易所代码 | SHFE |
| 挂牌上市日期 | date | 挂牌上市日期（YYYYMMDD） | 20090327 |
| 交易状态 | string | E=正常 | E |
| 连续交易时段 | string | 完整交易时段 | 09:00-10:15,... |
| 保证金比率 | float | 保证金比例 | 0.10 |
| 报价单位 | string | 价格单位 | 元/吨 |
| 最小变动价格 | float | 最小价格变动 | 1 |
| 交易单位 | string | 每手数量代码（如 TON10） | TON10 |
| 涨跌停板幅度 | float | 涨跌停比例 | 0.08 |
| 手续费方式 | int | 0=按手, 1=按比例 | 0 |
| 手续费率 | float | 手续费金额或费率 | 5.0 |
| 平今折扣率 | float | 平今手续费折扣 | 1 |
| 禁止交易 | string | Y=禁止 | N |
| 最少交易数量 | int | 最小交易手数 | 1 |

### 6.4 指数映射 `zscodes.csv`

| 列名 | 类型 | 说明 | 示例 |
|------|------|------|------|
| 股指代码 | string | 指数代码（含 `zs_` 前缀） | zs_000001 |
| 股指名称 | string | 指数名称 | 上证指数 |


## 七、证券类型枚举（SecType）

| 枚举值 | 中文 | 英文 | 说明 |
|--------|------|------|------|
| `f` | 期货 | future | 期货合约 |
| `s` | 股票 | stock | A股 |
| `d` | 基金 | fund | ETF/LOF |
| `i` | 指数 | index | 股票指数 |
| `t` | 模板 | template | 期货品种模板（**仅Java侧使用**） |
| `o` | 期权 | option | 预留，暂未实现 |

> 对应 Java: `cn.agiquant.core.enums.SecType`，Python 枚举定义于 `src/core/enums/sec_type.py`。


### 7.1 交易单位枚举（TradeUnit）

用于成交金额、持仓市值等字段的换算（成交量 × 均价 × 交易单位）。

| 枚举常量 | 说明 | 每手数量 | 关联报价单位 |
|----------|------|----------|-------------|
| `TON1` | 1吨/手 | 1 | TON |
| `TON5` | 5吨/手 | 5 | TON |
| `TON10` | 10吨/手 | 10 | TON |
| `TON15` | 15吨/手 | 15 | TON |
| `TON20` | 20吨/手 | 20 | TON |
| `TON50` | 50吨/手 | 50 | TON |
| `TON100` | 100吨/手 | 100 | TON |
| `KG15` | 15千克/手 | 15 | KG |
| `G1000` | 1000克/手 | 1000 | G |
| `B1000` | 1000桶/手 | 1000 | B |
| `CM10` | 10立方米/手 | 10 | CM |
| `SHEET500` | 500张/手 | 500 | SHEET |
| `P50` | 50元/指数点 | 50 | P |
| `P200` | 200元/指数点 | 200 | P |
| `P300` | 300元/指数点 | 300 | P |
| `BY10000` | 100万元面值/手 | 10000 | BY |
| `S100` | 100股(份)/手 | 100 | S |

> 对应 Java: `cn.agiquant.core.enums.TradeUnit`，Python 枚举定义于 `src/core/enums/trade_unit.py`。
> 期货品种到 TradeUnit 的映射见 `kline_convert.py` 中的 `TRADE_UNITS` 字典。

### 7.2 交易类型枚举（TradeType）

| 枚举常量 | 英文 | 中文 | 大写标识 | 平今标记 |
|----------|------|------|----------|----------|
| `OPEN` | Open | 开仓 | OPEN | OPEN |
| `CLOSE` | Close | 平仓 | CLOSE | CLOSETODAY |

> 对应 Java: `cn.agiquant.core.enums.TradeType`，Python 枚举定义于 `src/core/enums/trade_type.py`。

### 7.3 报价单位枚举（PriceUnit）

| 枚举常量 | 含义 | 典型品种 |
|----------|------|----------|
| `TON` | 元/吨 | 螺纹钢、铁矿石、焦煤等 |
| `KG` | 元/千克 | 白银 |
| `G` | 元/克 | 黄金 |
| `B` | 元/桶 | 原油 |
| `CM` | 元/立方米 | 纤维板、胶合板 |
| `SHEET` | 元/张 | 聚丙烯（部分） |
| `P` | 元/指数点 | 股指期货（IF/IC/IH/IM） |
| `S` | 元/股(份) | 股票 |
| `BY` | 元/百元面值 | 国债期货 |
| `KJ` | 元/500千克 | 鸡蛋 |
| `D` | 元/点 | （预留） |

> 对应 Java: `cn.agiquant.core.enums.PriceUnit`，Python 枚举定义于 `src/core/enums/price_unit.py`。

### 7.4 K线周期枚举（Period）

| 枚举常量 | 英文 | 中文 | 类型编码 |
|----------|------|------|----------|
| `DAY` | day | 日 | 101 |
| `WEEK` | week | 周 | 102 |
| `MONTH` | month | 月 | 103 |
| `HOUR_1` | 1hour | 1小时 | 60 |
| `MINUTE_15` | 15minute | 15分钟 | 15 |
| `MINUTE_5` | 5minute | 5分钟 | 5 |

> 对应 Java: `cn.agiquant.core.enums.Period`，Python 枚举定义于 `src/core/enums/period.py`。
> 类型编码（type_code）用于与 tqsdk 等数据源保持兼容。


## 八、品种识别规则

| 代码特征 | 类型 | 交易所 | 说明 |
|----------|------|--------|------|
| `zs_` 开头 | 指数 | idx | 股票指数 |
| 6位数字，0/3/6/8/9开头 | 股票 | sse/szse/bse | A股 |
| 6位数字，1/5开头 | 基金 | sse/szse | 基金 |
| 字母+数字，非00结尾 | 期货合约 | 各期货交易所 | 如 rb2605 |
| 字母+00结尾 | 期货连续 | 各期货交易所 | 主力合约加权指数 |


## 九、节假日数据

### 9.1 文件路径

```
{DATA_ROOT}/holidays.json
```

### 9.2 文件格式

按年份分组，日期格式 YYYY-MM-DD：

```json
{
  "2025": ["2025-01-01", "2025-01-28"],
  "2026": ["2026-01-01", "2026-01-02"]
}
```

节假日管理由 `src/core/utils/holiday_fetcher.py` 统一提供，`data_date_mgr` 中的交易日计算函数均委托给 `holiday_manager`。


## 十、交易所代码对照

| 市场 | 交易所代码 | K线数据路径 | 最后交易日文件 |
|------|-----------|-------------|----------------|
| 上海证券交易所 | `sse` | `code/d/sse/{sub_dir}/` | `lk_sse_d.csv` |
| 深圳证券交易所 | `szse` | `code/d/szse/{sub_dir}/` | `lk_szse_d.csv` |
| 北京证券交易所 | `bse` | `code/d/bse/{sub_dir}/` | `lk_bse_d.csv` |
| 上海期货交易所 | `shfe` | `code/d/shfe/{sub_dir}/` | `lk_shfe_d.csv` |
| 大连商品交易所 | `dce` | `code/d/dce/{sub_dir}/` | `lk_dce_d.csv` |
| 郑州商品交易所 | `czce` | `code/d/czce/{sub_dir}/` | `lk_czce_d.csv` |
| 中国金融期货交易所 | `cffex` | `code/d/cffex/{sub_dir}/` | `lk_cffex_d.csv` |
| 上海国际能源交易中心 | `ine` | `code/d/ine/{sub_dir}/` | `lk_ine_d.csv` |
| 广州期货交易所 | `gfex` | `code/d/gfex/{sub_dir}/` | `lk_gfex_d.csv` |
| 指数 | `idx` | `code/d/idx/{sub_dir}/` | `lk_idx_d.csv` |

> **注意**：CZCE 和 CFFEX 交易所的期货品种子目录使用**大写**（如 `czce/CF/`），其余交易所使用**小写**（如 `shfe/rb/`）。这一约定由 `SymbolRegistry` 基于实际文件系统自动检测。
>
> 交易所枚举定义于 `src/core/enums/exchange.py`，每个枚举成员包含 `name_cn`（中文名）、`upper_name`（大写代码）、`lower_name`（小写目录名）、`prefix`（前缀）。其中 `prefix` 用于 CLI 智能补全：SSE→"sh"、SZSE→"sz"、BSE→"bj"，其余 prefix 等同于 lower_name。
>
> 预定义的期货交易所 lower_name 列表：`FUTURE_EXCHANGE_LOWER_NAMES = ["dce", "czce", "shfe", "ine", "cffex", "gfex"]`，供代码中全局复用。


## 十一、配置路径与开关汇总

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `DATA_ROOT` | `data/` | 数据存储根目录 |
| `AUTO_SAVE_CSV` | `True` | DataWriter 自动写入开关 |
| `KLINE_DATA_ROOT` | `{DATA_ROOT}/code/` | K线数据根目录 |
| `LAST_DATA_ROOT` | `{DATA_ROOT}/last/` | 最后交易日数据 |
| `MAIN_DATA_ROOT` | `{DATA_ROOT}/main/` | 主力合约数据 |
| `BASE_DATA_ROOT` | `{DATA_ROOT}/base/` | 映射文件目录 |
| `EQUITY_ROOT` | `{DATA_ROOT}/equity/` | 分红送股数据 |
| `ORIGINAL_DATA_ROOT` | `{DATA_ROOT}/original/` | 下载的原始数据 |
| `HOLIDAY_JSON_FILE` | `{DATA_ROOT}/holidays.json` | 节假日数据 |
| `STOCK_CODES_FILE` | `{DATA_ROOT}/base/stock_codes.csv` | 股票映射 |
| `FUND_CODES_FILE` | `{DATA_ROOT}/base/fund_codes.csv` | 基金映射 |
| `FUTURE_CONFIG_FILE` | `{DATA_ROOT}/base/future_config.csv` | 期货品种配置 |
| `INDEX_CODES_FILE` | `{DATA_ROOT}/base/zscodes.csv` | 指数映射 |


## 十二、前复权计算

### 12.1 分红送股数据文件路径

```
{DATA_ROOT}/equity/stock_equity_{prefix}.json
```

### 12.2 prefix 规则

| 规则 | 说明 | 示例 |
|------|------|------|
| 取股票代码前3位 | 用于分组存储分红送股数据 | `000001` → `stock_equity_000.json` |

**文件命名示例：**

| 股票代码 | prefix | 文件名 |
|----------|--------|--------|
| 000001 | 000 | `stock_equity_000.json` |
| 600000 | 600 | `stock_equity_600.json` |
| 300001 | 300 | `stock_equity_300.json` |
| 688001 | 688 | `stock_equity_688.json` |
| 920000 | 920 | `stock_equity_920.json` |

### 12.3 文件格式

```json
{
  "000001": [
    {
      "exDate": "20240610",
      "eachBonus": 2.0,
      "eachGiveShares": 0.0
    }
  ]
}
```

### 12.4 字段说明

| 字段 | 类型 | 必填 | 说明 |
|------|------|:----:|------|
| exDate | string | ✅ | 除权除息日期，格式 YYYYMMDD |
| eachBonus | float | ✅ | 每股派息（元/股），2.0 表示每10股派20元 |
| eachGiveShares | float | ✅ | 每股送转股数（股/股），0.5 表示每10股送转5股 |

### 12.5 复权计算公式

| 公式 | 说明 |
|------|------|
| `理论除权价 = (除权前收盘价 - 每股派息) / (1 + 每股送转股数)` | 除权除息后的理论价格 |
| `复权因子 = 除权前收盘价 / 理论除权价` | 该除权事件的复权因子 |
| `前复权价格 = 原始价格 / 累积复权因子` | 历史价格前复权调整 |

### 12.6 计算示例

| 日期 | 原始收盘 | 事件 |
|------|----------|------|
| 2024-06-07 | 12.00 | 除权前一日 |
| 2024-06-10 | 10.00 | 除权日（派息2.0元/股，送转0.5股/股） |

**计算过程：**
```
理论除权价 = (12.00 - 2.0) / (1 + 0.5) = 6.67
复权因子 = 12.00 / 6.67 = 1.8
```

**复权结果：**

| 日期 | 原始收盘 | 复权因子 | 前复权收盘 |
|------|----------|----------|------------|
| 2024-06-07（除权前） | 12.00 | 1.8 | 6.67 |
| 2024-06-10（除权后） | 10.00 | 1.0 | 10.00 |

### 12.7 复权适用品种

| 品种 | 是否支持 |
|------|:--------:|
| 股票 | ✅ |
| 基金 | ✅ |
| 期货 | ❌ |
| 指数 | ❌ |

### 12.8 复权因子累乘规则

```
累积复权因子（除权前）= 累积复权因子（除权后）× 该次除权事件的复权因子
```

## 十三、日期管理文件（last/目录）

### 13.1 last_date_klines.json

记录**交易所级别**最后**转换**日期，由 `kline_convert.py` 在转换完成后写入。

**键格式**：`{exchange}_{period}`，例如 `"sse_d"`, `"dce_d"`, `"czce_w"`

**值格式**：`"YYYY-MM-DD HH:MM:SS"`

### 13.2 last_download_klines.json

记录最后**下载**日期，**采用了两种键格式**：

| 键格式 | 含义 | 适用场景 |
|--------|------|--------|
| `{exchange}_{period}_{code}` | 品种级别 | 只适用于股票、基金与指数的数据下载 |
| `{exchange}_{period}` | 交易所级别 | 只适用于期货交易所的数据下载 |

**值格式**：`"YYYY-MM-DD HH:MM:SS"`

### 13.3 lk_{exchange}_{period}.csv

最后交易日行情快照，记录各证券在最近交易日的OHLCV数据，用于快速获取最新行情。




## 十四、模块索引

本地K线数据由 `src/core/data/local_data/` 模块统一管理，各模块职责：

| 模块 | 文件 | 核心类/函数 | 功能 |
|------|------|------------|------|
| 数据加载 | `data_loader.py` | `BuiltinDataLoader` | 从CSV加载K线到DataFrame，缓存+时间筛选 |
| 数据写入 | `data_writer.py` | `DataWriter` | 按日期去重追加写入CSV |
| 数据更新 | `data_updater.py` | `DataUpdater` | 定时任务调度统一入口（CLI+代码） |
| 数据检查 | `data_checker.py` | `DataChecker` | 本地数据完整性状态检查 |
| 日期管理 | `data_date_mgr.py` | 函数集合 | 统一管理下载/转换日期读写+交易日计算 |
| K线下载 | `kline_download.py` | `download_future_klines()` 等 | 从交易所API下载原始数据 |
| 格式转换 | `kline_convert.py` | `parse_and_generate_*()` | 原始数据→标准K线CSV转换 |
| 主力合约 | `main_future.py` | `init_or_update_all_main_future()` | 主力合约切换+映射管理 |
| 分红更新 | `equity_update.py` | `init_or_update_all_equity()` | 股票除权除息数据更新 |
| 路径工具 | `path_utils.py` | `parse_symbol()`, `get_download_base_dir()` | 品种代码→文件路径解析、原始数据下载目录 |

**关键依赖关系**：

```
data_updater (调度层)
  ├── kline_download (下载)
  │     ├── path_utils (统一解析+下载路径)
  │     ├── data_date_mgr (读写下载/转换日期)
  │     └── holiday_manager (节假日判断)
  ├── kline_convert (转换)
  │     ├── path_utils (统一解析+下载路径)
  │     └── data_date_mgr (读写转换日期)
  ├── data_checker (状态检查)
  │     └── data_date_mgr (读取日期记录)
  ├── data_loader (加载 - 供回测/策略使用)
  │     ├── path_utils (统一解析)
  │     └── SymbolRegistry (品种注册)
  ├── data_writer (写入 - 供回测/策略使用)
  │     └── path_utils (统一解析)
  ├── equity_update (除权除息)
  └── main_future (主力合约)
```


---

**文档结束**
