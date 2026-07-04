# AgiQuant 核心交易管道架构改造方案

> 基于深度分析结果，统一旧版 AutoTrader 与新版策略插件体系，构建统一交易管道。

---

## 一、现状问题

| 层级 | 旧版（AutoTrader） | 新版（插件体系） | 冲突 |
|------|-------------------|-----------------|------|
| 信号 | FuturesSignalDetector 硬编码5种形态,返回dict | BaseStrategy.on_bar(Bar) → TradingSignal | 两套并行,新版未接入 |
| 确认 | SignalConfirmer 连续N根K线确认 | 无（策略自行决定） | 无统一确认层 |
| 风控 | RiskManager.calculate_position_size 旧接口 | RiskManager.calculate_position V9.5接口 | V9.5引擎空转 |
| 下单 | executor.order_stock() 直调 | TradeEngine.place_order() | 两条独立路径 |
| 计划 | trade_plans raw SQL + SubPlanManager 纯内存 | 无 | 无持久化、无自动分仓 |
| 模式 | 回测/仿真/实盘无区分 | 同一路径 | 实盘缺审批 |

---

## 二、目标架构

```
BaseStrategy Plugins (S01-S20)
        │ on_bar(bar) → TradingSignal
        ▼
  ┌──────────────┐
  │ SignalRouter  │── backtest/simulation: auto match plan → pipeline
  │  信号路由器   │── live_manual: enqueue → approval queue
  └──────┬───────┘── live_auto: auto match plan → pipeline
         │ RoutedSignal
         ▼
  ┌──────────────┐
  │ PlanManager   │── trade_plans (DB, ORM)
  │  计划管理器   │── sub_plans (DB, ORM)
  └──────┬───────┘── auto_split(): 按权重分配子计划资金
         │ plan.equity, sub_plan.equity
         ▼
  ┌──────────────┐
  │ TradePipeline │── V9.5 Risk Check (熔断/跳空/闸门)
  │  交易管道     │── DynamicPositionEngine (N值+VI+Tick)
  └──────┬───────┘── Executor (unified)
         │ Order
         ▼
  ┌──────────────┐
  │ TradeEngine   │── place_order() → DB + execution
  │  交易引擎     │
  └──────────────┘
```

---

## 三、组件设计

### 3.1 SignalRouter（信号路由器）

**新文件**: `src/core/strategy/signal_router.py`

#### 运行模式枚举

```python
class ExecutionMode(str, Enum):
    BACKTEST = "backtest"        # 回测
    SIMULATION = "simulation"    # 仿真
    LIVE_AUTO = "live_auto"      # 实盘自动审批
    LIVE_MANUAL = "live_manual"  # 实盘手动审批（默认）
```

#### 数据模型

```python
class PendingSignal(BaseModel):
    """审批队列中的信号"""
    id: str                                    # 信号ID
    signal: TradingSignal                      # 原始信号
    matched_plan_id: Optional[str] = None      # 匹配的计划ID
    status: str = "pending"                    # pending/approved/rejected/expired
    created_at: datetime
    expires_at: datetime                       # 超时自动过期（默认30分钟）
    user_id: str                               # 所属用户

class RoutedSignal(BaseModel):
    """已路由信号（通过审批或自动匹配后）"""
    signal: TradingSignal
    plan_id: str                               # 目标计划ID
    sub_plan_id: Optional[str] = None          # 目标子计划ID
    auto_execute: bool                         # 是否自动执行
```

#### 核心逻辑

