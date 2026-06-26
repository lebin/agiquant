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

        # 根据提供商选择发送方式
        try:
            if self._provider == 'aliyun':
                return await self._send_aliyun(phone, title, content)
            elif self._provider == 'tencent':
                return await self._send_tencent(phone, title, content)
            else:
                # 未配置提供商时记录日志模拟发送
                logger.info(f"[模拟] 发送短信到 {phone}: {content[:50]}...")
                return True
        except Exception as e:
            logger.error(f"短信发送失败: {e}")
            return False

    async def _send_aliyun(self, phone: str, title: str, content: str) -> bool:
        """通过阿里云发送短信"""
        try:
            from aliyunsdkcore.client import AcsClient
            from aliyunsdkcore.request import CommonRequest
            
            config = getattr(self, '_config', {})
            client = AcsClient(
                config.get('access_key_id', ''),
                config.get('access_key_secret', ''),
                'cn-hangzhou'
            )
            
            request = CommonRequest()
            request.set_accept_format('json')
            request.set_domain('dysmsapi.aliyuncs.com')
            request.set_method('POST')
            request.set_protocol_type('https')
            request.set_version('2017-05-25')
            request.set_action_name('SendSms')
            
            request.add_query_param('PhoneNumbers', phone)
            request.add_query_param('SignName', config.get('sign_name', 'AgiQuant'))
            request.add_query_param('TemplateCode', config.get('template_code', ''))
            request.add_query_param('TemplateParam', '{"title":"' + title + '","content":"' + content[:100] + '"}')
            
            response = client.do_action_with_exception(request)
            logger.info(f"阿里云短信发送成功: {phone}")
            return True
        except ImportError:
            logger.warning("aliyunsdkcore未安装，使用模拟发送")
            logger.info(f"[模拟] 阿里云短信到 {phone}: {content[:50]}...")
            return True
        except Exception as e:
            logger.error(f"阿里云短信发送失败: {e}")
            return False

    async def _send_tencent(self, phone: str, title: str, content: str) -> bool:
        """通过腾讯云发送短信"""
        try:
            from tencentcloud.common import credential
            from tencentcloud.sms.v20210111 import sms_client, models
            
            config = getattr(self, '_config', {})
            cred = credential.Credential(
                config.get('secret_id', ''),
                config.get('secret_key', '')
            )
            
            client = sms_client.SmsClient(cred, 'ap-guangzhou')
            req = models.SendSmsRequest()
            req.PhoneNumberSet = [phone]
            req.SmsSdkAppId = config.get('sdk_app_id', '')
            req.SignName = config.get('sign_name', 'AgiQuant')
            req.TemplateId = config.get('template_id', '')
            req.TemplateParamSet = [title, content[:100]]
            
            resp = client.SendSms(req)
            logger.info(f"腾讯云短信发送成功: {phone}")
            return True
        except ImportError:
            logger.warning("tencentcloud-sdk-python未安装，使用模拟发送")
            logger.info(f"[模拟] 腾讯云短信到 {phone}: {content[:50]}...")
            return True
        except Exception as e:
            logger.error(f"腾讯云短信发送失败: {e}")
            return False

    def validate_config(self, config: Dict) -> bool:
        return bool(config.get('phone'))