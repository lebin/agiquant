#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
交易调度器

白皮书第九章标准化作业流程（SOP）：
- 9.1 盘前 9:00：机器扫描N值/VI/盈亏比，生成备选池
- 9.2 盘中 9:30~15:00：仿真自动执行，实盘人工确认
- 9.3 盘后 15:30：数据归档，频率熔断检查，提现核算

调度器负责编排这些定时任务的执行。
"""

from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
from typing import Callable, Dict, List, Optional
from enum import Enum
import threading
import time as time_module

from src.core.utils.logger import logger


class SchedulerPhase(str, Enum):
    """调度阶段"""
    PRE_MARKET = "pre_market"      # 盘前
    INTRADAY = "intraday"          # 盘中
    POST_MARKET = "post_market"    # 盘后
    IDLE = "idle"                  # 休市


@dataclass
class ScheduledTask:
    """定时任务"""
    name: str
    phase: SchedulerPhase
    func: Callable
    enabled: bool = True
    last_run: Optional[datetime] = None


class TradingScheduler:
    """交易调度器

    白皮书第九章SOP：

    盘前 9:00前：
    1. 拉取昨日数据，计算N值、VI指数、动态盈亏比
    2. 扫描横盘突破、时间周期确认、双底双顶等信号
    3. 生成备选池

    盘中 9:30~15:00：
    1. 仿真账号：全自动执行
    2. 实盘账号：信号弹窗推送，人工确认

    盘后 15:30后：
    1. 导出当日成交记录与净值变化
    2. 月度频率熔断检查
    3. 核算当月利润，触发强制提现
    """

    def __init__(self):
        self._tasks: Dict[str, ScheduledTask] = {}
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._current_phase = SchedulerPhase.IDLE
        self._callbacks: Dict[str, Callable] = {}

    def register_task(self, name: str, phase: SchedulerPhase,
                      func: Callable, enabled: bool = True) -> None:
        """注册定时任务"""
        task = ScheduledTask(name=name, phase=phase, func=func, enabled=enabled)
        self._tasks[name] = task
        logger.debug(f"调度任务注册: {name} ({phase.value})")

    def register_callback(self, event: str, callback: Callable) -> None:
        """注册事件回调"""
        self._callbacks[event] = callback

    def _determine_phase(self) -> SchedulerPhase:
        """根据当前时间判断调度阶段"""
        now = datetime.now()
        current_time = now.time()
        weekday = now.weekday()

        # 周末休市
        if weekday >= 5:
            return SchedulerPhase.IDLE

        # 盘前：9:00前
        if current_time < time(9, 0):
            return SchedulerPhase.PRE_MARKET

        # 盘中：9:30~15:00（简化：9:00~15:00）
        if time(9, 0) <= current_time < time(15, 30):
            return SchedulerPhase.INTRADAY

        # 盘后：15:30后
        if current_time >= time(15, 30):
            return SchedulerPhase.POST_MARKET

        return SchedulerPhase.IDLE

    def _run_phase_tasks(self, phase: SchedulerPhase) -> None:
        """执行指定阶段的所有任务"""
        tasks = [t for t in self._tasks.values()
                 if t.phase == phase and t.enabled]

        if not tasks:
            return

        logger.info(f"执行 {phase.value} 阶段任务: {len(tasks)}个")
        for task in tasks:
            try:
                logger.info(f"执行任务: {task.name}")
                task.func()
                task.last_run = datetime.now()
                logger.info(f"任务完成: {task.name}")
            except Exception as e:
                logger.error(f"任务失败: {task.name}, {e}")

    def _run_loop(self) -> None:
        """调度主循环"""
        last_phase = None

        while self._running:
            try:
                current_phase = self._determine_phase()

                # 阶段切换时执行新阶段的任务
                if current_phase != last_phase:
                    if current_phase != SchedulerPhase.IDLE:
                        self._run_phase_tasks(current_phase)
                    last_phase = current_phase
                    self._current_phase = current_phase

                # 每60秒检查一次
                time_module.sleep(60)

            except Exception as e:
                logger.error(f"调度循环异常: {e}")
                time_module.sleep(60)

    def start(self) -> None:
        """启动调度器"""
        if self._running:
            logger.warning("调度器已在运行")
            return

        self._running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        logger.info("交易调度器已启动")

    def stop(self) -> None:
        """停止调度器"""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("交易调度器已停止")

    def run_now(self, phase: SchedulerPhase = None) -> None:
        """立即执行指定阶段（手动触发）"""
        if phase is None:
            phase = self._determine_phase()
        self._run_phase_tasks(phase)

    @property
    def current_phase(self) -> SchedulerPhase:
        return self._current_phase

    def get_status(self) -> dict:
        """获取调度器状态"""
        return {
            "running": self._running,
            "current_phase": self._current_phase.value,
            "task_count": len(self._tasks),
            "tasks": {
                name: {
                    "phase": task.phase.value,
                    "enabled": task.enabled,
                    "last_run": task.last_run.isoformat() if task.last_run else None,
                }
                for name, task in self._tasks.items()
            },
        }
