#!/usr/bin/env python3
"""
全策略 × 全数据源 回测验证脚本（优化版）

使用事件驱动回测引擎，对 20 个策略分别使用 simulated / tqsdk / akshare 数据源进行回测。
- simulated: 6个品种 (4期货 + 2股票)
- tqsdk: 期货主连合约
- akshare: 2个股票品种

用法:
    cd /home/liebin/dev/git/agiquant
    python test/run_all_backtests.py
"""
import sys
import os
import time
import json
import traceback
from pathlib import Path
from datetime import datetime

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd
from typing import Dict, List, Optional, Tuple

from src.config.config_center import ConfigCenter
from src.core.data.data_source_factory import data_source_factory
from src.core.strategy.plugin_loader import plugin_loader
from src.core.backtest.event_driven_engine import EventDrivenEngine
from src.core.backtest.data_loader import BacktestDataLoader
from src.core.utils.logger import logger

# ============================================================
# 配置
# ============================================================

# 期货品种（simulated）
FUTURES_SYMBOLS = ["rb.SHFE", "m.DCE", "TA.CZCE", "IF.CFFEX"]

# 股票品种（simulated / akshare）
STOCK_SYMBOLS = ["000001.SZSE", "600519.SSE"]

# TQSdk 主连合约
TQSDK_SYMBOLS = [
    "KQ.m@SHFE.rb",   # 螺纹钢主连
    "KQ.m@DCE.m",     # 豆粕主连
]

# 回测参数
BACKTEST_START = "2025-01-01"
BACKTEST_END = "2026-06-01"
INITIAL_CAPITAL = 100000.0


def switch_data_source(source_name: str, symbols: List[str]):
    """切换数据源并清除缓存"""
    config = ConfigCenter()
    config.default_config["default_data_source"]["futures"] = source_name
    config.default_config["default_data_source"]["stock"] = source_name
    config.default_config["current_data_source"] = {}
    for sym in symbols:
        config.default_config["current_data_source"][sym] = source_name
    config._save()
    data_source_factory._sources.clear()


def load_history(symbol: str) -> Optional[pd.DataFrame]:
    """加载历史数据"""
    loader = BacktestDataLoader(data_source_factory)
    df = loader.load_data(symbol, BACKTEST_START, BACKTEST_END, "1d")
    if df is None or df.empty:
        return None
    return df


def run_single_backtest(strategy_class, df: pd.DataFrame, symbol: str) -> Dict:
    """执行单个策略回测"""
    strategy = strategy_class()
    strategy.init()
    engine = EventDrivenEngine(initial_capital=INITIAL_CAPITAL)
    engine.set_strategy(strategy)
    
    t0 = time.time()
    result = engine.run(df, symbol, "1d")
    elapsed = time.time() - t0
    
    return {
        "strategy_id": strategy_class.STRATEGY_ID,
        "strategy_name": strategy_class.STRATEGY_NAME,
        "symbol": symbol,
        "data_rows": len(df),
        "total_return": round(result.get("total_return", 0), 4),
        "final_equity": round(result.get("final_equity", 0), 2),
        "trades": len(result.get("orders", [])),
        "positions": len(result.get("positions", [])),
        "backtest_time": round(elapsed, 3),
        "success": True,
        "error": None,
    }


def test_source(source_name: str, symbols: List[str], strategies: Dict) -> List[Dict]:
    """对指定数据源测试所有策略"""
    results = []
    total = len(strategies) * len(symbols)
    
    # 先加载数据
    data_cache = {}
    print(f"\n  📥 预加载 {len(symbols)} 个品种数据...")
    for sym in symbols:
        df = load_history(sym)
        if df is not None:
            data_cache[sym] = df
            print(f"     {sym}: {len(df)} 条K线")
        else:
            print(f"     {sym}: ⚠️ 数据为空")
    
    count = 0
    for sid, sclass in strategies.items():
        for sym in symbols:
            count += 1
            if sym not in data_cache:
                results.append({
                    "strategy_id": sid, "symbol": sym,
                    "success": False, "error": "数据加载失败"
                })
                continue
            
            try:
                r = run_single_backtest(sclass, data_cache[sym], sym)
                r["source"] = source_name
                results.append(r)
                
                # 简洁输出
                ret_str = f"{r['total_return']:+.2f}%"
                trades_str = f"{r['trades']}笔"
                print(f"  [{count:3d}/{total}] {sid:<25} {sym:<20} "
                      f"收益={ret_str:>8} 交易={trades_str:>5} ({r['backtest_time']:.2f}s) ✅")
            except Exception as e:
                err_msg = f"{type(e).__name__}: {e}"
                results.append({
                    "strategy_id": sid, "symbol": sym, "source": source_name,
                    "success": False, "error": err_msg
                })
                print(f"  [{count:3d}/{total}] {sid:<25} {sym:<20} ❌ {err_msg[:60]}")
    
    return results


