# AgiQuant

AI Quantitative Trading System Based on Gann Theory


## 📖 Introduction

**AgiQuant** is a professional quantitative trading system. Its core strategy is based on the pattern recognition and momentum exhaustion mechanisms of **W.D. Gann's trading theory**, integrating AI technology to automate strategy execution and continuous optimization.

**Chinese name "吉宽 (Jí Kuān)"** : Symbolizes "auspiciousness and abundance," implying smooth trading and broad returns.

| Project Info | Description |
|--------------|-------------|
| Project Name | AgiQuant |
| Current Version | V5.2.0 |
| Core Strategy | Gann Pattern Recognition + Momentum Exhaustion + Strict Risk Control |
| Language | Python 3.9+ (Backend) + Vue/uni-app (Frontend) |
| Target Markets | China A-shares, Domestic Futures, Hong Kong Stocks, US Stocks |


## ✨ Key Features

### Trading Strategies
- **9 core quantitative strategies**: Trend Following, Reversal, Double Bottom, Breakout, Top/Bottom Reversal, Exhaustion Gap, 50% Retracement, Volume Confirmation
- Gann theory-based reversal day pattern recognition
- Automatic exhaustion gap detection
- Multi-strategy parallel execution
- **Plugin-based strategy management**: Dynamically load custom strategies

### Data & Execution
- **20+ data sources**: Built-in (ready-to-use), TqSdk, miniQMT, MyQuant, JoinQuant, RiceQuant, Tushare, Tiger Brokers, Futu, Interactive Brokers, etc.
- **8 trading interfaces**: TqSdk, CTP, miniQMT, MyQuant, Tiger Brokers, Futu, Interactive Brokers, Kuanrui OES
- Automatic data source failover
- Order timeout and retry mechanism

### Backtesting Engines
- **VectorBT vectorized backtesting**: High-speed backtesting for large-scale parameter scanning
- **Event-driven backtesting**: Supports minute/daily bars, multi-symbol parallel

### Risk Control System
- 5% max risk per trade
- Daily trade count/loss limits
- Dynamic trailing stop loss
- Automatic holiday adjustment

### Analysis & Optimization
- Position management and real-time equity calculation
- Performance attribution (by symbol/signal type/direction/holding period/market regime)
- Optuna-based parameter optimization
- Automatic strategy report generation

### Security & Multi-Platform
- AES-256-GCM encryption for third-party configs and account passwords
- Web Console + App + H5 + Mini Programs (WeChat/Douyin/Alipay/Feishu)


## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    User Layer                           │
│  Web Console │ Mobile App │ Mini Programs              │
├─────────────────────────────────────────────────────────┤
│                   Access Layer                          │
│  REST API (FastAPI) │ WebSocket │ JWT Auth             │
├─────────────────────────────────────────────────────────┤
│                   Business Layer                        │
│  Strategy(Plugin) │ Execution │ Risk │ Analysis │ Opt  │
├─────────────────────────────────────────────────────────┤
│                    Data Layer                           │
│  Built-in + Adapters │ SQLAlchemy ORM │ LRU Cache      │
├─────────────────────────────────────────────────────────┤
│                 Integration Layer                       │
│  20+ Data Sources │ 8+ Trading APIs │ 3rd Party Svcs   │
└─────────────────────────────────────────────────────────┘
```


## 📁 Project Structure

```
agiquant/
├── src/                    # Source code root
│   ├── api/                # API layer
│   ├── core/               # Core business logic
│   │   ├── data/           # Data sources (built-in + adapters)
│   │   ├── backtest/       # Backtesting engines
│   │   ├── strategy/       # Strategy engine (plugin-based)
│   │   ├── execution/      # Trading execution
│   │   ├── analysis/       # Analysis layer
│   │   ├── optimizer/      # Optimization layer
│   │   ├── ai/             # AI layer
│   │   ├── models/         # Data models
│   │   ├── storage/        # Storage (ORM)
│   │   ├── account/        # Account management
│   │   ├── security/       # Security module
│   │   └── utils/          # Utilities
│   ├── config/             # Configuration
│   ├── web/                # Web console
│   ├── uni_app/            # uni-app mobile
│   └── main.py             # Application entry
├── test/                   # Tests
├── sh/                     # Scripts
├── docs/                   # Documentation
├── db/                     # Database scripts
├── data/                   # Runtime data
├── requirements.txt        # Dependencies
├── setup.py                # Installation script
├── .env.example            # Environment template
└── README.md               # Chinese README
```


## 🚀 Quick Start

### Requirements

| Item | Minimum | Recommended |
|------|---------|-------------|
| CPU | 2 cores | 4+ cores |
| RAM | 4GB | 8GB+ |
| Storage | 10GB | 50GB+ |
| Python | 3.9+ | 3.11 |
| OS | Linux/macOS/Windows | Ubuntu 22.04+ |

### One-Click Start (Recommended)

```bash
# 1. Clone repository
git clone https://gitee.com/liebin/agiquant.git
cd agiquant

