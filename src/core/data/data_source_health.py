#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/data_source_health.py

"""
数据源健康检查与自动重连

功能：
1. 定期检查数据源的健康状态
2. 检测到异常时自动触发重连
3. 支持配置检查间隔和最大重试次数

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用 threading 实现异步监控
- 可独立启用/禁用
"""

import time
import threading
from typing import Optional, Callable
from src.core.utils.logger import logger


class DataSourceHealth:
    """数据源健康检查与自动重连"""

    def __init__(self, data_source, reconnect_func: Callable,
                 check_interval: int = 60, max_retries: int = 5):
        """
        初始化健康检查器

        Args:
            data_source: 数据源实例
            reconnect_func: 重连函数
            check_interval: 检查间隔（秒）
            max_retries: 最大重试次数
        """
        self.data_source = data_source
        self.reconnect_func = reconnect_func
        self.check_interval = check_interval
        self.max_retries = max_retries

        self.is_healthy = True
        self.retry_count = 0
        self._stop_flag = False
        self._monitor_thread: Optional[threading.Thread] = None

    def check_health(self) -> bool:
        """
        检查数据源健康状态

        调用数据源的 check_health() 方法，捕获异常。

        Returns:
            True: 健康
            False: 不健康
        """
        try:
            result = self.data_source.check_health()
            self.is_healthy = bool(result)
            if self.is_healthy:
                self.retry_count = 0
            return self.is_healthy
        except Exception as e:
            logger.error(f"数据源健康检查失败: {e}")
            self.is_healthy = False
            return False

    def auto_reconnect(self) -> bool:
        """
        自动重连

        重试 max_retries 次，每次重试间隔递增（指数退避）。

        Returns:
            True: 重连成功
            False: 重连失败
        """
        if self.is_healthy:
            return True

        logger.info("正在尝试重新连接数据源...")

        for i in range(self.max_retries):
            try:
                self.reconnect_func()
                if self.check_health():
                    self.is_healthy = True
                    self.retry_count = 0
                    logger.info(f"重连成功（第{i+1}次尝试）")
                    return True
            except Exception as e:
                logger.warning(f"重连失败（第{i+1}次尝试）: {e}")

            # 指数退避：2^i 秒
            time.sleep(2 ** i)

        logger.critical("数据源重连失败，请检查网络或配置")
        self.retry_count += 1
        return False

    def start_monitor(self):
        """启动健康监控线程"""
        if self._monitor_thread is not None:
            logger.warning("健康监控已在运行")
            return

        def monitor_loop():
            while not self._stop_flag:
                time.sleep(self.check_interval)
                self.check_health()
                if not self.is_healthy:
                    self.auto_reconnect()

        self._monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
        self._monitor_thread.start()
        logger.info(f"数据源健康监控已启动（间隔: {self.check_interval}s）")

    def stop_monitor(self):
        """停止监控"""
        self._stop_flag = True
        if self._monitor_thread:
            self._monitor_thread.join(timeout=10)
            self._monitor_thread = None
        logger.info("数据源健康监控已停止")