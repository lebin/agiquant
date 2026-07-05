# AgiQuant

AI Quantitative Trading System Based on Gann Theory


## 📖 Introduction

**AgiQuant** is a professional quantitative trading system. Its core strategy is based on the pattern recognition and momentum exhaustion mechanisms of **W.D. Gann's trading theory**, integrating AI technology to automate strategy execution and continuous optimization.

**Chinese name "吉宽 (Jí Kuān)"** : Symbolizes "auspiciousness and abundance," implying smooth trading and broad returns.

| Project Info | Description |
|--------------|-------------|
| Project Name | AgiQuant |
| Current Version | V5.3.0 |
| Core Strategy | Gann Pattern Recognition + Momentum Exhaustion + Strict Risk Control |
| Language | Python 3.12 (Backend) + Vue 3/Element Plus (Frontend) |
| Target Markets | China A-shares, Domestic Futures, HK Stocks, US Stocks, Cryptocurrency |


## ✨ Key Features

### 📊 Market Data
- **17 K-line periods**: Tick, 1m, 3m, 5m, 15m, 30m, 45m, 1h, 2h, 4h, 6h, 12h, 1d, 1w, 1M, 3M, 1Y
- **Real-time quotes**: WebSocket push with on-demand subscription
- **13 data source adapters**: Built-in (works out of the box), TqSdk, miniQMT, MyQuant (gm), JoinQuant, RiceQuant, Tushare, TickFlow, Tiger Brokers, Futu, Interactive Brokers, Kuanrui OES, AKShare
- **Multi-market**: Futures / A-Shares / HK & US Stocks / Funds / Indices / Crypto
- **Smart symbol search**: Futures product code → dominant contract auto-conversion, contract abbreviation expansion
- **Watchlist management**: Add/remove/persist favorites
- **Local K-line data management**: Auto-download, smart incremental update (morning/evening strategies on trading days, forced full update)

### 📈 Strategy System
- **V9.5 Strategy System**: 7 Long Rules + 4 Short Rules + Volume Confirmation + Market Strength 4-Stage
- **13 V9.5 Strategies**: Support Buy, Trend Confirmation Buy, Breakout Pullback Buy, Breakout Chase, 50% Retracement Buy, Double Bottom Buy, Exhaustion Gap Buy, Resistance Sell, Trend Confirmation Sell, Breakdown Short, Limit Up Reversal Short, Market Strength, Volume Confirmation
- **20 Core Quantitative Strategies**: Trend Following, Trend Reversal, Double Bottom, Breakout, Top/Bottom Reversal, Exhaustion Gap, 50% Retracement, Volume Confirmation, etc.
- **Online Strategy Workshop**: Monaco Editor (same as VS Code) for coding, debugging, saving and deploying custom strategies
- **Multi-strategy Combination**: Parallel / Voting / Master-Slave / Layered modes
- **Hot Deployment**: Code takes effect instantly without restart
- **Strategy Export**: JSON / Backtrader / vnpy / miniQMT compatible formats
- **Strategy Template Library**: Quick instance creation from built-in strategies

### 🔬 Factor & Indicator Library
- **33 built-in factors**: 17 technical (RSI, MACD, BOLL, KDJ, ADX, ATR, CCI, DMI, TRIX, PSY, MOMENTUM, MFI, OBV, VOL_RATIO, BB_WIDTH, Aroon, BIAS) + 16 fundamental (PE, PB, ROE, ROA, Growth, Size, etc.)
- **Factor evaluation**: IC/IR calculation, group return analysis, correlation matrix
- **Custom factor registration**: Add new factors online
- **Factor caching**: LRU cache for faster backtesting

### ⚙️ Backtesting & Optimization
- **Dual Backtesting Engines**: VectorBT vectorized (ultra-fast) + Event-driven (precision)
- **V9.5 Backtest Integration**: EventDrivenEngine + TradePipeline full risk control chain
- **Portfolio Backtesting**: Equal weight / Signal-weighted / Risk parity / Max Sharpe
- **17 K-line Periods Supported**
- **Parameter Optimization**: Optuna Bayesian optimization + Grid search
- **Visualization**: Equity curve, drawdown curve, monthly heatmap, position changes, return distribution
- **Equity Curve Charts**: CLI generates PNG format equity curve charts (backtest/simulation/live)
- **Professional Metrics**: Total return, annualized return, Sharpe ratio, Sortino ratio, Calmar ratio, max drawdown, win rate, P&L ratio, expectancy, profit factor

