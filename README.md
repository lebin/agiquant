# AgiQuant（吉宽）

基于江恩理论的AI量化交易系统

## 📖 项目简介

**AgiQuant** 是一套专业的量化交易系统，核心策略基于 **江恩（W.D. Gann）交易理论** 的形态识别与动能衰竭机制，融合 AI 技术实现策略自动化执行与持续优化。

**中文名“吉宽”**：取“吉祥、宽裕”之意，寓意交易顺利、收益宽广。

| 项目信息 | 说明 |
|---------|------|
| 项目名称 | AgiQuant（吉宽） |
| 当前版本 | V5.2 |
| 核心策略 | 江恩形态识别 + 动能衰竭 + 严格风控 |
| 开发语言 | Python 3.8+ (后端) + Vue/uni-app (前端) |
| 适用市场 | 中国A股、国内期货、港股、美股 |

## ✨ 核心特性

### 交易策略
- **9个核心量化策略**：趋势跟随、反转、双底、突破、顶部/底部反转、衰竭缺口、50%回调、成交量确认
- 基于江恩理论的反转信号日识别
- 衰竭缺口自动检测
- 多策略并行运行

### 数据与执行
- **20+数据源支持**：TqSdk、miniQMT、MyQuant、JoinQuant、RiceQuant、Tushare、老虎、富途、盈透等
- **8个交易接口**：TqSdk、CTP、miniQMT、MyQuant、老虎、富途、盈透、宽睿OES
- 数据源故障自动切换
- 订单超时撤单重发

### 风控体系
- 单笔风险5%限制
- 日内交易次数/亏损限制
- 动态止损追踪
- 节假日自动调整

### 分析与优化
- 持仓管理与实时权益计算
- 绩效归因（品种/信号类型/方向/持仓周期/市场状态）
- 基于Optuna的参数自动优化
- VectorBT向量化回测 + 动态滑点模型
- 策略报告自动生成

### 安全与多端
- AES-256-GCM加密存储第三方配置和账户密码
- Web控制台 + App + H5 + 微信/抖音/支付宝/飞书小程序

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────┐
│                    用户层                                │
│  Web控制台  │  手机App  │  小程序(H5/微信/抖音/支付宝/飞书) │
├─────────────────────────────────────────────────────────┤
│                   接入层                                 │
│  REST API (FastAPI)  │  WebSocket  │  统一认证(JWT)      │
├─────────────────────────────────────────────────────────┤
│                   业务层                                 │
│  策略层 │ 执行层 │ 风控层 │ 分析层 │ 优化层              │
├─────────────────────────────────────────────────────────┤
│                   数据层                                 │
│  数据源接口 │ SQLite存储 │ LRU缓存                       │
├─────────────────────────────────────────────────────────┤
│                   集成层                                 │
│  20+数据源 │ 8+交易接口 │ 第三方服务                     │
└─────────────────────────────────────────────────────────┘
```

## 📁 工程结构

```
AgiQuant/
├── config/                  # 配置管理
├── core/                    # 核心业务逻辑
│   ├── data/               # 数据源适配器（20+）
│   ├── strategy/           # 策略引擎（9个核心策略）
│   ├── execution/          # 交易执行器（8个）
│   ├── analysis/           # 持仓管理、绩效归因
│   ├── optimizer/          # Optuna参数优化
│   ├── backtest/           # VectorBT回测
│   ├── storage/            # SQLite数据库
│   └── security/           # AES-256-GCM加密
├── api/                    # FastAPI接口（12个模块）
├── web/                    # Web控制台（Jinja2+Bootstrap）
├── uni_app/                # uni-app多端项目
├── data/                   # 数据存储目录
├── log/                    # 日志目录
├── tests/                  # 单元测试
├── scripts/                # 脚本工具
├── docs/                   # 文档
├── main.py                 # 项目启动入口
├── requirements.txt        # 依赖包列表
└── .env.example            # 环境变量模板
```

## 🚀 快速开始

### 环境要求

| 配置项 | 最低要求 | 推荐配置 |
|--------|---------|---------|
| CPU | 2核 | 4核以上 |
| 内存 | 4GB | 8GB以上 |
| 硬盘 | 10GB | 50GB以上 |
| Python | 3.8+ | 3.10+ |
| 操作系统 | Linux/macOS/Windows | Ubuntu 20.04+ |

### 安装步骤

```bash
# 1. 克隆仓库
git clone https://gitee.com/liebin/agiquant.git
cd agiquant

