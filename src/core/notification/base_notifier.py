#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/notification/base_notifier.py

"""
通知基类

定义所有通知渠道必须实现的接口：
1. send(): 发送通知
2. validate_config(): 验证配置

设计原则：
- 所有通知渠道必须继承此基类
- 异步发送
- 返回发送结果
"""

from abc import ABC, abstractmethod
from typing import Dict, Any


class BaseNotifier(ABC):
    """通知渠道基类"""

    @abstractmethod
    async def send(self, title: str, content: str, receiver: Dict[str, Any], **kwargs) -> bool:
        """
        发送通知

        Args:
            title: 标题
            content: 内容
            receiver: 接收者信息
            **kwargs: 额外参数

        Returns:
            True: 发送成功
            False: 发送失败
        """
        pass

    @abstractmethod
    def validate_config(self, config: Dict) -> bool:
        """
        验证配置是否有效

        Args:
            config: 渠道配置

        Returns:
            True: 配置有效
            False: 配置无效
        """
        pass

    def get_name(self) -> str:
        """获取渠道名称"""
        return self.__class__.__name__.replace('Notifier', '').lower()