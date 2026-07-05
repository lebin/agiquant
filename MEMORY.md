# AgiQuant 项目级持久知识

## 项目概况

**AgiQuant（吉宽）** 是基于江恩（W.D. Gann）交易理论的AI量化交易系统，融合AGI理念。

- **技术栈**：FastAPI + Vue3 SPA，单服务部署端口8000
- **系统版本**：V5.3.0（V9.5风控升级后）
- **测试**：814 passed, 1 skipped
- **数据库**：SQLite默认，可选PostgreSQL

## 核心架构（V9.5）

```
TradingScheduler（定时调度盘前/盘中/盘后）
    ↓
策略插件（V9.5做多7规则+做空4规则）
    ↓
SignalRouter（4种执行模式：回测/仿真/实盘自动/实盘手动）
    ↓
TradePipeline（月度频率→熔断→跳空→闸门→N值仓位→Tick合规→下单）
    ↓
ExecutorFactory（8个交易执行器）
```

## 实时推送架构

```
RealtimeHub（异步事件中心，单例）
    ├── ws/market/{symbol}   → 行情推送（10Hz）
    ├── ws/trade             → 交易推送（信号/订单/持仓）
    └── ws/monitor           → 监控推送（风控/策略/通知）
```

## 关键目录

| 目录 | 内容 | 文件数 |
|------|------|--------|
| `src/core/risk/` | V9.5风控引擎 | 22个模块 |
| `src/core/strategy/` | 策略引擎+管道+调度器 | 19个文件 |
| `src/strategies/` | V9.5策略（做多7+做空4+成交量+市场强弱） | 9个文件 |
| `src/core/data/` | 数据源（17个适配器） | 33个文件 |
| `src/core/execution/` | 交易执行器 | 14个文件 |
| `src/api/` | API层（含3个WebSocket端点） | 34个文件 |
| `src/web/` | Vue3前端 | 44个页面 |

## V9.5风控模块（src/core/risk/）

| 模块 | 功能 |
|------|------|
| n_value_engine.py | N值动态计算（10%→5%缩减） |
| gann_point_calculator.py | 江恩点换算（3点=1N值） |
| tick_size_manager.py | Tick Size合规取整 |
| circuit_breaker_engine.py | 5级熔断状态机 |
| gap_detector.py | 跳空检测（>1江恩点否决） |
| reentry_gate.py | 三重熔断闸门 |
| dynamic_position_engine.py | 动态仓位（6位小数） |
| volatility_calculator.py | VI波动率（20日ATR/60日ATR） |
| market_isolation_engine.py | 市场隔离矩阵 |
| pyramid_manager.py | 金字塔加仓（5点间距） |
| reverse_position.py | 反转头寸 |
| monthly_frequency_breaker.py | 月度频率熔断 |
| silent_period_manager.py | 夜盘静默期 |
| capital_withdrawal_manager.py | 强制提现 |
| sector_exposure.py | 板块敞口（20%上限） |
| reserve_pool.py | 备选池轮动 |
| performance_radar.py | 绩效雷达图 |
| extreme_event_handler.py | 极端事件处理 |

## V9.5策略（src/strategies/）

| 文件 | 功能 |
|------|------|
| gann_base.py | 策略基类 |
| gann_long_rules.py | 做多7规则（支撑、趋势确认、突破回调、脱缰野马、50%回撤、双底、衰竭缺口） |
| gann_short_rules.py | 做空4规则（阻力、趋势确认、突破追空、涨停反转） |
| volume_strategy.py | 成交量确认 |
| market_strength.py | 市场强弱4阶段 |
| auto_optimizer.py | 自动参数优化 |
| market_adaptation.py | 市场自适应 |

## WebSocket API

| 端点 | 主题 | 用途 |
|------|------|------|
| `/api/v1/ws/market/{symbol}` | market_data | 实时行情推送（10Hz） |
| `/api/v1/ws/trade` | trade.signal/order/position | 交易信号、订单状态、持仓变动 |
| `/api/v1/ws/monitor` | risk.*/monitor.*/notification | 风控事件、策略状态、系统通知 |

## V9.5回测API

| 端点 | 用途 |
|------|------|
| `POST /api/v1/backtest/v95` | V9.5策略事件驱动回测 |
| `GET /api/v1/backtest/v95/strategies` | 获取所有V9.5策略列表 |

## 启动命令

```bash
# 启动服务
sh/agiquant.sh start

# CLI查询
sh/agiquant-cli.sh kline jm09 -n 5
sh/agiquant-cli.sh quote IC09
sh/agiquant-cli.sh data future_kline
```

## 登录凭据

- 用户名: admin
- 密码: admin123

## 已知待完成项

1. 移动端PWA支持