```python
class SignalRouter:
    def __init__(self, mode: ExecutionMode, plan_manager: "PlanManager"):
        self.mode = mode
        self.plan_manager = plan_manager
        self._pending: Dict[str, PendingSignal] = {}  # id → PendingSignal
        self._history: List[RoutedSignal] = []

    def route(self, signal: TradingSignal) -> Optional[RoutedSignal]:
        """主路由入口"""
        if signal.action == SignalAction.HOLD:
            return None

        # 1. 基础验证
        if not self._validate(signal):
            return None

        # 2. 匹配计划
        plan = self.plan_manager.match_signal(signal)
        if not plan:
            logger.warning(f"无匹配计划: {signal.symbol} {signal.strategy_id}")
            return None

        # 3. 根据模式路由
        if self.mode == ExecutionMode.BACKTEST:
            return self._to_routed(signal, plan, auto_execute=True)

        if self.mode == ExecutionMode.SIMULATION:
            return self._to_routed(signal, plan, auto_execute=True)

        if self.mode == ExecutionMode.LIVE_AUTO:
            return self._to_routed(signal, plan, auto_execute=True)

        # LIVE_MANUAL
        return self._enqueue(signal, plan)

    def approve(self, signal_id: str) -> Optional[RoutedSignal]:
        """审批通过（仅LIVE_MANUAL模式调用）"""
        pending = self._pending.get(signal_id)
        if not pending or pending.status != "pending":
            return None
        pending.status = "approved"
        return self._to_routed(pending.signal, pending.matched_plan_id,
                               auto_execute=True)

    def reject(self, signal_id: str) -> bool:
        """审批拒绝"""
        pending = self._pending.get(signal_id)
        if not pending:
            return False
        pending.status = "rejected"
        return True

    def get_pending_signals(self, user_id: str) -> List[PendingSignal]:
        """获取待审批信号列表"""
        self._expire_old_signals()
        return [s for s in self._pending.values()
                if s.status == "pending" and s.user_id == user_id]

    def _enqueue(self, signal: TradingSignal, plan) -> None:
        """加入审批队列"""
        ps = PendingSignal(
            id=str(uuid.uuid4()),
            signal=signal,
            matched_plan_id=plan.id,
            user_id=plan.user_id,
            expires_at=datetime.now() + timedelta(minutes=30),
        )
        self._pending[ps.id] = ps
        logger.info(f"信号进入审批队列: {ps.id}")
        return None

    def _to_routed(self, signal, plan, auto_execute) -> RoutedSignal:
        """构造已路由信号"""
        # 查找合适的子计划
        sub_plan = self.plan_manager.find_sub_plan(plan.id, signal.symbol)
        rs = RoutedSignal(
            signal=signal, plan_id=plan.id,
            sub_plan_id=sub_plan.id if sub_plan else None,
            auto_execute=auto_execute,
        )
        self._history.append(rs)
        return rs
```

#### 计划匹配规则

PlanMatcher 逻辑内嵌在 PlanManager 中:

1. 遍历用户所有 `active` 状态的交易计划
2. 检查计划的 `strategy_ids` 是否包含信号的 `strategy_id`
3. 检查计划的 `symbol_filter` 是否允许该品种（为空=全允许）
4. 按匹配度评分，返回最佳计划

---

### 3.2 PlanManager（计划管理器）

**新文件**: `src/core/strategy/plan_manager.py`

#### 数据库表设计

**表1: trade_plans（交易计划）**

```sql
CREATE TABLE trade_plans (
    id              TEXT PRIMARY KEY,          -- 计划UUID
    user_id         TEXT NOT NULL,             -- 用户ID
    name            TEXT NOT NULL,             -- 计划名称
    description     TEXT,                      -- 描述
    mode            TEXT NOT NULL DEFAULT 'simulation',  -- backtest/simulation/live
    status          TEXT NOT NULL DEFAULT 'draft',       -- draft/active/paused/terminated
    initial_capital REAL NOT NULL DEFAULT 0,   -- 初始资金
    current_equity  REAL NOT NULL DEFAULT 0,   -- 当前权益
    strategy_ids    TEXT,                      -- JSON: 绑定的策略ID列表
    symbol_filter   TEXT,                      -- JSON: 品种白名单（空=全允许）
    auto_approve    INTEGER DEFAULT 0,         -- 是否自动审批（实盘模式）
    risk_config     TEXT,                      -- JSON: 风控参数覆盖
    created_at      TEXT DEFAULT (datetime('now')),
    updated_at      TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id)
);
CREATE INDEX idx_trade_plans_user ON trade_plans(user_id);
CREATE INDEX idx_trade_plans_status ON trade_plans(status);
```

**表2: sub_plans（子计划/MECU）**

