#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/notification/notifiers/email_notifier.py

"""
邮件通知器（SMTP）
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Any
import asyncio
from src.core.notification.base_notifier import BaseNotifier
from src.core.utils.logger import logger
from src.config.settings import settings


class EmailNotifier(BaseNotifier):
    """邮件通知器（SMTP）"""

    def __init__(self):
        self.name = 'email'
        self.host = settings.SMTP_HOST
        self.port = settings.SMTP_PORT
        self.username = settings.SMTP_USERNAME
        self.password = settings.SMTP_PASSWORD
        self.use_ssl = settings.SMTP_USE_SSL

    async def send(self, title: str, content: str, receiver: Dict[str, Any], **kwargs) -> bool:
        address = receiver.get('address')
        if not address:
            logger.warning("邮件地址未配置")
            return False

        if not self.username or not self.password:
            logger.warning("SMTP未配置")
            return False

        try:
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                self._send_sync,
                address, title, content
            )
            return result
        except Exception as e:
            logger.error(f"邮件发送失败: {e}")
            return False

    def _send_sync(self, to_address: str, title: str, content: str) -> bool:
        """同步发送邮件"""
        try:
            msg = MIMEMultipart()
            msg['From'] = self.username
            msg['To'] = to_address
            msg['Subject'] = title
            msg.attach(MIMEText(content, 'plain', 'utf-8'))

            if self.use_ssl:
                server = smtplib.SMTP_SSL(self.host, self.port, timeout=10)
            else:
                server = smtplib.SMTP(self.host, self.port, timeout=10)
                server.starttls()

            server.login(self.username, self.password)
            server.send_message(msg)
            server.quit()
            return True
        except Exception as e:
            logger.error(f"邮件发送失败: {e}")
            return False

    def validate_config(self, config: Dict) -> bool:
        return bool(config.get('address'))