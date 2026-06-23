# AgiQuant（吉宽）

基于江恩理论的AI量化交易系统


## 📖 项目简介

**AgiQuant** 是一套专业的量化交易系统，核心策略基于 **江恩（W.D. Gann）交易理论** 的形态识别与动能衰竭机制，融合 AI 技术实现策略自动化执行与持续优化。

**中文名"吉宽"**：取"吉祥、宽裕"之意，寓意交易顺利、收益宽广。

| 项目信息 | 说明 |
|---------|------|
| 项目名称 | AgiQuant（吉宽） |
| 当前版本 | V5.3.0 |
| 核心策略 | 江恩形态识别 + 动能衰竭 + 严格风控 |
| 开发语言 | Python 3.12 (后端) + Vue 3/TypeScript (前端) |
| 适用市场 | 中国A股、国内期货、港股、美股、加密货币 |


## ✨ 核心特性

### 📊 行情与数据
- **17种K线周期**：Tick、1m、3m、5m、15m、30m、45m、1h、2h、4h、6h、12h、1d、1w、1M、3M、1Y
- **实时行情推送**：WebSocket 10Hz推送，按需订阅机制
- **13个数据源**：内置数据源（开箱即用）、TqSdk、miniQMT、MyQuant（掘金量化 token 认证）、JoinQuant、RiceQuant、Tushare、TickFlow、老虎、富途、盈透、宽睿OES、AKShare
- **多市场覆盖**：期货/A股/港股/美股/基金/指数/加密货币
- **品种搜索**：按代码/名称/合约实时搜索
- **自选股管理**：添加/删除/持久化存储
- **市场分类**：期货（按交易所分组）/股票/基金/指数

### 📈 策略体系
- **20个核心量化策略**：趋势跟随、趋势反转、双底、突破、顶部/底部反转、衰竭缺口、50%回调、成交量确认、单底、三底、百分比买卖、三星期规则、5/7点规则、新高/新低追市、最安全买卖点、快速市场价位、江恩时间周期、江恩角度线、波动法则/共振
- **在线策略开发工坊**：基于 Monaco Editor（VS Code同款），支持在线编写、验证、保存、部署自定义策略
- **多策略组合运行**：并行模式/投票模式/主从模式/分层组合
- **策略热部署**：无需重启服务，代码即时生效
- **策略导出**：支持导出为 JSON/Backtrader/vnpy/miniQMT 兼容格式
- **策略模板库**：基于20个内置策略快速创建

### 🔬 因子与指标库
- **33个内置因子**：技术面17个（RSI/MACD/BOLL/KDJ/ADX/ATR/CCI/DMI/TRIX/PSY/MOMENTUM/MFI/OBV/VOL_RATIO/BB_WIDTH/Aroon/BIAS）+ 基本面16个（PE/PB/ROE/ROA/成长/规模等）
- **因子评估**：IC/IR计算、分组收益分析、相关性矩阵
- **自定义因子注册**：用户可在线添加新因子
- **因子缓存**：LRU缓存加速回测

### ⚙️ 回测与优化
- **双回测引擎**：VectorBT向量化回测（极速）+ 事件驱动回测（精准）
- **组合回测**：等权重/信号加权/风险平价/最大夏普四种权重策略
- **17种K线周期支持**
- **参数优化**：Optuna贝叶斯优化 + 网格搜索
- **回测结果可视化**：收益曲线/回撤曲线/月度热力图/持仓变化/收益分布
- **专业指标**：总收益/年化收益/夏普比率/最大回撤/胜率/盈亏比/VaR/CVaR/索提诺比率/卡玛比率

### 🛡️ 风控体系
- **6种风控规则**：仓位限制/单笔最大金额/每日最大亏损/交易频率限制/黑名单/止损止盈
- **4级熔断机制**：预警/限制/暂停/紧急
- **4种熔断类型**：价格涨跌幅/亏损/回撤/仓位
- **乐观锁并发控制**：防止规则冲突
- **实时监控面板**：总持仓/风险敞口/今日盈亏/预警列表
- **风控日志**：全追溯

### 💹 交易执行
- **8个交易执行器**：TqSdk、CTP（标准版/穿透式测试版/Mini）、miniQXT、MyQuant、老虎、富途、盈透、宽睿OES
- **订单管理**：创建/撤单/查询/详情
- **订单幂等性保障**：防重复下单
- **订单超时监控**：自动撤单重发
- **成交回报**：WebSocket实时推送

### 📊 投资组合与归因
- **组合概览**：总资产/持仓市值/可用资金/总收益
- **持仓明细**：品种/数量/均价/当前价/盈亏
- **资产配置**：饼图可视化
- **收益曲线**：多周期切换
- **Brinson归因**：资产配置效应/择股效应/交互效应三维归因

### 🤖 AI 能力
- **scikit-learn（默认）**：轻量级ML模型（随机森林/梯度提升树/逻辑回归）
- **PyTorch LSTM（可选）**：深度学习时序预测
- **Kronos金融大模型**：102M参数金融K线基础模型，支持价格预测/波动率预测/信号生成
- **AI信号确认**：策略信号可由AI模型二次确认

### 🔔 消息通知
- **7种通知渠道**：站内通知/企业微信/钉钉/邮件/SMTP/短信/Webhook
- **8种通知事件**：订单成交/订单撤销/风控触发/熔断触发/策略启动/策略停止/系统告警/每日报告
- **用户级渠道配置**：每个用户独立配置
- **消息中心**：铃铛红点/下拉列表/通知列表页