```sql
CREATE TABLE sub_plans (
    id              TEXT PRIMARY KEY,          -- 子计划UUID
    plan_id         TEXT NOT NULL,             -- 所属计划ID
    name            TEXT NOT NULL,             -- 子计划名称
    allocated_capital REAL NOT NULL DEFAULT 0, -- 分配资金
    current_equity  REAL NOT NULL DEFAULT 0,   -- 当前权益
    weight          REAL NOT NULL DEFAULT 1.0, -- 权重（用于自动分仓）
    assigned_markets TEXT,                     -- JSON: 分配的市场列表
    assigned_symbols TEXT,                     -- JSON: 分配的品种列表
    status          TEXT NOT NULL DEFAULT 'active',  -- active/paused/terminated
    tier            TEXT DEFAULT 'L1',         -- L1/L2/L3 账户等级
    created_at      TEXT DEFAULT (datetime('now')),
    updated_at      TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (plan_id) REFERENCES trade_plans(id) ON DELETE CASCADE
);
CREATE INDEX idx_sub_plans_plan ON sub_plans(plan_id);
```

**表3: signal_approvals（信号审批记录）**

```sql
CREATE TABLE signal_approvals (
    id              TEXT PRIMARY KEY,
    signal_id       TEXT NOT NULL,             -- 信号UUID
    signal_data     TEXT NOT NULL,             -- JSON: 完整信号数据
    plan_id         TEXT,                      -- 匹配的计划ID
    sub_plan_id     TEXT,                      -- 匹配的子计划ID
    user_id         TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'pending',  -- pending/approved/rejected/expired
    reviewed_by     TEXT,                      -- 审批人
    reviewed_at     TEXT,                      -- 审批时间
    created_at      TEXT DEFAULT (datetime('now')),
    expires_at      TEXT                       -- 过期时间
);
CREATE INDEX idx_signal_approvals_status ON signal_approvals(status, user_id);
```

#### ORM 模型

```python
# 在 src/core/storage/orm/models.py 中新增

class TradePlanModel(Base):
    __tablename__ = "trade_plans"
    id = Column(String(64), primary_key=True)
    user_id = Column(String(64), nullable=False)
    name = Column(String(200), nullable=False)
    description = Column(Text)
    mode = Column(String(20), nullable=False, default="simulation")
    status = Column(String(20), nullable=False, default="draft")
    initial_capital = Column(Float, nullable=False, default=0)
    current_equity = Column(Float, nullable=False, default=0)
    strategy_ids = Column(Text)        # JSON
    symbol_filter = Column(Text)       # JSON
    auto_approve = Column(Boolean, default=False)
    risk_config = Column(Text)         # JSON
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

class SubPlanModel(Base):
    __tablename__ = "sub_plans"
    id = Column(String(64), primary_key=True)
    plan_id = Column(String(64), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    allocated_capital = Column(Float, nullable=False, default=0)
    current_equity = Column(Float, nullable=False, default=0)
    weight = Column(Float, nullable=False, default=1.0)
    assigned_markets = Column(Text)    # JSON
    assigned_symbols = Column(Text)    # JSON
    status = Column(String(20), nullable=False, default="active")
    tier = Column(String(8), default="L1")
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

class SignalApprovalModel(Base):
    __tablename__ = "signal_approvals"
    id = Column(String(64), primary_key=True)
    signal_id = Column(String(64), nullable=False)
    signal_data = Column(Text, nullable=False)   # JSON
    plan_id = Column(String(64))
    sub_plan_id = Column(String(64))
    user_id = Column(String(64), nullable=False)
    status = Column(String(20), nullable=False, default="pending")
    reviewed_by = Column(String(64))
    reviewed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.now)
    expires_at = Column(DateTime)
```

#### PlanManager 核心逻辑

