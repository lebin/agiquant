#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later

# core/data/data_source_health.py
import time
import threading
from typing import Optional, Callable
from core.utils.logger import logger

class DataSourceHealth:
    """数据源健康检查与自动重连"""
    
    def __init__(self, data_source, reconnect_func: Callable,
                 check_interval: int = 60, max_retries: int = 5):
        self.data_source = data_source
        self.reconnect_func = reconnect_func
        self.check_interval = check_interval
        self.max_retries = max_retries
        self.is_healthy = True
        self.retry_count = 0
        self._stop_flag = False
        self._monitor_thread = None
        
    def check_health(self) -> bool:
        """检查数据源健康状态"""
        try:
            self.data_source.check_health()
            self.is_healthy = True
            self.retry_count = 0
            return True
        except Exception as e:
            logger.error(f"数据源健康检查失败: {e}")
            self.is_healthy = False
            return False
            
    def auto_reconnect(self) -> bool:
        """自动重连"""
        if not self.is_healthy:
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
                    time.sleep(2 ** i)
            logger.critical("数据源重连失败，策略将暂停！")
            self.retry_count += 1
            return False
        return True
        
    def start_monitor(self):
        """启动健康监控线程"""
        if self._monitor_thread is not None:
            return
            
        def monitor_loop():
            while not self._stop_flag:
                time.sleep(self.check_interval)
                self.check_health()
                if not self.is_healthy:
                    self.auto_reconnect()
                    
        self._monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
        self._monitor_thread.start()
        logger.info("数据源健康监控已启动")
        
    def stop_monitor(self):
        """停止监控"""
        self._stop_flag = True
        if self._monitor_thread:
            self._monitor_thread.join(timeout=10)
            self._monitor_thread = None
        logger.info("数据源健康监控已停止")