### 🔐 安全与权限
- **RBAC权限体系**：3种预设角色（超级管理员/策略管理员/只读观察员）
- **60+细粒度权限点**：资源:动作级别控制
- **JWT HttpOnly Cookie**：防XSS攻击
- **API限流**：滑动窗口限流（100次/分钟）
- **Docker容器沙箱**：自定义策略隔离执行
- **AES-256-GCM加密**：敏感配置加密存储
- **审计日志**：全操作追溯

### 📱 多端支持
- **Web控制台**：Vue 3 + TypeScript + Element Plus
- **移动端H5**：响应式设计，自适应手机/平板
- **uni-app**：App/小程序跨端框架
- **PWA**：离线缓存支持


## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          用户层                                             │
│  Web控制台  │  手机App  │  小程序(H5/微信/抖音/支付宝/飞书)                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                          接入层                                             │
│  REST API (FastAPI 80+接口)  │  WebSocket  │  统一认证(JWT+HttpOnly Cookie) │
├─────────────────────────────────────────────────────────────────────────────┤
│                          业务层                                             │
│  策略层(20内置+自定义) │ 执行层(8执行器) │ 风控层(6规则+4级熔断)           │
│  回测层(双引擎) │ 分析层(归因/Brinson) │ 优化层(Optuna)                   │
│  因子层(33因子) │ 通知层(7渠道) │ AI层(sklearn/LSTM/Kronos)               │
├─────────────────────────────────────────────────────────────────────────────┤
│                          数据层                                             │
│  13数据源 + 内置数据源 │ SQLAlchemy ORM(15+表) │ LRU缓存                   │
├─────────────────────────────────────────────────────────────────────────────┤
│                          集成层                                             │
│  8交易接口 │ 7通知渠道 │ 第三方服务                                         │
└─────────────────────────────────────────────────────────────────────────────┘
```


## 📁 工程结构

```
agiquant/
├── src/                        # 源码根目录
│   ├── api/                    # API 接口层（26个文件）
│   ├── core/                   # 核心业务逻辑
│   │   ├── data/               # 数据源层（13个适配器 + 内置数据）
│   │   ├── backtest/           # 回测层（双引擎 + 组合回测）
│   │   ├── strategy/           # 策略引擎（组合运行 + 热加载）
│   │   ├── execution/          # 交易执行层（8个执行器）
│   │   ├── analysis/           # 分析层（归因/Brinson/风险指标）
│   │   ├── optimizer/          # 优化层（Optuna + 组合优化）
│   │   ├── ai/                 # AI层（sklearn/LSTM/Kronos）
│   │   ├── factors/            # ★ 因子层（33个因子 + 评估）
│   │   ├── notification/       # ★ 通知层（7个渠道）
│   │   ├── sandbox/            # ★ 沙箱层（Docker隔离）
│   │   ├── models/             # 数据模型
│   │   ├── storage/            # 存储层（ORM 15+表）
│   │   ├── account/            # 账户管理
│   │   ├── security/           # 安全模块（AES-256-GCM）
│   │   └── utils/              # 工具函数
│   ├── strategies/             # ★ 策略实现（20个策略 + 自定义目录）
│   ├── model/                  # ★ Kronos AI模型
│   ├── config/                 # 配置层
│   ├── web/                    # ★ Vue3 前端（20+页面）
│   ├── uni_app/                # uni-app 移动端
│   └── main.py                 # 应用入口
├── test/                       # 测试目录
├── sh/                         # 脚本目录（10个）
├── docs/                       # 文档目录（29个）
├── db/                         # 数据库脚本
├── data/                       # 运行时数据
├── requirements.txt            # 依赖清单
├── .env.example                # 环境变量模板
└── README.md                   # 本文件
```


## 🚀 快速开始

### 环境要求

| 配置项 | 最低要求 | 推荐配置 |
|--------|---------|----------|
| CPU | 2核 | 4核以上 |
| 内存 | 4GB | 8GB以上 |
| 硬盘 | 10GB | 50GB以上 |
| Python | 3.12+ | 3.12 |
| Node.js | 16+ | 18+ |
| 操作系统 | Linux/macOS/Windows | Ubuntu 22.04+ |

### 一键启动（推荐）

```bash
# 1. 克隆仓库
git clone <repository_url> agiquant
cd agiquant

# 2. 一键启动所有服务
./sh/manage.sh start
```

### 手动安装

```bash
# 1. 后端安装
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# 编辑 .env，配置 AITRADING_MASTER_KEY

# 2. 数据库初始化
python sh/init_db.py

# 3. 前端安装
cd src/web
npm install --registry=https://registry.npmmirror.com

# 4. 启动服务（后台运行）
./sh/manage.sh start
```

### 访问控制台

| 服务 | 地址 |
|------|------|
| 前端控制台 | http://localhost:3000 |
| 后端API | http://localhost:8000 |
| API文档 | http://localhost:8000/docs |

**默认账号**：admin / 123456


## 📊 核心策略列表（20个江恩策略）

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

### 统一管理脚本（推荐）

```bash
# 启动所有服务
./sh/manage.sh start

# 停止所有服务
./sh/manage.sh stop

# 重启服务
./sh/manage.sh restart [backend|frontend|all]

# 查看状态
./sh/manage.sh status [backend|frontend|all]

# 查看日志
./sh/manage.sh logs [行数] [backend|frontend|all]

# 构建前端
./sh/manage.sh build frontend

# 安装前端依赖
./sh/manage.sh install frontend
```

### 后端独立管理

```bash
./sh/agiquant.sh start|stop|restart|status|logs|info
```

### 前端独立管理

```bash
./sh/web.sh start|stop|restart|status|logs|build|install
```

### 功能验证

```bash
./sh/verify.sh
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

- 项目主页：https://gitee.com/liebin/agiquant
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

*添加时请备注"AgiQuant咨询"或具体需求，以便更快响应*

---