```python
class PlanManager:
    """计划管理器 - 持久化 + 自动分仓"""

    def __init__(self, db_session):
        self.db = db_session

    def create_plan(self, user_id: str, name: str, initial_capital: float,
                    strategy_ids: List[str], mode: str = "simulation",
                    sub_plan_configs: List[dict] = None) -> TradePlanModel:
        """创建计划并自动分仓
        
        sub_plan_configs: [{"name": "期货子计划", "weight": 0.6, "markets": ["futures"]}, ...]
        """
        plan = TradePlanModel(
            id=str(uuid.uuid4()), user_id=user_id, name=name,
            initial_capital=initial_capital, current_equity=initial_capital,
            strategy_ids=json.dumps(strategy_ids), mode=mode,
        )
        self.db.add(plan)

        # 自动分仓
        if sub_plan_configs:
            self._auto_split(plan, sub_plan_configs)
        else:
            # 默认：创建一个全市场子计划
            self._auto_split(plan, [{"name": "默认子计划", "weight": 1.0, "markets": []}])

        self.db.commit()
        return plan

    def _auto_split(self, plan: TradePlanModel, configs: List[dict]):
        """按权重自动分配资金到子计划"""
        total_weight = sum(c.get("weight", 1.0) for c in configs)
        for cfg in configs:
            w = cfg.get("weight", 1.0)
            alloc = plan.initial_capital * (w / total_weight) if total_weight > 0 else 0
            sp = SubPlanModel(
                id=str(uuid.uuid4()), plan_id=plan.id, name=cfg["name"],
                allocated_capital=alloc, current_equity=alloc,
                weight=w,
                assigned_markets=json.dumps(cfg.get("markets", [])),
            )
            self.db.add(sp)

    def match_signal(self, signal: TradingSignal) -> Optional[TradePlanModel]:
        """为信号匹配最合适的计划"""
        plans = self.db.query(TradePlanModel).filter(
            TradePlanModel.status == "active",
        ).all()

        for plan in plans:
            # 检查策略ID匹配
            strategy_ids = json.loads(plan.strategy_ids or "[]")
            if strategy_ids and signal.strategy_id not in strategy_ids:
                continue
            # 检查品种白名单
            symbol_filter = json.loads(plan.symbol_filter or "[]")
            if symbol_filter and signal.symbol not in symbol_filter:
                continue
            return plan
        return None

    def find_sub_plan(self, plan_id: str, symbol: str) -> Optional[SubPlanModel]:
        """为品种找到合适的子计划（市场匹配）"""
        subs = self.db.query(SubPlanModel).filter(
            SubPlanModel.plan_id == plan_id,
            SubPlanModel.status == "active",
        ).all()

        market = self._detect_market(symbol)
        for sp in subs:
            markets = json.loads(sp.assigned_markets or "[]")
            if not markets or market in markets:
                return sp
        return subs[0] if subs else None

    def update_equity(self, plan_id: str, pnl: float):
        """交易成交后更新计划和子计划权益"""
        plan = self.db.query(TradePlanModel).get(plan_id)
        if plan:
            plan.current_equity += pnl
            plan.updated_at = datetime.now()
        self.db.commit()

    def _detect_market(self, symbol: str) -> str:
        import re
        s = symbol.upper()
        if re.match(r'^[A-Z]+\d+$', s):
            return "futures"
        if re.match(r'^\d{6}$', s):
            return "a_stock"
        if s.startswith("ZS_"):
            return "index"
        return "unknown"
```

---

### 3.3 TradePipeline（交易管道）

**新文件**: `src/core/strategy/trade_pipeline.py`

#### 统一管道设计

