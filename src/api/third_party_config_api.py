#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/third_party_config_api.py

"""
第三方服务配置 API

功能：
1. 获取配置模板
2. 列出所有配置
3. 获取指定配置
4. 更新配置
5. 验证配置有效性

设计原则：
- 不依赖任何第三方数据源 SDK
- 配置数据加密存储（AES-256-GCM）
- 验证功能仅模拟，不实际连接第三方
- 支持多租户隔离
"""

import json
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Dict, Optional
from sqlalchemy import text
from src.core.storage.database import db_manager
from src.core.security.encryption import encryption_manager
from src.core.utils.logger import logger
from src.api.dependencies import get_current_user, require_permission, require_permission

router = APIRouter()

# 加密管理器
encryption_manager = EncryptionManager()

# ============================================================
# 预置配置模板
# ============================================================

DEFAULT_CONFIG_TEMPLATES = {
    "myquant": {
        "auth_type": "token",
        "token": "YOUR_GM_TOKEN"
    },
    "tqsdk": {
        "auth_type": "username+password",
        "username": "YOUR_TQ_USERNAME",
        "password": "YOUR_TQ_PASSWORD",
        "sim_mode": True
    },
    "xtquant": {
        "auth_type": "account+password",
        "account_id": "YOUR_XT_ACCOUNT_ID",
        "password": "YOUR_XT_PASSWORD"
    },
    "joinquant": {
        "auth_type": "username+password",
        "username": "YOUR_JQ_USERNAME",
        "password": "YOUR_JQ_PASSWORD"
    },
    "ricequant": {
        "auth_type": "license",
        "license_path": "/path/to/ricequant/license"
    },
    "tushare": {
        "auth_type": "token",
        "token": "YOUR_TUSHARE_TOKEN"
    },
    "tickflow": {
        "auth_type": "api_key",
        "api_key": "YOUR_API_KEY"
    },
    "tiger": {
        "auth_type": "id+private_key",
        "tiger_id": "YOUR_TIGER_ID",
        "private_key": "YOUR_RSA_PRIVATE_KEY",
        "server_host": "api.tigerbrokers.com",
        "server_port": 443,
        "account": "YOUR_ACCOUNT_ID"
    },
    "futu": {
        "auth_type": "host+port",
        "host": "127.0.0.1",
        "port": 11111,
        "trd_market": "HK"
    },
    "ib": {
        "auth_type": "host+port+client_id",
        "host": "127.0.0.1",
        "port": 7497,
        "client_id": 1,
        "account": "YOUR_IB_ACCOUNT"
    },
    "ctp": {
        "auth_type": "user_id+password+broker_id",
        "user_id": "YOUR_CTP_USER_ID",
        "password": "YOUR_CTP_PASSWORD",
        "broker_id": "YOUR_CTP_BROKER_ID",
        "td_address": "180.168.146.187:10100",
        "md_address": "180.168.146.187:10110",
        "app_id": "YOUR_APP_ID",
        "auth_code": "YOUR_AUTH_CODE"
    },
    "oes": {
        "auth_type": "host+port+user_id+password",
        "host": "127.0.0.1",
        "port": 9000,
        "user_id": "YOUR_OES_USER_ID",
        "password": "YOUR_OES_PASSWORD",
        "account_id": "YOUR_OES_ACCOUNT_ID"
    },
    "wecom": {
        "auth_type": "webhook",
        "webhook": "YOUR_WECOM_WEBHOOK"
    },
    "dingtalk": {
        "auth_type": "webhook+secret",
        "webhook": "YOUR_DINGTALK_WEBHOOK",
        "secret": "YOUR_DINGTALK_SECRET"
    },
    "email": {
        "auth_type": "smtp",
        "host": "smtp.qq.com",
        "port": 465,
        "username": "YOUR_SMTP_USERNAME",
        "password": "YOUR_SMTP_PASSWORD",
        "use_ssl": True
    }
}


# ============================================================
# 数据模型
# ============================================================

class ConfigRequest(BaseModel):
    """配置更新请求"""
    source_type: str
    config_name: str
    config_data: Dict


# ============================================================
# API 接口
# ============================================================

@router.get("/template/{source_type}", summary="获取配置模板")
async def get_config_template(
    source_type: str,
    current_user: dict = Depends(get_current_user)
):
    """获取指定服务类型的配置模板"""
    template = DEFAULT_CONFIG_TEMPLATES.get(source_type)
    if not template:
        raise HTTPException(404, f"服务类型 '{source_type}' 不支持")
    return template


