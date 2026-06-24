#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/notification/notifiers/sms_notifier.py

"""
短信通知器（预留接口）
"""

from typing import Dict, Any
from src.core.notification.base_notifier import BaseNotifier
from src.core.utils.logger import logger


class SmsNotifier(BaseNotifier):
    """短信通知器（预留接口，支持阿里云/腾讯云）"""

    def __init__(self):
        self.name = 'sms'
        self._provider = None

    def set_provider(self, provider: str, config: Dict):
        """
        设置短信提供商

        Args:
            provider: 'aliyun' | 'tencent'
            config: 提供商配置
        """
        self._provider = provider
        self._config = config
        logger.info(f"短信提供商已设置: {provider}")

    async def send(self, title: str, content: str, receiver: Dict[str, Any], **kwargs) -> bool:
        phone = receiver.get('phone')
        if not phone:
            logger.warning("手机号未配置")
            return False

        # 预留接口，实际实现需要接入阿里云/腾讯云短信SDK
        logger.info(f"[模拟] 发送短信到 {phone}: {content[:50]}...")

        # TODO: 实现真实的短信发送
        # if self._provider == 'aliyun':
        #     from aliyunsdkcore.client import AcsClient
        #     ...
        # elif self._provider == 'tencent':
        #     from tencentcloud.sms.v20210111 import sms_client
        #     ...

        return True

    def validate_config(self, config: Dict) -> bool:
        return bool(config.get('phone'))