```python
class TradePipeline:
    """统一交易管道
    
    流程: Signal → Risk Check → Position Sizing → Order
    
    三种模式差异仅在 SignalRouter 层处理，
    本层对 backtest/simulation/live 完全一致。
    """

    def __init__(self, config=None):
        # V9.5 引擎
        self.risk_manager = RiskManager(config)
        self.circuit_breaker = CircuitBreakerEngine()
        self.gap_detector = GapDetector()
        self.reentry_gate = ReentryGate()
        self.position_engine = DynamicPositionEngine(
            n_value_engine=self.risk_manager.n_value_engine,
        )
        self.tick_manager = TickSizeManager()

        # 执行
        self.executor_factory = ExecutorFactory()
        self.trade_engine = None  # 延迟初始化

    def execute(self, routed: RoutedSignal,
                plan_equity: float,
                contract_multiplier: float = 1.0,
                prices_history=None,
                bar_index: int = 0) -> Optional[Order]:
        """执行一笔交易（全链路）
        
        Returns:
            Order: 成功下单的订单
            None: 被风控拦截或计算结果为0
        """
        signal = routed.signal

        # ── Step 1: 熔断检查 ──
        if not self._check_circuit_breaker(plan_equity):
            return None

        # ── Step 2: 跳空检查 ──
        if not self._check_gap(signal, prices_history):
            return None

        # ── Step 3: 重入闸门 ──
        if not self._check_reentry(bar_index, plan_equity):
            return None

        # ── Step 4: 动态仓位计算 ──
        direction = "long" if signal.is_buy else "short"
        position_qty = self.position_engine.calculate_position(
            plan_equity=plan_equity,
            symbol=signal.symbol,
            entry_price=signal.price,
            direction=direction,
            contract_multiplier=contract_multiplier,
            prices_history=prices_history,
            stop_loss_price=signal.stop_loss,
        )
        if position_qty <= 0:
            logger.info(f"仓位计算为0, 跳过: {signal.symbol}")
            return None

        # ── Step 5: Tick Size 合规取整 ──
        stop_loss = signal.stop_loss
        if stop_loss is not None:
            stop_loss = self.tick_manager.round_stop_loss(
                stop_loss, direction, signal.symbol
            )

        # ── Step 6: 下单 ──
        order = self._place_order(signal, position_qty, stop_loss)
        return order

    def record_trade_result(self, pnl: float, symbol: str = ""):
        """成交后记录结果（更新N值引擎状态）"""
        self.risk_manager.record_trade_result(pnl, symbol)
        if pnl < 0:
            self.reentry_gate.record_stop_loss(0)  # bar_index由调用方管理
        else:
            self.reentry_gate.record_profit()

    def on_new_bar(self):
        """新K线时调用"""
        self.reentry_gate.on_new_bar()

    def _check_circuit_breaker(self, plan_equity: float) -> bool:
        level = self.circuit_breaker.update(plan_equity, plan_equity)
        if not self.circuit_breaker.can_open_position():
            logger.warning(f"熔断拦截: {level.value}")
            return False
        return True

    def _check_gap(self, signal: TradingSignal, prices_history) -> bool:
        if prices_history is None or len(prices_history) < 2:
            return True
        prev_close = prices_history["close"].iloc[-2]
        current_open = prices_history["open"].iloc[-1]
        tick = self.tick_manager.get_tick_size(signal.symbol)
        result = self.gap_detector.check_gap_simple(prev_close, current_open, tick)
        if result.is_vetoed:
            logger.info(f"跳空否决: {result.reason}")
            return False
        return True

    def _check_reentry(self, bar_index: int, plan_equity: float) -> bool:
        result = self.reentry_gate.check_reentry(bar_index, plan_equity)
        if not result.is_allowed:
            logger.info(f"闸门否决: {result.reason}")
            return False
        return True

    def _place_order(self, signal, qty, stop_loss) -> Order:
        side = OrderSide.BUY if signal.is_buy else OrderSide.SELL
        executor = self.executor_factory.get_executor(signal.symbol)
        order = executor.order_stock(
            account="", stock_code=signal.symbol,
            order_type="limit", order_volume=qty,
            price=signal.price,
        )
        return order
```

---

### 3.4 旧版 AutoTrader 改造

**修改文件**: `src/core/strategy/auto_trader.py`

改造策略: **保留类名和生命周期接口,内部替换为新管道**。

