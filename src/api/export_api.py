#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/export_api.py

"""
策略导出 API

功能：
1. 导出策略为JSON格式（通用描述文件）
2. 导出策略为Backtrader兼容格式
3. 导出策略为vnpy兼容格式
4. 导出策略为miniQMT兼容格式
5. 批量导出策略

设计原则：
- 支持多种目标平台
- 策略描述包含参数、规则、指标
- 导出格式标准化
"""

from fastapi import APIRouter, HTTPException, Query, Depends, Response
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
import json
import zipfile
import io
from src.core.storage.database import db_manager
from src.core.strategy.plugin_manager import plugin_manager
from src.core.strategy.plugin_loader import plugin_loader
from src.core.utils.logger import logger
from src.core.storage.session import get_db_session
from src.api.dependencies import get_optional_user
from sqlalchemy import text

router = APIRouter()


# ============================================================
# 数据模型
# ============================================================

class ExportRequest(BaseModel):
    """导出请求"""
    strategy_id: str
    format: str = "json"  # json / backtrader / vnpy / miniqmt
    include_code: bool = True
    include_params: bool = True


# ============================================================
# 导出器
# ============================================================

class StrategyExporter:
    """策略导出器"""

    @staticmethod
    def export_json(strategy_id: str, strategy_info: Dict) -> Dict:
        """导出为JSON格式"""
        return {
            "id": strategy_id,
            "name": strategy_info.get("name", ""),
            "description": strategy_info.get("description", ""),
            "version": "1.0.0",
            "author": "AgiQuant",
            "export_time": datetime.now().isoformat(),
            "platform": "agiquant",
            "parameters": strategy_info.get("params", {}),
            "indicators": strategy_info.get("indicators", []),
            "rules": strategy_info.get("rules", []),
            "compatible_platforms": ["json", "backtrader", "vnpy", "miniqmt"]
        }

    @staticmethod
    def export_backtrader(strategy_id: str, strategy_info: Dict) -> str:
        """导出为Backtrader兼容格式"""
        params = strategy_info.get("params", {})
        indicators = strategy_info.get("indicators", [])
        rules = strategy_info.get("rules", [])
        name = strategy_info.get("name", strategy_id)

        code = f'''#coding:utf-8
"""
策略名称: {name}
策略ID: {strategy_id}
导出时间: {datetime.now().isoformat()}
原始平台: AgiQuant
目标平台: Backtrader
"""

import backtrader as bt

class {name.replace(" ", "_")}(bt.Strategy):
    """{strategy_info.get("description", "")}"""

    params = (
'''

        for key, value in params.items():
            code += f"        ('{key}', {repr(value)}),\n"

        code += '''    )

    def __init__(self):
        """初始化指标"""
'''

        for ind in indicators:
            code += f'''        self.{ind["var_name"]} = bt.indicators.{ind.get("type", "SMA")}(
            self.data.close, period={ind.get("period", 20)}
        )
'''

        code += '''
    def next(self):
        """策略逻辑 - 基于策略规则执行"""
'''
        # 根据规则类型生成对应的交易逻辑
        if rules:
            code += _generate_backtrader_rules(rules)
        else:
            # 默认使用简单的SMA交叉策略逻辑
            code += '''
        # 默认SMA交叉策略逻辑
        if len(self.datas[0]) < max(self.params.fast if hasattr(self.params, 'fast') else 5, self.params.slow if hasattr(self.params, 'slow') else 20):
            return

        # 使用通用参数或默认参数
        fast = getattr(self.params, 'fast', 5)
        slow = getattr(self.params, 'slow', 20)

        if hasattr(self, 'sma_fast') and hasattr(self, 'sma_slow'):
            if self.sma_fast[0] > self.sma_slow[0] and self.sma_fast[-1] <= self.sma_slow[-1]:
                self.buy()
            elif self.sma_fast[0] < self.sma_slow[0] and self.sma_fast[-1] >= self.sma_slow[-1]:
                self.sell()
'''
        return code

    @staticmethod
    def export_vnpy(strategy_id: str, strategy_info: Dict) -> str:
        """导出为vnpy兼容格式"""
        params = strategy_info.get("params", {})
        indicators = strategy_info.get("indicators", [])
        name = strategy_info.get("name", strategy_id)

        code = f'''#coding:utf-8
"""
策略名称: {name}
策略ID: {strategy_id}
导出时间: {datetime.now().isoformat()}
原始平台: AgiQuant
目标平台: vnpy
"""

from vnpy.app.cta_strategy import (
    CtaTemplate,
    StopOrder,
    TickData,
    BarData,
    TradeData,
    OrderData,
    BarGenerator,
    ArrayManager
)

class {name.replace(" ", "_")}Strategy(CtaTemplate):
    """{strategy_info.get("description", "")}"""

    author = "AgiQuant"

    # 策略参数
'''
        for key, value in params.items():
            code += f"    {key} = {repr(value)}\n"

        code += '''
    def __init__(self, cta_engine, strategy_name, vt_symbol, setting):
        super().__init__(cta_engine, strategy_name, vt_symbol, setting)
        self.bg = BarGenerator(self.on_bar)
        self.am = ArrayManager()
'''
        # 初始化指标变量
        for ind in indicators:
            code += f'        self.{ind.get("var_name", "ind")} = ArrayManager()\n'

        code += '''
    def on_init(self):
        """策略初始化"""
        self.write_log("策略初始化")
        self.load_bar(10)

    def on_start(self):
        """策略启动"""
        self.write_log("策略启动")

    def on_stop(self):
        """策略停止"""
        self.write_log("策略停止")

    def on_tick(self, tick: TickData):
        """Tick事件处理"""
        self.bg.update_tick(tick)

    def on_bar(self, bar: BarData):
        """K线事件处理"""
        self.am.update_bar(bar)
        if not self.am.inited:
            return

        # 获取参数（使用默认值）
        fast = getattr(self, 'fast_ma', 5)
        slow = getattr(self, 'slow_ma', 20)

        # 计算指标
        fast_ma = self.am.sma(fast, array=True)
        slow_ma = self.am.sma(slow, array=True)

        # 交易逻辑：金叉买入，死叉卖出
        if len(fast_ma) < 2 or len(slow_ma) < 2:
            return

        cross_over = fast_ma[-2] <= slow_ma[-2] and fast_ma[-1] > slow_ma[-1]
        cross_below = fast_ma[-2] >= slow_ma[-2] and fast_ma[-1] < slow_ma[-1]

        if cross_over:
            if self.pos == 0:
                self.buy(bar.close_price, 1)
        elif cross_below:
            if self.pos > 0:
                self.sell(bar.close_price, abs(self.pos))

        self.put_event()

    def on_order(self, order: OrderData):
        """订单事件处理"""
        pass

    def on_trade(self, trade: TradeData):
        """成交事件处理"""
        self.put_event()

    def on_stop_order(self, stop_order: StopOrder):
        """止损单事件处理"""
        pass
'''
        return code

    @staticmethod
    def export_miniqmt(strategy_id: str, strategy_info: Dict) -> str:
        """导出为miniQMT兼容格式"""
        params = strategy_info.get("params", {})
        indicators = strategy_info.get("indicators", [])
        name = strategy_info.get("name", strategy_id)

        code = f'''#coding:gbk
"""
策略名称: {name}
策略ID: {strategy_id}
导出时间: {datetime.now().isoformat()}
原始平台: AgiQuant
目标平台: miniQMT (迅投)
"""

import pandas as pd
import numpy as np
from xtquant import xtdata
from backtesting import Backtest, Strategy
from backtesting.lib import crossover

class {name.replace(" ", "_")}(Strategy):
    """{strategy_info.get("description", "")}"""

    # 策略参数
'''
        for key, value in params.items():
            code += f"    {key} = {repr(value)}\n"

        code += '''
    def init(self):
        """初始化：计算技术指标"""
        # 计算SMA指标
        fast = getattr(self, 'fast_ma', 5)
        slow = getattr(self, 'slow_ma', 20)

        self.fast_ma = self.I(
            lambda x: pd.Series(x).rolling(fast).mean(),
            self.data.Close
        )
        self.slow_ma = self.I(
            lambda x: pd.Series(x).rolling(slow).mean(),
            self.data.Close
        )
'''
        # 添加额外指标
        for ind in indicators:
            code += f'''
        # {ind.get("name", "指标")}
        self.{ind.get("var_name", "ind")} = self.I(
            lambda x: pd.Series(x).rolling({ind.get("period", 20)}).mean(),
            self.data.Close
        )
'''

        code += '''
    def next(self):
        """每根K线的交易逻辑"""
        # 金叉买入，死叉卖出
        if crossover(self.fast_ma, self.slow_ma):
            self.buy()
        elif crossover(self.slow_ma, self.fast_ma):
            self.sell()


def get_miniqmt_data(symbol: str, start_date: str, end_date: str, period: str = '1d'):
    """使用miniQMT获取历史数据"""
    xtdata.download_history_data(symbol, period, start_date, end_date)
    data = xtdata.get_market_data(
        stock_list=[symbol],
        period=period,
        start_time=start_date,
        end_time=end_date
    )
    return data

if __name__ == "__main__":
    # 回测执行入口
    data = get_miniqmt_data("RB2401", "2024-01-01", "2024-12-31")
    bt = Backtest(data, {name.replace(" ", "_")}, cash=100000)
    stats = bt.run()
    print(stats)
'''
        return code


