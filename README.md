# AgiQuant（吉宽）

基于江恩理论的AI量化交易系统


## 📖 项目简介

**AgiQuant** 是一套专业的量化交易系统，核心策略基于 **江恩（W.D. Gann）交易理论** 的形态识别与动能衰竭机制，融合 AI 技术实现策略自动化执行与持续优化。

**中文名“吉宽”**：取“吉祥、宽裕”之意，寓意交易顺利、收益宽广。

| 项目信息 | 说明 |
|---------|------|
| 项目名称 | AgiQuant（吉宽） |
| 当前版本 | V5.2.0 |
| 核心策略 | 江恩形态识别 + 动能衰竭 + 严格风控 |
| 开发语言 | Python 3.9+ (后端) + Vue/uni-app (前端) |
| 适用市场 | 中国A股、国内期货、港股、美股 |


## ✨ 核心特性

### 交易策略
- **20个核心量化策略**：趋势跟随、趋势反转、双底、突破、顶部/底部反转、衰竭缺口、50%回调、成交量确认、单底、三底、百分比买卖、三星期规则、5/7点规则、新高/新低追市、最安全买卖点、快速市场价位、江恩时间周期、江恩角度线、波动法则/共振
- 基于江恩理论的反转信号日识别
- 衰竭缺口自动检测
- 多策略并行运行
- **插件式策略管理**：策略与核心框架分离，支持动态加载自定义策略

### 数据与执行
- **20+数据源支持**：内置数据源（开箱即用）、TqSdk、miniQMT、MyQuant（掘金量化 token 认证）、JoinQuant、RiceQuant、Tushare、TickFlow、老虎、富途、盈透等
- **8个交易接口**：TqSdk、CTP（标准版/穿透式测试版/Mini）、miniQMT、MyQuant、老虎、富途、盈透、宽睿OES
- 数据源故障自动切换
- 订单超时撤单重发

### 回测引擎
- **VectorBT 向量化回测**：大规模参数扫描，极速回测
- **事件驱动回测**：支持分钟/日线，多品种并行

### 风控体系
- 单笔风险5%限制
- 日内交易次数/亏损限制
- 动态止损追踪
- 节假日自动调整

### 分析与优化
- 持仓管理与实时权益计算
- 绩效归因（品种/信号类型/方向/持仓周期/市场状态）
- 基于Optuna的参数自动优化
- 策略报告自动生成

### AI 能力
- **scikit-learn（默认）**：轻量级ML模型（随机森林、梯度提升树、逻辑回归）
- **PyTorch（可选）**：LSTM 深度学习模型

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
│  策略层(20个策略) │ 执行层 │ 风控层 │ 分析层 │ 优化层     │
├─────────────────────────────────────────────────────────┤
│                   数据层                                 │
│  内置数据源 + 适配器 │ SQLAlchemy ORM │ LRU缓存          │
├─────────────────────────────────────────────────────────┤
│                   集成层                                 │
│  20+数据源 │ 8+交易接口 │ 第三方服务                     │
└─────────────────────────────────────────────────────────┘
```


## 📁 工程结构

```
agiquant/
├── src/                    # 源码根目录
│   ├── api/                # API 接口层
│   ├── core/               # 核心业务逻辑
│   │   ├── data/           # 数据源层（含内置数据源）
│   │   ├── backtest/       # 回测层（含事件驱动引擎）
│   │   ├── strategy/       # 策略引擎（框架代码）
│   │   ├── execution/      # 交易执行层
│   │   ├── analysis/       # 分析层
│   │   ├── optimizer/      # 优化层
│   │   ├── ai/             # AI 层
│   │   ├── models/         # 数据模型
│   │   ├── storage/        # 存储层（ORM）
│   │   ├── account/        # 账户管理
│   │   ├── security/       # 安全模块
│   │   └── utils/          # 工具函数
│   ├── strategies/         # ★ 策略实现（20个策略）
│   ├── config/             # 配置层
│   ├── web/                # Web 控制台
│   ├── uni_app/            # uni-app 移动端
│   └── main.py             # 应用入口
├── test/                   # 测试目录
├── sh/                     # 脚本目录
├── docs/                   # 文档目录
├── db/                     # 数据库脚本
├── data/                   # 运行时数据
├── requirements.txt        # 依赖清单
├── setup.py                # 安装脚本
├── .env.example            # 环境变量模板
└── README.md               # 本文件
```


## 🚀 快速开始

### 环境要求

| 配置项 | 最低要求 | 推荐配置 |
|--------|---------|---------|
| CPU | 2核 | 4核以上 |
| 内存 | 4GB | 8GB以上 |
| 硬盘 | 10GB | 50GB以上 |
| Python | 3.9+ | 3.11 |
| 操作系统 | Linux/macOS/Windows | Ubuntu 22.04+ |

### 一键启动（推荐）

```bash
# 1. 克隆仓库
git clone https://gitee.com/liebin/agiquant.git
cd agiquant