# 2. One-click start
./sh/agiquant.sh start
```

The startup script automatically handles: environment check → virtual environment creation → dependency installation → config generation → database initialization → service startup

### Manual Installation

```bash
# 1. Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# Edit .env, set AITRADING_MASTER_KEY

# 4. Initialize database
python sh/init_db.py

# 5. Start service
./sh/agiquant.sh start
```

### Access Web Console

Open `http://localhost:8000` in your browser

- No login required in development mode
- JWT authentication recommended for production


## 📊 Core Strategies

| ID | Strategy Name | Type | Description |
|----|---------------|------|-------------|
| S01 | TrendFollowStrategy | Trend Following | 20/50 MA + ADX trend filter |
| S02 | TrendReversalStrategy | Trend Reversal | MA death/golden cross |
| S03 | DoubleBottomStrategy | Pattern Trading | Double/triple bottom pattern |
| S04 | BreakoutStrategy | Breakout | High/low breakout + volume confirmation |
| S05 | RDPTopStrategy | Reversal | Gann top reversal day |
| S06 | RDPBottomStrategy | Reversal | Gann bottom reversal day |
| S07 | ExhaustionGapStrategy | Momentum | Exhaustion gap detection |
| S08 | FiftyPercentRetracementStrategy | Retracement | Key support/resistance levels |
| S09 | VolumeConfirmationStrategy | Filter | Volume-based signal filtering |


## 🔧 Service Management

```bash
# Start service
./sh/agiquant.sh start

# Stop service
./sh/agiquant.sh stop

# Restart service
./sh/agiquant.sh restart

# Check status
./sh/agiquant.sh status

# View logs (follow mode)
./sh/agiquant.sh logs

# View logs (with line limit)
./sh/agiquant.sh logs -n 100

# View service info
./sh/agiquant.sh info
```


## 📚 Documentation

Detailed documentation is available in the `docs/` directory:

| Directory | Documents |
|-----------|-----------|
| Project Overview | Project Name Description |
| Technical Architecture | System Architecture, Project Structure, Technology Selection, Database Design, API Design |
| Business Logic | Trading Rules, Strategy Development Specs, Strategy Writing Guide, K-Line Data Specs, Data Dictionary |
| Deployment & Ops | Installation Guide, Configuration Reference, Deployment Guide, Operations Manual, Troubleshooting |
| API Docs | REST API, WebSocket API, Error Codes |
| Development Guide | Dev Environment Setup, Code Style, Git Workflow, Testing Guide, Adding Data Sources, Adding Trading Interfaces, Adding Strategy Plugins |
| Database | ER Diagram, Table Structure, Data Migration |
| Data Files | Mapping File Field Descriptions |
| Handover | Handover Checklist, Contacts, Known Issues, Next Steps |


## 🤝 Contributing

1. Fork the repository
2. Create a `feat_xxx` branch
3. Commit your changes
4. Submit a Pull Request

Please refer to `docs/06-开发指南/Git工作流.md` and `docs/06-开发指南/代码规范.md` for detailed guidelines.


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
- 📈 **Quantitative Strategy Development**: Factor mining, backtesting systems, live trading integration
- 🔧 **Custom Development**: Tailored AI quantitative solutions based on your requirements

<img src="img/author_qrcode.jpg" alt="Author WeChat QR Code" width="200" />

**Scan QR code with WeChat to add the author, please state your purpose**

*Please mention "AgiQuant" or your specific needs when adding for faster response*

---

**AgiQuant — Make Quantitative Trading Broader**
```

---