@router.get("/list", summary="列出配置")
async def list_configs(
    source_type: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """列出配置"""
    user_id = current_user.get("id")

    try:
        if source_type:
            rows = db_manager.fetch_all(text("""
                SELECT id, source_type, config_name, auth_type, is_active, updated_at
                FROM third_party_config
                WHERE source_type = :source_type AND user_id = :user_id AND is_active = 1
                ORDER BY updated_at DESC
            """), {"source_type": source_type, "user_id": user_id})
        else:
            rows = db_manager.fetch_all(text("""
                SELECT id, source_type, config_name, auth_type, is_active, updated_at
                FROM third_party_config
                WHERE user_id = :user_id AND is_active = 1
                ORDER BY source_type, updated_at DESC
            """), {"user_id": user_id})

        return {"items": [dict(row) for row in rows]}

    except Exception as e:
        logger.error(f"列出配置失败: {e}")
        raise HTTPException(500, str(e))


@router.get("/get/{source_type}/{config_name}", summary="获取配置")
async def get_config(
    source_type: str,
    config_name: str,
    current_user: dict = Depends(get_current_user)
):
    """获取配置"""
    user_id = current_user.get("id")

    try:
        row = db_manager.fetch_one(text("""
            SELECT id, config_data FROM third_party_config
            WHERE source_type = :source_type AND config_name = :config_name 
            AND user_id = :user_id AND is_active = 1
        """), {"source_type": source_type, "config_name": config_name, "user_id": user_id})

        if not row:
            raise HTTPException(404, "配置不存在")

        try:
            decrypted = encryption_manager.decrypt(row['config_data'])
            return json.loads(decrypted)
        except Exception as e:
            logger.error(f"解密配置失败: {e}")
            raise HTTPException(500, "配置数据损坏")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取配置失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/update", summary="更新配置")
async def update_config(
    request: ConfigRequest,
    current_user: dict = Depends(require_permission("config:update"))
):
    """修改配置"""
    user_id = current_user.get("id")

    # 验证服务类型是否存在
    if request.source_type not in DEFAULT_CONFIG_TEMPLATES:
        raise HTTPException(400, f"不支持的服务类型: {request.source_type}")

    if 'auth_type' not in request.config_data:
        raise HTTPException(400, "config_data 必须包含 auth_type 字段")

    try:
        encrypted = encryption_manager.encrypt(json.dumps(request.config_data))

        # 检查是否已存在
        existing = db_manager.fetch_one(text("""
            SELECT id FROM third_party_config
            WHERE source_type = :source_type AND config_name = :config_name 
            AND user_id = :user_id
        """), {
            "source_type": request.source_type,
            "config_name": request.config_name,
            "user_id": user_id
        })

        if existing:
            db_manager.execute(text("""
                UPDATE third_party_config 
                SET config_data = :config_data, updated_at = CURRENT_TIMESTAMP
                WHERE source_type = :source_type AND config_name = :config_name 
                AND user_id = :user_id
            """), {
                "source_type": request.source_type,
                "config_name": request.config_name,
                "config_data": encrypted,
                "user_id": user_id
            })
        else:
            db_manager.execute(text("""
                INSERT INTO third_party_config
                (source_type, config_name, config_data, user_id, is_active, created_at, updated_at)
                VALUES (:source_type, :config_name, :config_data, :user_id, 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """), {
                "source_type": request.source_type,
                "config_name": request.config_name,
                "config_data": encrypted,
                "user_id": user_id
            })

        logger.info(f"第三方配置已更新: {request.source_type}/{request.config_name}, user={user_id}")
        return {'status': 'success', 'message': '配置已更新'}

    except Exception as e:
        logger.error(f"更新第三方配置失败: {e}")
        raise HTTPException(400, str(e))


@router.post("/verify/{source_type}", summary="验证配置")
async def verify_config(
    source_type: str,
    config_data: Dict,
    current_user: dict = Depends(require_permission("config:read"))
):
    """验证指定服务类型的配置有效性"""
    user_id = current_user.get("id")

    try:
        # 根据服务类型验证配置
        if source_type == 'myquant':
            token = config_data.get('token')
            if not token:
                return {'status': 'failed', 'message': 'Token 不能为空'}
            logger.info(f"myquant 配置验证通过（模拟）, user={user_id}")
            return {'status': 'success', 'message': 'myquant 配置验证通过（模拟）'}

        elif source_type == 'tqsdk':
            username = config_data.get('username')
            password = config_data.get('password')
            if not username or not password:
                return {'status': 'failed', 'message': '用户名和密码不能为空'}
            logger.info(f"TqSdk 配置验证成功: {username}, user={user_id}")
            return {'status': 'success', 'message': 'TqSdk 配置验证通过（模拟）'}

        elif source_type == 'ctp':
            required = ['user_id', 'password', 'broker_id', 'td_address', 'md_address']
            for field in required:
                if not config_data.get(field):
                    return {'status': 'failed', 'message': f'缺少必要字段: {field}'}
            logger.info(f"CTP 配置验证成功: {config_data.get('user_id')}, user={user_id}")
            return {'status': 'success', 'message': 'CTP 配置验证通过（模拟）'}

        elif source_type == 'tushare':
            token = config_data.get('token')
            if not token:
                return {'status': 'failed', 'message': 'Token 不能为空'}
            logger.info(f"Tushare 配置验证成功, user={user_id}")
            return {'status': 'success', 'message': 'Tushare 配置验证通过（模拟）'}

        elif source_type == 'xtquant':
            account_id = config_data.get('account_id')
            if not account_id:
                return {'status': 'failed', 'message': '资金账号不能为空'}
            logger.info(f"miniQMT 配置验证成功: {account_id}, user={user_id}")
            return {'status': 'success', 'message': 'miniQMT 配置验证通过（模拟）'}

        elif source_type in ['wecom', 'dingtalk']:
            webhook = config_data.get('webhook')
            if not webhook:
                return {'status': 'failed', 'message': 'Webhook 不能为空'}
            logger.info(f"{source_type} 配置验证成功, user={user_id}")
            return {'status': 'success', 'message': f'{source_type} 配置验证通过（模拟）'}

        elif source_type == 'email':
            host = config_data.get('host')
            username = config_data.get('username')
            if not host or not username:
                return {'status': 'failed', 'message': 'SMTP 主机和用户名不能为空'}
            logger.info(f"Email 配置验证成功: {username}, user={user_id}")
            return {'status': 'success', 'message': 'Email 配置验证通过（模拟）'}

        else:
            return {'status': 'success', 'message': f'{source_type} 配置验证通过（模拟）'}

    except Exception as e:
        logger.error(f"验证配置失败: {e}")
        return {'status': 'failed', 'message': str(e)}