```python
class AutoTrader:
    """策略自动开仓引擎（改造后）
    
    改造要点:
    - 删除 FuturesSignalDetector 引用
    - 用 PluginLoader 获取 BaseStrategy 实例
    - 用 SignalRouter 替代 SignalConfirmer
    - 用 TradePipeline 替代直接 executor 调用
    """

    def __init__(self, config, mode: ExecutionMode = ExecutionMode.LIVE_MANUAL):
        self.config = config
        self.strategy_id = config.get('STRATEGY_ID', 'default')
        self.status = 'stopped'
        self.mode = mode

        # 新组件
        self.plan_manager = PlanManager(db_session)
        self.signal_router = SignalRouter(mode, self.plan_manager)
        self.pipeline = TradePipeline(config)

        # 策略插件（替代 FuturesSignalDetector）
        from src.core.strategy.plugin_loader import plugin_loader
        self._plugin_loader = plugin_loader
        self._strategy_instance = None  # 延迟实例化

    def start(self):
        if self.status == 'running':
            return
        self.status = 'running'
        self._ensure_strategy_loaded()
        logger.info(f"策略 [{self.strategy_id}] 已启动")

    def on_new_bar(self, symbol: str, bar: Bar):
        """新K线触发（改造后）"""
        if self.status != 'running':
            return

        self._ensure_strategy_loaded()

        # 1. 策略插件产生信号
        signal = self._strategy_instance.on_bar(bar)
        if not signal:
            return

        # 2. 信号路由
        routed = self.signal_router.route(signal)
        if not routed:
            return

        # 3. 获取计划权益
        plan = self.plan_manager.get_plan(routed.plan_id)
        if not plan:
            return

        # 4. 通过管道执行
        order = self.pipeline.execute(
            routed,
            plan_equity=plan.current_equity,
            contract_multiplier=self._get_multiplier(symbol),
            prices_history=self._get_history(symbol),
        )

        if order:
            logger.info(f"策略开单: {symbol} {order.side} {order.quantity} @ {order.price}")

    def _ensure_strategy_loaded(self):
        if self._strategy_instance is None:
            cls = self._plugin_loader.get_strategy_class(self.strategy_id)
            if cls:
                self._strategy_instance = cls(self.config)
                self._strategy_instance.init()
```

---

### 3.5 回测引擎适配

**修改文件**: `src/core/backtest/event_driven_engine.py`

回测引擎需适配新管道，主要改动:

1. 在回测循环中创建 `ExecutionMode.BACKTEST` 的 SignalRouter
2. 每根 Bar 触发策略后，信号经过 SignalRouter → TradePipeline
3. 用回测虚拟执行器替代真实执行器

```python
class EventDrivenEngine:
    """事件驱动回测引擎（改造后）"""

    def __init__(self, config):
        # 新管道（回测模式）
        self.plan_manager = InMemoryPlanManager()  # 回测用内存版
        self.signal_router = SignalRouter(
            ExecutionMode.BACKTEST, self.plan_manager
        )
        self.pipeline = TradePipeline(config)
        self.pipeline.executor_factory = BacktestExecutorFactory()  # 虚拟执行器

    def run_bar(self, bar: Bar):
        """单根Bar处理"""
        # 策略产生信号
        signal = self.strategy.on_bar(bar)
        if not signal:
            return

        # 路由
        routed = self.signal_router.route(signal)
        if not routed:
            return

        # 管道执行
        self.pipeline.execute(
            routed,
            plan_equity=self.current_equity,
            contract_multiplier=self.multiplier,
            prices_history=self.history_df,
            bar_index=self.bar_index,
        )
        self.pipeline.on_new_bar()
```

---

## 四、需要修改的文件清单

### 新增文件 (6个)

| 文件 | 说明 |
|------|------|
| `src/core/strategy/signal_router.py` | 信号路由器,含审批队列 |
| `src/core/strategy/plan_manager.py` | 计划管理器,ORM版+自动分仓 |
| `src/core/strategy/trade_pipeline.py` | 统一交易管道 |
| `src/core/account/in_memory_plan_manager.py` | 回测用内存版PlanManager |
| `db/migrations/003_trade_plans.sql` | 数据库迁移脚本 |
| `test/unit/test_pipeline/` | 管道测试目录 |

### 修改文件 (8个)

| 文件 | 修改内容 |
|------|---------|
| `src/core/strategy/auto_trader.py` | 删除 FuturesSignalDetector,接入 PluginLoader + SignalRouter + TradePipeline |
| `src/core/strategy/strategy_manager.py` | 适配新 AutoTrader 构造函数,传入 ExecutionMode |
| `src/core/storage/orm/models.py` | 新增 TradePlanModel, SubPlanModel, SignalApprovalModel |
| `src/core/backtest/event_driven_engine.py` | 适配新管道,回测模式使用 InMemoryPlanManager |
| `src/api/admin_api.py` | trade_plans 接口改为 ORM 查询,新增审批接口 |
| `src/core/strategy/__init__.py` | 导出新组件 |
| `src/api/v1_api.py` | 注册新路由(信号审批) |
| `docs/V9.5-upgrade-plan.md` | 更新集成进度 |