### 🛡️ Risk Control
- **22 V9.5 Risk Modules**: N-Value Engine, Gann Point Calculator, Tick Size Manager, Market Isolation, Volatility Calculator, Dynamic Position Engine, Gap Detector, Circuit Breaker Engine, Pyramid Manager, Reverse Position, Monthly Frequency, Silent Period, Capital Withdrawal, Profit Ratio Checker, Sector Exposure, Reserve Pool, Performance Radar, Extreme Event Handler, etc.
- **4-Level Circuit Breaker**: Warning / Restrict / Pause / Emergency
- **Trade Pipeline**: Monthly Frequency → Circuit Breaker → Gap → Gate → N-Value Position → Tick Compliance → Order
- **Real-time Monitoring Dashboard**: Total positions, risk exposure, daily P&L, alerts
- **Full Audit Trail**

### 💹 Trade Execution
- **8 execution adapters**: TqSdk, CTP (Standard/Test/Mini), miniQMT, MyQuant, Tiger Brokers, Futu, Interactive Brokers, Kuanrui OES
- **Order management**: Create / Cancel / Query / Details
- **Idempotent order protection**: Prevents duplicate orders
- **Order timeout monitoring**: Auto-cancel and resend
- **Fill reports**: WebSocket real-time push

### 📊 Portfolio & Attribution
- **Portfolio overview**: Total assets, market value, available funds, total return
- **Position details**: Symbol, quantity, avg price, current price, P&L
- **Asset allocation**: Pie chart visualization
- **Equity curve**: Multi-period switching
- **Brinson attribution**: Allocation effect, selection effect, interaction effect (3D analysis)

### 🤖 AI Capabilities
- **scikit-learn (default)**: Lightweight ML models (Random Forest, Gradient Boosting, Logistic Regression)
- **PyTorch LSTM (optional)**: Deep learning time-series prediction
- **Kronos Financial Model**: 102M parameter financial K-line foundation model for price prediction, volatility prediction, and signal generation
- **AI signal confirmation**: Strategy signals can be confirmed by AI models

### 🔔 Notifications
- **7 notification channels**: In-app, WeCom, DingTalk, Email, SMTP, SMS, Webhook
- **8 event types**: Order filled, order cancelled, risk triggered, circuit breaker, strategy started, strategy stopped, system alert, daily report
- **Per-user channel configuration**: Independent config per user
- **Notification center**: Bell icon badge / dropdown list / notification page

### 🔐 Security & Permissions
- **RBAC permission system**: 3 preset roles (Super Admin / Strategy Admin / Read-only Observer)
- **60+ fine-grained permissions**: Resource:Action level control
- **JWT HttpOnly Cookie**: Anti-XSS protection
- **API rate limiting**: Sliding window (100 req/min)
- **Docker sandbox**: Isolated custom strategy execution
- **AES-256-GCM encryption**: Encrypted storage for sensitive configs
- **Audit logging**: Full operation traceability

### 📱 Multi-Platform
- **Web Console**: Vue 3 + Element Plus, 58 functional pages
- **CLI Command Line Tools**: 12 commands (data query/backtest/reports/config/trade management)
- **Mobile H5**: Responsive design for phone/tablet
- **uni-app**: Cross-platform App/Mini Program framework (reserved)


## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           User Layer                                        │
│  Web Console  │  Mobile App  │  Mini Programs (WeChat/Douyin/Alipay)       │
├─────────────────────────────────────────────────────────────────────────────┤
│                           Access Layer                                      │
│  REST API (FastAPI 250+ endpoints)  │  WebSocket  │  JWT+HttpOnly Cookie   │
├─────────────────────────────────────────────────────────────────────────────┤
│                           Business Layer                                    │
│  Strategy(20 built-in+custom) │ Execution(8 adapters) │ Risk(6 rules+4 CB) │
│  Backtest(dual engine) │ Analysis(Brinson) │ Optimizer(Optuna)             │
│  Factors(33) │ Notifications(7 channels) │ AI(sklearn/LSTM/Kronos)         │
├─────────────────────────────────────────────────────────────────────────────┤
│                           Data Layer                                        │
│  13 Data Sources + Built-in │ SQLAlchemy ORM(15+ tables) │ LRU Cache       │
├─────────────────────────────────────────────────────────────────────────────┤
│                           Integration Layer                                 │
│  8 Trading Interfaces │ 7 Notification Channels │ 3rd Party Services        │
└─────────────────────────────────────────────────────────────────────────────┘
```


## 📁 Project Structure

```
agiquant/
├── src/                        # Source code root
│   ├── api/                    # API layer (31 modules, 250+ endpoints)
│   ├── core/                   # Core business logic (14 sub-modules)
│   │   ├── data/               # Data sources (13 adapters + local K-line mgmt)
│   │   ├── backtest/           # Backtesting (dual engine + portfolio)
│   │   ├── strategy/           # Strategy engine (combination + hot-loading)
│   │   ├── execution/          # Trade execution (8 adapters)
│   │   ├── analysis/           # Analysis (attribution/Brinson/risk metrics)
│   │   ├── optimizer/          # Optimizer (Optuna + portfolio optimization)
│   │   ├── ai/                 # AI layer (sklearn/LSTM/Kronos)
│   │   ├── factors/            # Factor layer (33 factors + evaluation)
│   │   ├── notification/       # Notification layer (7 channels)
│   │   ├── sandbox/            # Sandbox (Docker isolation)
│   │   ├── models/             # Data models
│   │   ├── storage/            # Storage (ORM 15+ tables)
│   │   ├── account/            # Account management
│   │   ├── security/           # Security module (AES-256-GCM)
│   │   └── utils/              # Utilities
│   ├── strategies/             # Strategy implementations (20 + custom dir)
│   ├── model/                  # Kronos AI model
│   ├── cli/                    # CLI tools
│   ├── config/                 # Configuration
│   ├── web/                    # Vue3 frontend (35 pages)
│   ├── uni_app/                # uni-app mobile (reserved)
│   └── main.py                 # FastAPI application entry
├── test/                       # Tests
├── sh/                         # Shell scripts
│   ├── agiquant.sh             # Service mgmt + K-line data sync
│   ├── agiquant-cli.sh         # CLI query tool
│   ├── init_db.py              # Database initialization
│   ├── run_all_tests.sh        # Run all tests
│   └── sync_futures_config.sh  # Sync futures config
├── sh/                         # Shell scripts
├── docs/                       # Documentation
│   ├── 01-核心文档/            # System design / API / rules / specs
│   ├── 02-开发测试/            # Dev environment / testing
│   ├── 03-部署运维/            # Deployment / ops / config
│   └── 04-交接辅助/            # Handover / known issues
├── data/                       # Runtime data
│   ├── code/d/                 # Standardized K-line CSV (by exchange/symbol)
│   ├── original/new/d/         # Raw downloaded data
│   ├── last/                   # Status tracking (download/convert dates)
│   ├── base/                   # Symbol code mappings
│   ├── main/                   # Main contract mappings
│   └── equity/                 # Dividend/split data
├── db/                         # Database scripts
├── setup.py                    # Installation config
├── requirements.txt            # Dependencies
└── .env.example                # Environment template
```


## 🚀 Quick Start

### Requirements

| Item | Minimum | Recommended |
|------|---------|-------------|
| CPU | 2 cores | 4+ cores |
| RAM | 4GB | 8GB+ |
| Storage | 10GB | 50GB+ |
| Python | 3.12+ | 3.12 |
| Node.js | 16+ | 18+ |
| OS | Linux/macOS/Windows | Ubuntu 22.04+ |

### One-Click Install & Start (Recommended)

```bash
# 1. Clone repository
git clone https://gitee.com/liebin/agiquant.git
cd agiquant