# 2. 一键启动
./sh/agiquant.sh start
```

启动脚本会自动完成：环境检查 → 虚拟环境创建 → 依赖安装 → 配置生成 → 数据库初始化 → 服务启动

### 手动安装

```bash
# 1. 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置环境变量
cp .env.example .env
# 编辑 .env，配置 AITRADING_MASTER_KEY

# 4. 初始化数据库
python sh/init_db.py

# 5. 启动服务
./sh/agiquant.sh start
```

### 访问控制台

浏览器打开 `http://localhost:8000`

- 默认无需登录（开发模式）
- 生产环境建议配置 JWT 认证


## 📊 核心策略列表

| 策略编号 | 策略名称 | 类型 | 触发频率 | 适用市场 |
|----------|----------|------|----------|----------|
| S01 | TrendFollowStrategy | 趋势跟随 | 每日检查 | 期货、股票 |
| S02 | TrendReversalStrategy | 趋势反转 | 每日检查 | 期货、股票 |
| S03 | DoubleBottomStrategy | 双底交易 | 每日检查 | 期货、股票 |
| S04 | BreakoutStrategy | 突破策略 | 每日检查 | 期货、股票 |
| S05 | RDPTopStrategy | 顶部反转 | 每日检查 | 期货、股票 |
| S06 | RDPBottomStrategy | 底部反转 | 每日检查 | 期货、股票 |
| S07 | ExhaustionGapStrategy | 衰竭缺口 | 每日检查 | 期货、股票 |
| S08 | FiftyPercentRetracementStrategy | 50%回调 | 每日检查 | 期货、股票 |
| S09 | VolumeConfirmationStrategy | 成交量确认 | 过滤信号 | 所有市场 |
| S10 | GannTimeCycleStrategy | 江恩时间周期 | 每日检查 | 期货、股票 |
| S11 | GannAnglesStrategy | 江恩角度线 | 每日检查 | 期货、股票 |
| S12 | SingleBottomStrategy | 单底买入 | 每日检查 | 期货、股票 |
| S13 | TripleBottomStrategy | 三底买入 | 每日检查 | 期货、股票 |
| S14 | PercentageRetracementStrategy | 百分比买卖 | 每日检查 | 期货、股票 |
| S15 | ThreeWeekRuleStrategy | 三星期规则 | 每周检查 | 期货、股票 |
| S16 | FiveSevenPointStrategy | 5/7点规则 | 每日检查 | 期货、股票 |
| S17 | NewHighLowStrategy | 新高/新低追市 | 每日检查 | 期货、股票 |
| S18 | SafestEntryStrategy | 最安全买卖点 | 每日检查 | 期货、股票 |
| S19 | FastMarketStrategy | 快速市场价位 | 每日检查 | 期货、股票 |
| S20 | ResonanceStrategy | 波动法则/共振 | 每日检查 | 期货、股票 |


## 🔧 服务管理

```bash
# 启动服务
./sh/agiquant.sh start

# 停止服务
./sh/agiquant.sh stop

# 重启服务
./sh/agiquant.sh restart

# 查看状态
./sh/agiquant.sh status

# 查看日志（实时跟踪）
./sh/agiquant.sh logs

# 查看日志（指定行数）
./sh/agiquant.sh logs -n 100

# 查看服务信息
./sh/agiquant.sh info
```


## 📚 文档

详细文档位于 `docs/` 目录：

| 目录 | 文档 |
|------|------|
| 项目概览 | 项目名称说明 |
| 技术架构 | 系统架构说明书、工程目录与文件结构说明书、技术选型说明、数据库设计说明书、API设计规范 |
| 业务逻辑 | 交易规则白皮书、量化策略开发规范、策略编写说明、本地K线数据使用规范、数据字典 |
| 部署运维 | 安装与使用说明书、配置参数说明文档、部署指南、运维手册、故障排查手册 |
| API文档 | API文档、WebSocket接口文档、错误码对照表 |
| 开发指南 | 开发环境搭建指南、代码规范、Git工作流、测试指南、新增数据源指南、新增交易接口指南、新增策略插件指南 |
| 数据库 | 数据库ER图、表结构说明、数据迁移指南 |
| 数据文件 | 映射文件字段说明 |
| 交接辅助 | 交接清单、项目联系人、已知问题清单、下一步工作计划 |


## 🤝 参与贡献

1. Fork 本仓库
2. 新建 `feat_xxx` 分支
3. 提交代码
4. 新建 Pull Request

详细规范请参考 `docs/06-开发指南/Git工作流.md` 和 `docs/06-开发指南/代码规范.md`。


## 📄 许可证

本项目采用 **GNU Affero General Public License v3.0 (AGPL-3.0)** 许可证。

详细信息请查看 [LICENSE](LICENSE) 文件。


## 📧 联系方式

- 项目主页：[https://gitee.com/liebin/agiquant](https://gitee.com/liebin/agiquant)
- 问题反馈：通过 Gitee Issues 提交
- 作者邮箱：lebin_zheng@foxmail.com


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