### 不修改的文件

- `src/core/strategy/signals.py` — 保留但标记 deprecated,AutoTrader 不再调用
- `src/core/strategy/signal_confirmer.py` — 保留,可用于管道内的确认层扩展
- `src/core/risk/*.py` — V9.5引擎保持不变,已被 TradePipeline 引用

---

## 五、数据库迁移脚本

```sql
-- db/migrations/003_trade_plans.sql
-- AgiQuant V9.5 交易管道改造 - 数据库迁移

BEGIN;

-- 1. 创建交易计划表
CREATE TABLE IF NOT EXISTS trade_plans (
    id              TEXT PRIMARY KEY,
    user_id         TEXT NOT NULL,
    name            TEXT NOT NULL,
    description     TEXT,
    mode            TEXT NOT NULL DEFAULT 'simulation',
    status          TEXT NOT NULL DEFAULT 'draft',
    initial_capital REAL NOT NULL DEFAULT 0,
    current_equity  REAL NOT NULL DEFAULT 0,
    strategy_ids    TEXT,
    symbol_filter   TEXT,
    auto_approve    INTEGER DEFAULT 0,
    risk_config     TEXT,
    created_at      TEXT DEFAULT (datetime('now')),
    updated_at      TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_trade_plans_user ON trade_plans(user_id);
CREATE INDEX IF NOT EXISTS idx_trade_plans_status ON trade_plans(status);

-- 2. 创建子计划表
CREATE TABLE IF NOT EXISTS sub_plans (
    id                TEXT PRIMARY KEY,
    plan_id           TEXT NOT NULL,
    name              TEXT NOT NULL,
    allocated_capital REAL NOT NULL DEFAULT 0,
    current_equity    REAL NOT NULL DEFAULT 0,
    weight            REAL NOT NULL DEFAULT 1.0,
    assigned_markets  TEXT,
    assigned_symbols  TEXT,
    status            TEXT NOT NULL DEFAULT 'active',
    tier              TEXT DEFAULT 'L1',
    created_at        TEXT DEFAULT (datetime('now')),
    updated_at        TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (plan_id) REFERENCES trade_plans(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_sub_plans_plan ON sub_plans(plan_id);

-- 3. 创建信号审批表
CREATE TABLE IF NOT EXISTS signal_approvals (
    id          TEXT PRIMARY KEY,
    signal_id   TEXT NOT NULL,
    signal_data TEXT NOT NULL,
    plan_id     TEXT,
    sub_plan_id TEXT,
    user_id     TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'pending',
    reviewed_by TEXT,
    reviewed_at TEXT,
    created_at  TEXT DEFAULT (datetime('now')),
    expires_at  TEXT
);
CREATE INDEX IF NOT EXISTS idx_sig_approvals_status ON signal_approvals(status, user_id);

-- 4. 迁移现有 trade_plans 数据（如果旧表存在）
INSERT OR IGNORE INTO trade_plans (id, user_id, name, mode, status, initial_capital, current_equity, created_at)
SELECT
    CAST(id AS TEXT), user_id, name,
    COALESCE(mode, 'simulation'),
    COALESCE(status, 'draft'),
    COALESCE(capital_used, 0),
    COALESCE(total_pnl, 0),
    created_at
FROM trade_plans_old
WHERE EXISTS (SELECT 1 FROM sqlite_master WHERE type='table' AND name='trade_plans_old');

COMMIT;
```

---

## 六、测试计划

### 6.1 单元测试

