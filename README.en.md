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
- **20 core quantitative strategies**: Trend Following, Trend Reversal, Double Bottom, Breakout, Top/Bottom Reversal, Exhaustion Gap, 50% Retracement, Volume Confirmation, Single Bottom, Triple Bottom, Percentage Retracement, Three-Week Rule, 5/7 Point Rule, New High/Low Momentum, Safest Entry, Fast Market, Gann Time Cycle, Gann Angles, Resonance/Vibration
- **Online strategy workshop**: Monaco Editor (same as VS Code) for coding, debugging, saving and deploying custom strategies
- **Multi-strategy combination**: Parallel / Voting / Master-Slave / Layered modes
- **Hot deployment**: Code takes effect instantly without restart
- **Strategy export**: JSON / Backtrader / vnpy / miniQMT compatible formats
- **Strategy template library**: Quick instance creation from 20 built-in strategies

### 🔬 Factor & Indicator Library
- **33 built-in factors**: 17 technical (RSI, MACD, BOLL, KDJ, ADX, ATR, CCI, DMI, TRIX, PSY, MOMENTUM, MFI, OBV, VOL_RATIO, BB_WIDTH, Aroon, BIAS) + 16 fundamental (PE, PB, ROE, ROA, Growth, Size, etc.)
- **Factor evaluation**: IC/IR calculation, group return analysis, correlation matrix
- **Custom factor registration**: Add new factors online
- **Factor caching**: LRU cache for faster backtesting

### ⚙️ Backtesting & Optimization
- **Dual backtesting engines**: VectorBT vectorized (ultra-fast) + Event-driven (precision)
- **Portfolio backtesting**: Equal weight / Signal-weighted / Risk parity / Max Sharpe
- **17 K-line periods supported**
- **Parameter optimization**: Optuna Bayesian optimization + Grid search
- **Visualization**: Equity curve, drawdown curve, monthly heatmap, position changes, return distribution
- **Professional metrics**: Total return, annualized return, Sharpe ratio, max drawdown, win rate, P&L ratio, VaR, CVaR, Sortino ratio, Calmar ratio

### 🛡️ Risk Control
- **6 risk rules**: Position limits, max per-trade amount, daily loss limit, trade frequency limit, blacklist, stop-loss/take-profit
- **4-level circuit breaker**: Warning / Restrict / Pause / Emergency
- **4 circuit breaker types**: Price change / Loss / Drawdown / Position
- **Optimistic lock concurrency control**: Prevents rule conflicts
- **Real-time monitoring dashboard**: Total positions, risk exposure, daily P&L, alerts
- **Full audit trail**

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
- **Web Console**: Vue 3 + Element Plus, 35 functional pages
- **CLI Tools**: agiquant (service management) + agiquant-cli (market/kline/backtest queries)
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
├── tools/                      # Utility scripts
│   ├── fix_and_retrade.py      # Error recovery & re-trade
│   ├── monitor_sim_trading.py  # Sim trading monitor
│   ├── run_sim_trading.py      # Sim trading runner
│   └── setup_sim_trading.py    # Sim trading setup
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

### CLI Query Tool

```bash
# Market quotes
./sh/agiquant-cli.sh quote rb    # Query rebar (螺纹钢) real-time quote
./sh/agiquant-cli.sh quote jm    # Query coking coal (焦煤) real-time quote

# K-line data
./sh/agiquant-cli.sh kline rb 1d 100   # Rebar daily, latest 100 bars
./sh/agiquant-cli.sh kline jm 15m 50   # Coking coal 15-min, latest 50 bars

# Symbol search
./sh/agiquant-cli.sh search steel     # Search symbols
```

### Utility Scripts

```bash
# Simulated trading
python tools/setup_sim_trading.py    # Configure simulated trading
python tools/run_sim_trading.py       # Start simulated trading
python tools/monitor_sim_trading.py   # Monitor simulated trading
python tools/fix_and_retrade.py       # Error recovery & re-trade
```


## 📊 Core Strategies

| ID | Strategy Name | Type | Frequency | Markets |
|----|---------------|------|-----------|---------|
| S01 | TrendFollowStrategy | Trend Following | Daily | Futures, Stocks |
| S02 | TrendReversalStrategy | Trend Reversal | Daily | Futures, Stocks |
| S03 | DoubleBottomStrategy | Pattern Trading | Daily | Futures, Stocks |
| S04 | BreakoutStrategy | Breakout | Daily | Futures, Stocks |
| S05 | RDPTopStrategy | Reversal | Daily | Futures, Stocks |
| S06 | RDPBottomStrategy | Reversal | Daily | Futures, Stocks |
| S07 | ExhaustionGapStrategy | Momentum | Daily | Futures, Stocks |
| S08 | FiftyPercentRetracementStrategy | Retracement | Daily | Futures, Stocks |
| S09 | VolumeConfirmationStrategy | Filter | Signal Filter | All Markets |
| S10 | GannTimeCycleStrategy | Time Cycle | Daily | Futures, Stocks |
| S11 | GannAnglesStrategy | Angles | Daily | Futures, Stocks |
| S12 | SingleBottomStrategy | Pattern Trading | Daily | Futures, Stocks |
| S13 | TripleBottomStrategy | Pattern Trading | Daily | Futures, Stocks |
| S14 | PercentageRetracementStrategy | Retracement | Daily | Futures, Stocks |
| S15 | ThreeWeekRuleStrategy | Time Rule | Weekly | Futures, Stocks |
| S16 | FiveSevenPointStrategy | Price Rule | Daily | Futures, Stocks |
| S17 | NewHighLowStrategy | Momentum | Daily | Futures, Stocks |
| S18 | SafestEntryStrategy | Entry Point | Daily | Futures, Stocks |
| S19 | FastMarketStrategy | Market Regime | Daily | Futures, Stocks |
| S20 | ResonanceStrategy | Multi-Factor | Daily | Futures, Stocks |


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
