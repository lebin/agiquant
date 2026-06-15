#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later


from datetime import datetime
from typing import Dict, Optional
from core.strategy.signals import FuturesSignalDetector
from core.strategy.signal_confirmer import SignalConfirmer
from core.strategy.risk_manager import RiskManager
from core.strategy.daily_risk_manager import DailyRiskManager
from core.data.data_source_factory import DataSourceFactory
from core.execution.executor_factory import ExecutorFactory
from core.analysis.portfolio_manager import PortfolioManager
from core.utils.logger import logger

class AutoTrader:
    """策略自动开仓引擎"""
    
    def __init__(self, config):
        self.config = config
        self.strategy_id = config.get('STRATEGY_ID', 'default')
        self.status = 'stopped'
        
        # 初始化组件
        self.signal_detector = FuturesSignalDetector(config)
        self.signal_confirmer = SignalConfirmer(config.SIGNAL_CONFIRMATION_BARS)
        self.risk_manager = RiskManager(config)
        self.daily_risk_manager = DailyRiskManager(config)
        self.data_source_factory = DataSourceFactory()
        self.executor_factory = ExecutorFactory()
        self.portfolio_manager = PortfolioManager(config.INITIAL_CAPITAL)
        
        # 持仓缓存
        self.positions = {}
        self.last_signal_time = {}
        
    def start(self):
        """启动策略"""
        if self.status == 'running':
            return
        self.status = 'running'
        logger.info(f"策略 [{self.strategy_id}] 已启动")
        
    def stop(self):
        """停止策略"""
        self.status = 'stopped'
        logger.info(f"策略 [{self.strategy_id}] 已停止")
        
    def pause(self):
        """暂停策略"""
        if self.status == 'running':
            self.status = 'paused'
            logger.info(f"策略 [{self.strategy_id}] 已暂停")
            
    def resume(self):
        """恢复策略"""
        if self.status == 'paused':
            self.status = 'running'
            logger.info(f"策略 [{self.strategy_id}] 已恢复")
            
    def on_new_bar(self, symbol: str, bar_data: dict):
        """新K线触发"""
        if self.status != 'running':
            return
            
        # 1. 获取数据
        data_source = self.data_source_factory.get_data_source(symbol)
        df = data_source.get_history(symbol, frequency='1d', limit=100)
        if df.empty:
            return
            
        # 2. 检测信号
        signal = self.signal_detector.analyze(symbol, df)
        if not self.signal_confirmer.confirm(signal, symbol):
            return
            
        # 3. 风控检查
        if not self.daily_risk_manager.can_trade(symbol):
            return
            
        # 4. 计算仓位
        price = bar_data.get('close', df['close'].iloc[-1])
        stop_loss = price - self.config.STOP_LOSS_POINTS if signal['type'] == 'buy' else price + self.config.STOP_LOSS_POINTS
        qty = self.risk_manager.calculate_position_size(price, stop_loss)
        if qty <= 0:
            return
            
        # 5. 执行交易
        executor = self.executor_factory.get_executor(symbol)
        direction = 'buy' if signal['type'] == 'buy' else 'sell'
        
        order = executor.order_stock(
            account=self.config.XT_ACCOUNT_ID,
            stock_code=symbol,
            order_type='limit',
            order_volume=qty,
            price=price
        )
        
        # 6. 记录
        self.portfolio_manager.update_position(symbol, qty, price, direction)
        self.daily_risk_manager.record_trade(0, order.get('commission', 0))
        self.last_signal_time[symbol] = datetime.now()
        
        logger.info(f"策略开单: {symbol} {direction} {qty}手 @ {price}")
        
    def get_status(self) -> Dict:
        """获取策略状态"""
        return {
            'strategy_id': self.strategy_id,
            'status': self.status,
            'positions_count': len(self.positions),
            'risk_status': self.daily_risk_manager.get_status()
        }