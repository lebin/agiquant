#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later


from datetime import datetime, date
from typing import Dict, Optional
from core.utils.logger import logger

class DailyRiskManager:
    """日内风控管理器"""
    
    def __init__(self, config):
        self.config = config
        self.max_daily_trades = config.MAX_DAILY_TRADES
        self.max_daily_loss = config.MAX_DAILY_LOSS
        self.today_trades = 0
        self.today_pnl = 0.0
        self.today_commission = 0.0
        self.last_trade_time = None
        self.last_reset_day = None
        self.symbol_trades = {}
        
    def reset_if_new_day(self):
        """每天重置"""
        today = date.today()
        if self.last_reset_day != today:
            self.today_trades = 0
            self.today_pnl = 0.0
            self.today_commission = 0.0
            self.symbol_trades = {}
            self.last_reset_day = today
            logger.debug("日内风控已重置")
            
    def can_trade(self, symbol: str) -> bool:
        """检查是否允许交易"""
        self.reset_if_new_day()
        
        if self.today_trades >= self.max_daily_trades:
            logger.warning(f"日内交易次数已达上限: {self.today_trades}/{self.max_daily_trades}")
            return False
            
        if self.today_pnl <= -self.max_daily_loss:
            logger.warning(f"日内亏损已达上限: {self.today_pnl}/{self.max_daily_loss}")
            return False
            
        return True
        
    def record_trade(self, pnl: float, commission: float = 0):
        """记录交易"""
        self.reset_if_new_day()
        self.today_trades += 1
        self.today_pnl += pnl
        self.today_commission += commission
        self.last_trade_time = datetime.now()
        logger.info(f"日内统计: 交易次数 {self.today_trades}, 盈亏 {self.today_pnl:.2f}")
        
    def get_status(self) -> Dict:
        """获取风控状态"""
        self.reset_if_new_day()
        return {
            'today_trades': self.today_trades,
            'max_daily_trades': self.max_daily_trades,
            'today_pnl': round(self.today_pnl, 2),
            'max_daily_loss': self.max_daily_loss
        }