# ============================================================
# API 接口
# ============================================================

@router.post("/strategy", summary="导出策略")
async def export_strategy(
    request: ExportRequest,
    current_user: Optional[dict] = Depends(get_optional_user),
):
    """导出策略到指定格式"""
    user_id = current_user.get("user_id", "default") if current_user else "default"

    try:
        # 获取策略信息
        strategy_info = _get_strategy_info(request.strategy_id, user_id)

        exporter = StrategyExporter()

        if request.format == "json":
            result = exporter.export_json(request.strategy_id, strategy_info)
            return result

        elif request.format == "backtrader":
            code = exporter.export_backtrader(request.strategy_id, strategy_info)
            return Response(
                content=code,
                media_type="text/plain",
                headers={
                    "Content-Disposition": f"attachment; filename={request.strategy_id}_backtrader.py"
                }
            )

        elif request.format == "vnpy":
            code = exporter.export_vnpy(request.strategy_id, strategy_info)
            return Response(
                content=code,
                media_type="text/plain",
                headers={
                    "Content-Disposition": f"attachment; filename={request.strategy_id}_vnpy.py"
                }
            )

        elif request.format == "miniqmt":
            code = exporter.export_miniqmt(request.strategy_id, strategy_info)
            return Response(
                content=code,
                media_type="text/plain",
                headers={
                    "Content-Disposition": f"attachment; filename={request.strategy_id}_miniqmt.py"
                }
            )

        else:
            raise HTTPException(400, f"不支持的导出格式: {request.format}")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"导出策略失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/batch", summary="批量导出策略")
