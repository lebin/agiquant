#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/notification/notifiers/wecom_notifier.py

"""
企业微信机器人通知器
"""

import httpx
from typing import Dict, Any
from src.core.notification.base_notifier import BaseNotifier
from src.core.utils.logger import logger


class WeComNotifier(BaseNotifier):
    """企业微信机器人通知器"""

    def __init__(self):
        self.name = 'wecom'

    async def send(self, title: str, content: str, receiver: Dict[str, Any], **kwargs) -> bool:
        webhook = receiver.get('webhook')
        if not webhook:
            logger.warning("企业微信Webhook未配置")
            return False

        try:
            async with httpx.AsyncClient(timeout=5) as client:
                resp = await client.post(
                    webhook,
                    json={
                        "msgtype": "markdown",
                        "markdown": {
                            "content": f"## {title}\n\n{content}"
                        }
                    }
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return data.get('errcode') == 0
                return False
        except Exception as e:
            logger.error(f"企业微信发送失败: {e}")
            return False

    def validate_config(self, config: Dict) -> bool:
        webhook = config.get('webhook')
        return webhook is not None and webhook.startswith('https://qyapi.weixin.qq.com')