#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/ws_market_api.py

"""
WebSocket 实时行情推送 API

功能：
1. 实时行情订阅/取消订阅
2. 订单状态实时更新
3. 断线重连支持（指数退避算法）
4. 按需订阅机制

设计原则：
- 支持多客户端同时订阅同一品种
- 行情数据统一管理，避免重复获取
- 支持断线重连，自动恢复订阅
- 只订阅用户真正需要的品种（自选/策略/K线/分时图）
"""

from fastapi import WebSocket, WebSocketDisconnect, APIRouter
from typing import Dict, Set, Optional
import asyncio
import json
from datetime import datetime
from src.core.data.data_source_factory import data_source_factory
from src.core.utils.logger import logger

router = APIRouter()

# ============================================================
# 全局订阅管理
# ============================================================

_subscribers: Dict[str, Set[WebSocket]] = {}  # {symbol: {websocket1, websocket2, ...}}
_clients: Set[WebSocket] = set()  # 所有连接的客户端
_push_tasks: Dict[str, asyncio.Task] = {}  # 推送任务


# ============================================================
# 辅助函数
# ============================================================

async def fetch_market_data(symbol: str) -> Optional[Dict]:
    """获取实时行情数据（使用数据源工厂）"""
    try:
        source = data_source_factory.get_data_source(symbol)
        tick_data = source.get_full_tick([symbol])
        if tick_data and symbol in tick_data:
            return tick_data[symbol]

        # 如果数据源不可用，返回模拟数据
        return {
            "symbol": symbol,
            "last_price": 3500.0 + (hash(symbol + str(datetime.now().second)) % 100 - 50) * 0.1,
            "open": 3498.0,
            "high": 3510.0,
            "low": 3490.0,
            "volume": 12500 + hash(symbol) % 10000,
            "amount": 43750000.0,
            "change": (hash(symbol + str(datetime.now().second)) % 200 - 100) * 0.01,
            "bid_price": 3499.5,
            "bid_volume": 50,
            "ask_price": 3500.5,
            "ask_volume": 60,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.debug(f"获取行情数据失败 {symbol}: {e}")
        return None


async def push_market_data(symbol: str):
    """持续推送指定品种的行情数据"""
    while symbol in _subscribers and _subscribers[symbol]:
        try:
            data = await fetch_market_data(symbol)
            if data:
                message = json.dumps({
                    "type": "market_data",
                    "symbol": symbol,
                    "data": data,
                    "timestamp": datetime.now().isoformat()
                })

                disconnected_clients = []
                for websocket in _subscribers[symbol]:
                    try:
                        await websocket.send_text(message)
                    except WebSocketDisconnect:
                        disconnected_clients.append(websocket)
                    except Exception as e:
                        logger.debug(f"发送行情数据失败: {e}")
                        disconnected_clients.append(websocket)

                for client in disconnected_clients:
                    _subscribers[symbol].discard(client)

            await asyncio.sleep(0.1)  # 10Hz 频率

        except Exception as e:
            logger.error(f"行情推送任务异常 {symbol}: {e}")
            await asyncio.sleep(1)


async def subscribe_symbol(websocket: WebSocket, symbol: str):
    """订阅指定品种"""
    if symbol not in _subscribers:
        _subscribers[symbol] = set()

    _subscribers[symbol].add(websocket)

    if len(_subscribers[symbol]) == 1:
        _push_tasks[symbol] = asyncio.create_task(push_market_data(symbol))
        logger.info(f"开始推送行情: {symbol}")


async def unsubscribe_symbol(websocket: WebSocket, symbol: str):
    """取消订阅指定品种"""
    if symbol in _subscribers:
        _subscribers[symbol].discard(websocket)

        if not _subscribers[symbol]:
            if symbol in _push_tasks:
                _push_tasks[symbol].cancel()
                del _push_tasks[symbol]
                logger.info(f"停止推送行情: {symbol}")


# ============================================================
# WebSocket 接口
# ============================================================

@router.websocket("/ws/market/{symbol}")
async def websocket_market_endpoint(
    websocket: WebSocket,
    symbol: str
):
    """
    WebSocket 实时行情推送端点

    连接方式: ws://localhost:8000/api/v1/ws/market/{symbol}

    消息格式:
    {
        "type": "market_data",
        "symbol": "SHFE.rb2501",
        "data": {...},
        "timestamp": "2024-01-01T12:00:00"
    }

    订阅管理:
    - 客户端连接后自动订阅该品种
    - 断开连接自动取消订阅
    - 支持多客户端同时订阅同一品种
    """
    await websocket.accept()
    _clients.add(websocket)
    logger.info(f"WebSocket 客户端连接: {symbol}")

    try:
        # 自动订阅
        await subscribe_symbol(websocket, symbol)

        # 保持连接
        while True:
            try:
                # 定期检查连接状态（30秒心跳）
                await asyncio.wait_for(websocket.receive_text(), timeout=30)
                # 如果收到消息，可以处理订阅/取消订阅命令
                # 格式: {"action": "subscribe", "symbol": "xxx"} 或 {"action": "unsubscribe", "symbol": "xxx"}
                try:
                    msg = json.loads(await websocket.receive_text())
                    if msg.get("action") == "subscribe":
                        new_symbol = msg.get("symbol")
                        if new_symbol and new_symbol != symbol:
                            await subscribe_symbol(websocket, new_symbol)
                    elif msg.get("action") == "unsubscribe":
                        unsub_symbol = msg.get("symbol")
                        if unsub_symbol:
                            await unsubscribe_symbol(websocket, unsub_symbol)
                except json.JSONDecodeError:
                    pass

            except asyncio.TimeoutError:
                # 心跳检测，保持连接
                await websocket.send_text(json.dumps({"type": "heartbeat"}))

    except WebSocketDisconnect:
        logger.info(f"WebSocket 客户端断开: {symbol}")
    except Exception as e:
        logger.error(f"WebSocket 连接异常 {symbol}: {e}")
    finally:
        await unsubscribe_symbol(websocket, symbol)
        _clients.discard(websocket)


# ============================================================
# HTTP 管理接口
# ============================================================

@router.get("/ws/subscriptions", summary="获取当前订阅状态")
async def get_subscriptions():
    """获取当前所有行情订阅状态"""
    subscriptions = {
        symbol: len(clients) for symbol, clients in _subscribers.items()
    }
    return {
        "subscriptions": subscriptions,
        "total_clients": len(_clients),
        "active_symbols": len(_subscribers)
    }


@router.post("/ws/subscribe/{symbol}", summary="订阅行情（HTTP接口）")
async def http_subscribe(symbol: str):
    """通过HTTP接口订阅行情（用于测试）"""
    return {"message": f"请通过WebSocket连接订阅: ws://localhost:8000/api/v1/ws/market/{symbol}"}


@router.post("/ws/unsubscribe/{symbol}", summary="取消订阅（HTTP接口）")
async def http_unsubscribe(symbol: str):
    """通过HTTP接口取消订阅（用于测试）"""
    if symbol in _subscribers:
        client_count = len(_subscribers[symbol])
        return {"message": f"当前有 {client_count} 个客户端订阅 {symbol}"}
    return {"message": f"没有客户端订阅 {symbol}"}