async def batch_export(
    strategy_ids: List[str],
    format: str = Query("json"),
    current_user: Optional[dict] = Depends(get_optional_user),
):
    """批量导出策略为ZIP包"""
    user_id = current_user.get("user_id", "default") if current_user else "default"

    try:
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
            for strategy_id in strategy_ids:
                strategy_info = _get_strategy_info(strategy_id, user_id)

                if format == "json":
                    exporter = StrategyExporter()
                    data = exporter.export_json(strategy_id, strategy_info)
                    zf.writestr(f"{strategy_id}.json", json.dumps(data, indent=2, ensure_ascii=False))
                else:
                    # 导出为Python文件
                    if format == "backtrader":
                        code = StrategyExporter.export_backtrader(strategy_id, strategy_info)
                        zf.writestr(f"{strategy_id}_backtrader.py", code)
                    elif format == "vnpy":
                        code = StrategyExporter.export_vnpy(strategy_id, strategy_info)
                        zf.writestr(f"{strategy_id}_vnpy.py", code)
                    elif format == "miniqmt":
                        code = StrategyExporter.export_miniqmt(strategy_id, strategy_info)
                        zf.writestr(f"{strategy_id}_miniqmt.py", code)

        zip_buffer.seek(0)

        logger.info(f"批量导出策略成功: {len(strategy_ids)} 个, format={format}, user={user_id}")
        return Response(
            content=zip_buffer.getvalue(),
            media_type="application/zip",
            headers={
                "Content-Disposition": f"attachment; filename=strategies_export_{datetime.now().strftime('%Y%m%d')}.zip"
            }
        )

    except Exception as e:
        logger.error(f"批量导出失败: {e}")
        raise HTTPException(500, str(e))


