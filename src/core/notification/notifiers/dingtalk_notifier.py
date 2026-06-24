#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/notification/notifiers/dingtalk_notifier.py

"""
钉钉机器人通知器
"""

import httpx
import hmac
import hashlib
import base64
import time
from typing import Dict, Any
from src.core.notification.base_notifier import BaseNotifier
from src.core.utils.logger import logger


class DingTalkNotifier(BaseNotifier):
    """钉钉机器人通知器"""

    def __init__(self):
        self.name = 'dingtalk'

    async def send(self, title: str, content: str, receiver: Dict[str, Any], **kwargs) -> bool:
        webhook = receiver.get('webhook')
        secret = receiver.get('secret')

        if not webhook:
            logger.warning("钉钉Webhook未配置")
            return False

        try:
            url = webhook

            # 如果配置了secret，添加签名
            if secret:
                timestamp = str(round(time.time() * 1000))
                sign = self._generate_sign(secret, timestamp)
                url = f"{webhook}&timestamp={timestamp}&sign={sign}"

            async with httpx.AsyncClient(timeout=5) as client:
                resp = await client.post(
                    url,
                    json={
                        "msgtype": "markdown",
                        "markdown": {
                            "title": title,
                            "text": f"## {title}\n\n{content}"
                        }
                    }
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return data.get('errcode') == 0
                return False
        except Exception as e:
            logger.error(f"钉钉发送失败: {e}")
            return False

    def _generate_sign(self, secret: str, timestamp: str) -> str:
        """生成钉钉签名"""
        secret_enc = secret.encode('utf-8')
        string_to_sign = f"{timestamp}\n{secret}"
        string_to_sign_enc = string_to_sign.encode('utf-8')
        hmac_code = hmac.new(secret_enc, string_to_sign_enc, digestmod=hashlib.sha256).digest()
        return base64.b64encode(hmac_code).decode('utf-8')

    def validate_config(self, config: Dict) -> bool:
        webhook = config.get('webhook')
        return webhook is not None and webhook.startswith('https://oapi.dingtalk.com')