# 2. Install backend dependencies
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env, set AITRADING_MASTER_KEY

# 3. Initialize database
python sh/init_db.py

# 4. Install frontend dependencies & build
cd src/web
npm install --registry=https://registry.npmmirror.com
npm run build
cd ../..

# 5. Start service
./sh/agiquant.sh start
```

### Access Web Console

| Service | URL |
|---------|-----|
| Web Console | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |

**Default account**: admin / 123456


## 🔧 Service Management

### Backend Service

```bash
./sh/agiquant.sh start           # Start service
./sh/agiquant.sh stop            # Stop service
./sh/agiquant.sh restart         # Restart service
./sh/agiquant.sh status          # Check status
./sh/agiquant.sh logs            # View logs
./sh/agiquant.sh logs -n 100     # View last 100 lines
./sh/agiquant.sh info            # Service info
```

### K-line Data Sync

```bash
./sh/agiquant.sh kline           # Smart incremental update (auto-detect morning/evening/full)
./sh/agiquant.sh kline --force   # Force full update
./sh/agiquant.sh kline --check   # Check data status only
```

### CLI Command Line Tools

```bash
# Data Query
python -m src.cli kline --symbol rb2510.SHFE -n 10      # K-line data
python -m src.cli quote --symbols AU2506.SHFE            # Real-time quotes

# Strategy Backtest
python -m src.cli backtest --strategy s_v95_long_rule1_support --symbol rb2501 --start 2025-01-01 --end 2025-12-31
python -m src.cli backtest --list                        # List all V9.5 strategies
python -m src.cli backtest --chart <task_id>             # Generate equity curve chart

# Report Management
python -m src.cli report summary                         # Backtest summary statistics
python -m src.cli report trades --symbol rb2501          # Trade details query
python -m src.cli report performance                     # Account performance report

# Configuration Management
python -m src.cli config show                            # System config overview
python -m src.cli config list                            # System parameters list
python -m src.cli config exchange                        # Exchange config (88 symbols)

# Trade Management
python -m src.cli trade plan list                        # Trade plan list
python -m src.cli trade plan create --name "Test" --mode simulation --capital 100000
python -m src.cli trade sim start --strategy <id> --symbol rb2501
python -m src.cli trade sim chart <plan_id>              # Generate equity curve chart
python -m src.cli trade signal list                      # Pending signal list
python -m src.cli trade scheduler status                 # Scheduler status

# System Management
python -m src.cli data --task future_kline               # Futures K-line download
python -m src.cli position list                          # Position list
python -m src.cli order list                             # Order list
python -m src.cli risk status                            # Risk control status
```

### Utility Scripts

```bash

