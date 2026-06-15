# AgiQuant

AI Quantitative Trading System Based on Gann Theory

[中文文档](README.md) | [English Documentation](README.en.md)

## 📖 Introduction

**AgiQuant** is a professional quantitative trading system. Its core strategy is based on the pattern recognition and momentum exhaustion mechanisms of **W.D. Gann's trading theory**, integrating AI technology to automate strategy execution and continuous optimization.

**Chinese name "吉宽 (Jí Kuān)"** : Symbolizes "auspiciousness and abundance," implying smooth trading and broad returns.

| Project Info | Description |
|--------------|-------------|
| Project Name | AgiQuant |
| Current Version | V5.2 |
| Core Strategy | Gann Pattern Recognition + Momentum Exhaustion + Strict Risk Control |
| Language | Python 3.8+ (Backend) + Vue/uni-app (Frontend) |
| Target Markets | China A-shares, Domestic Futures, Hong Kong Stocks, US Stocks |

## ✨ Key Features

### Trading Strategies
- **9 core quantitative strategies**: Trend Following, Reversal, Double Bottom, Breakout, Top/Bottom Reversal, Exhaustion Gap, 50% Retracement, Volume Confirmation
- Gann theory-based reversal day pattern recognition
- Automatic exhaustion gap detection
- Multi-strategy parallel execution

### Data & Execution
- **20+ data sources**: TqSdk, miniQMT, MyQuant, JoinQuant, RiceQuant, Tushare, Tiger Brokers, Futu, Interactive Brokers, etc.
- **8 trading interfaces**: TqSdk, CTP, miniQMT, MyQuant, Tiger Brokers, Futu, Interactive Brokers, Kuanrui OES
- Automatic data source failover
- Order timeout and retry mechanism

### Risk Control System
- 5% max risk per trade
- Daily trade count/loss limits
- Dynamic trailing stop loss
- Automatic holiday adjustment

### Analysis & Optimization
- Position management and real-time equity calculation
- Performance attribution (by symbol/signal type/direction/holding period/market regime)
- Optuna-based parameter optimization
- VectorBT backtesting with dynamic slippage model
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
│  Strategy │ Execution │ Risk │ Analysis │ Optimization │
├─────────────────────────────────────────────────────────┤
│                    Data Layer                           │
│  Data Source Interface │ SQLite │ LRU Cache            │
├─────────────────────────────────────────────────────────┤
│                 Integration Layer                       │
│  20+ Data Sources │ 8+ Trading APIs │ 3rd Party Svcs   │
└─────────────────────────────────────────────────────────┘
```

## 📁 Project Structure

```
AgiQuant/
├── config/                  # Configuration management
├── core/                    # Core business logic
│   ├── data/               # Data source adapters (20+)
│   ├── strategy/           # Strategy engine (9 strategies)
│   ├── execution/          # Trading executors (8)
│   ├── analysis/           # Position management, attribution
│   ├── optimizer/          # Optuna optimization
│   ├── backtest/           # VectorBT backtesting
│   ├── storage/            # SQLite database
│   └── security/           # AES-256-GCM encryption
├── api/                    # FastAPI routes (12 modules)
├── web/                    # Web console (Jinja2+Bootstrap)
├── uni_app/                # uni-app multi-platform project
├── data/                   # Data storage directory
├── log/                    # Log directory
├── tests/                  # Unit tests
├── scripts/                # Utility scripts
├── docs/                   # Documentation
├── main.py                 # Application entry point
├── requirements.txt        # Dependencies
└── .env.example            # Environment template
```

## 🚀 Quick Start

### Requirements

| Item | Minimum | Recommended |
|------|---------|-------------|
| CPU | 2 cores | 4+ cores |
| RAM | 4GB | 8GB+ |
| Storage | 10GB | 50GB+ |
| Python | 3.8+ | 3.10+ |
| OS | Linux/macOS/Windows | Ubuntu 20.04+ |

### Installation

```bash
# 1. Clone repository
git clone https://gitee.com/liebin/agiquant.git
cd agiquant

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env file with your settings (especially AITRADING_MASTER_KEY)

# 5. Initialize database
python -c "from core.storage.database import Database; Database()._init_db()"

# 6. Start server
uvicorn main:app --host 0.0.0.0 --port 8000
```

### Access Web Console

Open `http://localhost:8000` in your browser

- Default username: `admin`
- Default password: `admin123` (change after first login)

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

## 📈 Performance Attribution

Multi-dimensional performance analysis:
- By symbol
- By signal type
- By direction (long/short)
- By holding period
- By market regime

## 🔧 Configuration

Main configuration files:

| File | Description |
|------|-------------|
| `.env` | Environment variables (sensitive info) |
| `config/strategies.yaml` | Strategy parameters |
| `data/futures_config_default.csv` | Futures contract configs |
| `data/holidays.json` | Holiday schedule |

**Hot-reload**: Changes made in console take effect immediately.

## 📚 Documentation

- [System Architecture Guide](docs/architecture.md)
- [Trading Rules Whitepaper](docs/trading_rules.md)
- [API Documentation](docs/api.md)
- [Configuration Reference](docs/configuration.md)
- [Installation Guide](docs/installation.md)

## 🤝 Contributing

1. Fork the repository
2. Create a `feat_xxx` branch
3. Commit your changes
4. Submit a Pull Request

## 📄 License

This project is licensed under the **GNU Affero General Public License v3.0 (AGPL-3.0)**.

See the [LICENSE](LICENSE) file for details.

## 💬 Technical Support & Services

If you encounter any issues or need technical services, feel free to contact the author:

- 🤖 **AI Customer Service Development**: Intelligent Q&A, auto-reply, multi-channel integration
- 🧠 **LLM Application Development**: Model fine-tuning, Prompt engineering, RAG systems
- 💻 **Software Development**: Java&Python backend, quantitative systems, data processing
- 📈 **Quantitative Strategy Development**: Factor mining, backtesting systems, live trading integration
- 🔧 **Custom Development**: Tailored AI quantitative solutions

<img src="img/author_qrcode.jpg" alt="Author WeChat QR Code" width="200" />

---

**AgiQuant — Make Quantitative Trading Broader**