# 2. 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 3. 安装依赖
pip install -r requirements.txt

# 4. 配置环境变量
cp .env.example .env
# 编辑 .env 文件，填写必要配置（尤其是 AITRADING_MASTER_KEY）

# 5. 初始化数据库
python -c "from core.storage.database import Database; Database()._init_db()"

# 6. 启动服务
uvicorn main:app --host 0.0.0.0 --port 8000
```

### 访问控制台

浏览器打开 `http://localhost:8000`

- 默认用户名：`admin`
- 默认密码：`admin123`（首次登录后请修改）

## 📊 核心策略列表

| 策略编号 | 策略名称 | 类型 | 说明 |
|----------|----------|------|------|
| S01 | TrendFollowStrategy | 趋势跟随 | 20/50日均线+ADX趋势过滤 |
| S02 | TrendReversalStrategy | 趋势反转 | 均线死叉/金叉反转 |
| S03 | DoubleBottomStrategy | 双底交易 | 双底/三重底形态识别 |
| S04 | BreakoutStrategy | 突破策略 | 高点/低点突破+成交量确认 |
| S05 | RDPTopStrategy | 顶部反转 | 江恩顶部反转信号日 |
| S06 | RDPBottomStrategy | 底部反转 | 江恩底部反转信号日 |
| S07 | ExhaustionGapStrategy | 衰竭缺口 | 动能衰竭缺口识别 |
| S08 | FiftyPercentRetracementStrategy | 50%回调 | 关键回调位支撑/阻力 |
| S09 | VolumeConfirmationStrategy | 成交量确认 | 成交量过滤信号 |

## 📈 绩效归因

系统支持多维度绩效分析：
- 按品种归因
- 按信号类型归因
- 按多空方向归因
- 按持仓周期归因
- 按市场状态归因

## 🔧 配置说明

主要配置文件：

| 文件 | 说明 |
|------|------|
| `.env` | 环境变量（敏感信息） |
| `config/strategies.yaml` | 策略参数配置 |
| `data/futures_config_default.csv` | 期货品种配置 |
| `data/holidays.json` | 节假日配置 |

配置热加载：控制台修改后立即生效，无需重启。

## 📚 文档

- [系统架构说明书](docs/系统架构说明书.md)
- [交易规则与策略实现白皮书](docs/交易规则白皮书.md)
- [API文档](docs/API文档.md)
- [配置参数说明](docs/配置参数说明.md)
- [安装与使用说明书](docs/安装与使用说明书.md)

## 🤝 参与贡献

1. Fork 本仓库
2. 新建 `feat_xxx` 分支
3. 提交代码
4. 新建 Pull Request

## 📄 许可证

本项目采用 **GNU Affero General Public License v3.0 (AGPL-3.0)** 许可证。

详细信息请查看 [LICENSE](LICENSE) 文件。

## 💬 技术支持与服务

如果您在使用过程中遇到问题，或者需要以下技术服务，欢迎联系作者：

- 🤖 **AI 客服系统开发**：智能问答、自动回复、多渠道接入
- 🧠 **大模型应用开发**：模型微调、Prompt 工程、RAG 系统
- 💻 **软件开发**：Java&Python 后端、量化系统、数据处理
- 📈 **量化策略开发**：因子挖掘、回测系统、实盘对接
- 🔧 **定制化开发**：根据需求定制 AI 量化解决方案

<img src="img/author_qrcode.jpg" alt="作者微信二维码" width="200" />

**微信扫码添加作者，备注来意即可**

*添加时请备注“AgiQuant咨询”或具体需求，以便更快响应*

---

**AgiQuant — 让量化交易更宽广**