def print_summary(all_results: Dict[str, List[Dict]]):
    """打印汇总报告"""
    print(f"\n\n{'='*90}")
    print(f"  📊 AgiQuant 全策略 × 全数据源 回测汇总报告")
    print(f"  📅 区间: {BACKTEST_START} ~ {BACKTEST_END}  |  💰 初始: ¥{INITIAL_CAPITAL:,.0f}")
    print(f"  ⏰ 时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*90}")
    
    grand_total = 0
    grand_ok = 0
    grand_fail = 0
    
    for source_name, results in all_results.items():
        ok = sum(1 for r in results if r.get("success"))
        fail = sum(1 for r in results if not r.get("success"))
        total = len(results)
        grand_total += total
        grand_ok += ok
        grand_fail += fail
        
        pct = ok / max(total, 1) * 100
        print(f"\n  📡 {source_name.upper()}: {ok}/{total} 通过 ({pct:.0f}%)")
        
        # 统计
        ok_results = [r for r in results if r.get("success")]
        if ok_results:
            returns = [r["total_return"] for r in ok_results]
            trades = [r["trades"] for r in ok_results]
            avg_ret = sum(returns) / len(returns)
            avg_trades = sum(trades) / len(trades)
            print(f"     平均收益率: {avg_ret:+.2f}% | 平均交易: {avg_trades:.1f}笔 | "
                  f"最大收益: {max(returns):+.2f}% | 最小收益: {min(returns):+.2f}%")
        
        # 失败详情
        if fail > 0:
            print(f"     失败详情:")
            for r in results:
                if not r.get("success"):
                    print(f"       ❌ {r['strategy_id']} / {r['symbol']}: {r.get('error', '未知')[:80]}")
    
    print(f"\n{'='*90}")
    print(f"  🏁 总计: {grand_ok}/{grand_total} 通过 ({grand_ok/max(grand_total,1)*100:.0f}%)")
    if grand_fail > 0:
        print(f"  ⚠️  {grand_fail} 个测试失败")
    else:
        print(f"  🎉 全部通过！")
    print(f"{'='*90}")


def main():
    print("=" * 90)
    print("  🚀 AgiQuant 全策略 × 全数据源 回测验证")
    print("=" * 90)
    
    # 1. 加载策略
    print("\n📋 加载策略插件...")
    strategies = plugin_loader.load_plugins()
    print(f"   已加载 {len(strategies)} 个策略:")
    for sid, sclass in sorted(strategies.items()):
        print(f"     {sid}: {sclass.STRATEGY_NAME}")
    
    all_results = {}
    
    # 2. 测试 simulated 数据源
    print(f"\n{'='*90}")
    print(f"  📡 测试数据源: SIMULATED (模拟数据)")
    print(f"  📊 品种: {FUTURES_SYMBOLS + STOCK_SYMBOLS}")
    print(f"{'='*90}")
    
    sim_symbols = FUTURES_SYMBOLS + STOCK_SYMBOLS
    switch_data_source("simulated", sim_symbols)
    sim_results = test_source("simulated", sim_symbols, strategies)
    all_results["simulated"] = sim_results
    
    # 3. 测试 AKShare 数据源
    print(f"\n{'='*90}")
    print(f"  📡 测试数据源: AKSHARE (开源数据)")
    print(f"  📊 品种: {STOCK_SYMBOLS}")
    print(f"{'='*90}")
    
    switch_data_source("akshare", STOCK_SYMBOLS)
    akshare_results = test_source("akshare", STOCK_SYMBOLS, strategies)
    all_results["akshare"] = akshare_results
    
    # 4. 测试 TQSdk 数据源（仅主连合约）
    print(f"\n{'='*90}")
    print(f"  📡 测试数据源: TQSDK (天勤量化)")
    print(f"  📊 品种: {TQSDK_SYMBOLS}")
    print(f"{'='*90}")
    
    switch_data_source("tqsdk", TQSDK_SYMBOLS)
    tqsdk_results = test_source("tqsdk", TQSDK_SYMBOLS, strategies)
    all_results["tqsdk"] = tqsdk_results
    
    # 5. 打印汇总
    print_summary(all_results)
    
    # 6. 返回退出码
    total_fail = sum(
        sum(1 for r in results if not r.get("success"))
        for results in all_results.values()
    )
    sys.exit(1 if total_fail > 0 else 0)


if __name__ == "__main__":
    main()