| 测试文件 | 覆盖内容 |
|---------|---------|
| `test/unit/test_pipeline/test_signal_router.py` | SignalRouter 路由逻辑、审批队列、模式切换 |
| `test/unit/test_pipeline/test_plan_manager.py` | PlanManager CRUD、自动分仓、信号匹配 |
| `test/unit/test_pipeline/test_trade_pipeline.py` | TradePipeline 全链路、V9.5引擎拦截 |
| `test/unit/test_pipeline/test_integration.py` | SignalRouter + PlanManager + TradePipeline 集成 |

### 6.2 关键测试用例

```python
# SignalRouter 测试
def test_backtest_auto_match():
    """回测模式: 信号自动匹配计划,无需审批"""

def test_live_manual_requires_approval():
    """实盘手动模式: 信号进入审批队列"""

def test_signal_reject_non_matching_plan():
    """信号不匹配任何计划时返回None"""

def test_approval_timeout():
    """审批超时自动过期"""

# PlanManager 测试
def test_auto_split_by_weight():
    """按权重自动分仓: 60/40分配"""

def test_match_signal_by_strategy_id():
    """按策略ID匹配计划"""

def test_match_signal_by_symbol_filter():
    """按品种白名单过滤"""

def test_update_equity_on_trade():
    """成交后更新计划和子计划权益"""

# TradePipeline 测试
def test_circuit_breaker_blocks_trade():
    """熔断状态拦截交易"""

def test_gap_detector_blocks_trade():
    """跳空超过阈值拦截交易"""

def test_reentry_gate_blocks_after_3_losses():
    """连续3次止损后禁止开仓"""

def test_position_calculation_uses_n_value():
    """仓位计算使用N值引擎"""

def test_full_pipeline_backtest():
    """回测模式全链路: 信号→路由→管道→虚拟下单"""
```

### 6.3 集成测试

```python
def test_auto_trader_uses_new_pipeline():
    """AutoTrader改造后使用新管道而非旧FuturesSignalDetector"""

def test_strategy_manager_mode_propagation():
    """StrategyManager正确传递ExecutionMode到AutoTrader"""

def test_plan_crud_via_api():
    """通过API创建/查询/操作交易计划"""

def test_signal_approval_flow():
    """实盘审批全流程: 产生→队列→审批→执行"""
```

---

## 七、分阶段实施计划

### Phase 1: 基础管道 (无破坏性变更)
1. 创建 `TradePipeline` 类,集成已有V9.5引擎
2. 创建 `SignalRouter` 类（含审批队列）
3. 编写单元测试,确保管道逻辑正确
4. **验证**: 现有回测/仿真不受影响

### Phase 2: 计划持久化
1. 新增 ORM 模型到 `models.py`
2. 编写数据库迁移脚本
3. 实现 `PlanManager` ORM版
4. 实现 `InMemoryPlanManager`（回测用）
5. **验证**: 计划CRUD通过API可测试

### Phase 3: AutoTrader 改造
1. 修改 `AutoTrader.__init__`, 删除 FuturesSignalDetector
2. 接入 PluginLoader + SignalRouter + TradePipeline
3. 修改 StrategyManager 适配新构造函数
4. **验证**: 现有策略通过新管道执行

### Phase 4: 回测引擎适配
1. 修改 EventDrivenEngine 使用新管道
2. 实现 BacktestExecutorFactory
3. **验证**: 旧回测结果与新管道结果一致性对比

### Phase 5: API + 前端
1. 修改 admin_api.py 路由为 ORM 查询
2. 新增信号审批 API
3. **验证**: 前端交易计划页面功能完整

### Phase 6: 清理
1. 标记 `signals.py` 为 deprecated
2. 更新文档
3. **验证**: 全量测试通过

---

## 八、向后兼容性保证

| 旧接口 | 兼容策略 |
|--------|---------|
| `AutoTrader(config)` | 保留单参数构造函数,mode 默认 LIVE_MANUAL |
| `AutoTrader.on_new_bar(symbol, bar_data)` | 签名不变,内部改为调用新管道 |
| `RiskManager.calculate_position_size()` | 已有向后兼容接口,保持不变 |
| `StrategyManager.start_all/stop_all` | 接口不变 |
| `trade_plans` 表 | 迁移脚本兼容旧数据 |

---

*文档版本: 1.0 | 创建日期: 2026-07-04*