```


## 📊 V9.5 Strategy List (13 Gann Strategies)

| ID | Strategy ID | Strategy Name | Type |
|----|-------------|---------------|------|
| L1 | s_v95_long_rule1_support | Gann Long - Support Buy | Long |
| L2 | s_v95_long_rule2_trend | Gann Long - Trend Confirmation Buy | Long |
| L3 | s_v95_long_rule3_safest | Gann Long - Breakout Pullback Buy | Long |
| L4 | s_v95_long_rule6_breakout | Gann Long - Breakout Chase | Long |
| L5 | s_v95_long_rule7_fifty | Gann Long - 50% Retracement Buy | Long |
| L6 | s_v95_long_rule8_double | Gann Long - Double Bottom Buy | Long |
| L7 | s_v95_long_rule9_exhaustion | Gann Long - Exhaustion Gap Buy | Long |
| S1 | s_v95_short_rule1_resistance | Gann Short - Resistance Sell | Short |
| S2 | s_v95_short_rule2_trend | Gann Short - Trend Confirmation Sell | Short |
| S3 | s_v95_short_rule6_breakdown | Gann Short - Breakdown Short | Short |
| S4 | s_v95_short_rule10_limit_up | Gann Short - Limit Up Reversal Short | Short |
| A1 | s_v95_market_strength | Market Strength 4-Stage | Auxiliary |
| A2 | s_v95_volume_confirm | Volume Confirmation | Auxiliary |


## 🖥️ Frontend Pages

| Category | Page | Description |
|----------|------|-------------|
| Dashboard | Dashboard | System overview / total assets / equity curve |
| Market | Market Center | Multi-market real-time quotes / watchlist |
| | K-line Chart | ECharts candlestick + 17 periods + indicators + AI commentary |
| | AI Analysis | AI-driven market analysis |
| | AI Prediction | Kronos model price prediction |
| Strategy | Strategy Templates | 20 built-in strategies browse/start/stop |
| | Strategy Workshop | Monaco Editor online coding/debug/deploy |
| | Strategy Instances | Instance management / parameter config |
| | Strategy Combos | Multi-strategy combination config |
| | Backtest | Dual-engine backtest / visualization |
| | Optimizer | Optuna Bayesian optimization / grid search |
| Trading | Trade Templates | Trading strategy template management |
| | Trade Plans | Plan create/execute/track |
| | Trade Signals | Real-time signal push/confirm |
| | Trade Details | Order fill records |
| | Positions | Position details / P&L stats |
| | Accounts | Trading account config/connect |
| Reports | Account Performance | Account-level performance / attribution |
| | Account Report | Single account detailed report |
| | Plan Performance | Plan-level performance tracking |
| | Plan Report | Single plan detailed report |
| Config | Data Sources | 13 data source config/enable |
| | Trading Interfaces | 8 adapter config/connect |
| | Trading Interface Configs | Adapter parameter details |
| | Third-Party Credentials | Platform API credentials |
| | Factor Library | 33 factor config/evaluation |
| | AI Models | sklearn/LSTM/Kronos config |
| Monitor | Notification Center | Notification management |
| | Strategy Monitor | Strategy runtime monitoring |
| | Fund Monitor | Capital/margin monitoring |
| | API Monitor | API call monitoring |
| | System Monitor | System resource/performance monitoring |
| System | Users | User CRUD / role assignment |
| | Roles & Permissions | RBAC roles / 60+ permission points |
| | Audit Log | Full operation audit trail |


## 📚 Documentation

Detailed documentation in `docs/` directory:

| Directory | Contents |
|-----------|----------|
| 01-核心文档 | System design, requirements, API docs, trading rules, project structure, K-line data spec, frontend design |
| 02-开发测试 | Dev environment setup, code style, Git workflow, testing guide, adding data sources/interfaces/strategy plugins |
| 03-部署运维 | Installation guide, configuration reference, deployment, operations manual, troubleshooting |
| 04-交接辅助 | Handover checklist, contacts, known issues, next steps |
| Root | Frontend full-feature test cases, market center/K-line/datasource test cases, full-stack dev spec |


## 🤝 Contributing

1. Fork the repository
2. Create a `feat_xxx` branch
3. Commit your changes
4. Submit a Pull Request


## 📄 License

This project is licensed under the **GNU Affero General Public License v3.0 (AGPL-3.0)**.

See the [LICENSE](LICENSE) file for details.


## 📧 Contact

- Repository: [https://gitee.com/liebin/agiquant](https://gitee.com/liebin/agiquant)
- Issues: Submit via Gitee Issues
- Author Email: lebin_zheng@foxmail.com


## 💬 Technical Support & Services

If you encounter any issues or require the following technical services, feel free to contact the author:

- 🤖 **AI Customer Service System**: Intelligent Q&A, auto-reply, multi-channel integration
- 🧠 **LLM Application Development**: Model fine-tuning, Prompt Engineering, RAG systems
- 💻 **Software Development**: Java & Python backend, quantitative systems, data processing
- 📈 **Quantitative Strategy Development**: Factor mining, backtesting systems, live trading
- 🔧 **Custom Development**: Tailored AI quantitative solutions

<img src="img/author_qrcode.jpg" alt="Author WeChat QR Code" width="200" />

**Scan QR code with WeChat to add the author, please state your purpose**

*Please mention "AgiQuant" or your specific needs when adding for faster response*

---