# ============================================================
# 内部函数
# ============================================================

def _generate_backtrader_rules(rules: List[Dict]) -> str:
    """根据规则列表生成Backtrader交易逻辑代码"""
    code = ''
    for rule in rules:
        rule_type = rule.get('type', '')
        if rule_type == 'ma_cross':
            code += '''
        # 移动平均线交叉策略
        if hasattr(self, 'sma_fast') and hasattr(self, 'sma_slow'):
            if self.sma_fast[0] > self.sma_slow[0] and self.sma_fast[-1] <= self.sma_slow[-1]:
                self.buy()
            elif self.sma_fast[0] < self.sma_slow[0] and self.sma_fast[-1] >= self.sma_slow[-1]:
                self.sell()
'''
        elif rule_type == 'breakout':
            code += '''
        # 突破策略
        if hasattr(self, 'highest') and hasattr(self, 'lowest'):
            if self.data.close[0] > self.highest[-1]:
                self.buy()
            elif self.data.close[0] < self.lowest[-1]:
                self.sell()
'''
        elif rule_type == 'rsi':
            code += '''
        # RSI策略
        if hasattr(self, 'rsi'):
            if self.rsi[0] < 30 and self.rsi[-1] >= 30:
                self.buy()
            elif self.rsi[0] > 70 and self.rsi[-1] <= 70:
                self.sell()
'''
        elif rule_type == 'stop_loss':
            code += '''
        # 止损止盈
        if self.position:
            pnl_pct = (self.data.close[0] - self.position.price) / self.position.price
            if pnl_pct <= -self.params.stop_loss:
                self.close()
            elif pnl_pct >= self.params.take_profit:
                self.close()
'''
    if not code:
        code += '''
        # 默认策略逻辑
        pass
'''
    return code


def _get_strategy_info(strategy_id: str, user_id: str) -> Dict:
    """获取策略信息"""
    # 先查询自定义策略
    row = db_manager.fetch_one(text("""
        SELECT name, description, code FROM user_strategies
        WHERE id = :id AND user_id = :user_id
    """), {"id": strategy_id, "user_id": user_id})

    if row:
        return {
            "name": row['name'],
            "description": row['description'] or "",
            "params": {},
            "indicators": [],
            "rules": [],
            "type": "custom"
        }

    # 查询内置策略
    strategy_class = plugin_manager.get_strategy_class(strategy_id)
    if strategy_class:
        return {
            "name": getattr(strategy_class, 'STRATEGY_NAME', strategy_id),
            "description": getattr(strategy_class, 'STRATEGY_DESCRIPTION', ''),
            "params": getattr(strategy_class, 'get_default_params', lambda: {})() if hasattr(strategy_class, 'get_default_params') else {},
            "indicators": [],
            "rules": [],
            "type": "builtin"
        }

    raise HTTPException(404, f"策略不存在: {strategy_id}")