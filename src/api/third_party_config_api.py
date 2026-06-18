#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/third_party_config_api.py

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Optional
from src.core.config.third_party_config_manager import ThirdPartyConfigManager

router = APIRouter()
config_manager = ThirdPartyConfigManager()

# 预置配置模板
DEFAULT_CONFIG_TEMPLATES = {
    "tqsdk": {"auth_type": "username+password", "username": "YOUR_TQ_USERNAME", "password": "YOUR_TQ_PASSWORD"},
    "xtquant": {"auth_type": "account+password", "account_id": "YOUR_XT_ACCOUNT_ID", "password": "YOUR_XT_PASSWORD"},
    "myquant": {"auth_type": "username+password", "username": "YOUR_MYQUANT_USERNAME", "password": "YOUR_MYQUANT_PASSWORD"},
    "ctp": {"auth_type": "user_id+password+broker_id", "user_id": "YOUR_CTP_USER_ID", "password": "YOUR_CTP_PASSWORD"},
    "tushare": {"auth_type": "token", "token": "YOUR_TUSHARE_TOKEN"},
}


class ConfigRequest(BaseModel):
    source_type: str
    config_name: str
    config_data: Dict


@router.get("/template/{source_type}")
async def get_config_template(source_type: str):
    """获取配置模板"""
    template = DEFAULT_CONFIG_TEMPLATES.get(source_type)
    if not template:
        raise HTTPException(404, f"服务类型 '{source_type}' 不支持")
    return template


@router.get("/list")
async def list_configs(source_type: Optional[str] = None):
    """列出配置"""
    return config_manager.list_configs(source_type)


@router.get("/get/{source_type}/{config_name}")
async def get_config(source_type: str, config_name: str):
    """获取配置"""
    config = config_manager.get_config(source_type, config_name)
    if not config:
        raise HTTPException(404, "配置不存在")
    return config


@router.post("/update")
async def update_config(request: ConfigRequest):
    """更新配置"""
    if request.source_type not in DEFAULT_CONFIG_TEMPLATES:
        raise HTTPException(400, f"不支持的服务类型: {request.source_type}")
    try:
        config_manager.save_config(request.source_type, request.config_name, request.config_data)
        return {'status': 'success', 'message': '配置已更新'}
    except Exception as e:
        raise HTTPException(400, str(e))


@router.post("/verify/{source_type}")
async def verify_config(source_type: str, config_data: Dict):
    """验证配置"""
    try:
        # 模拟验证
        return {'status': 'success', 'message': '连接验证成功（模拟）'}
    except Exception as e:
        return {'status': 'failed', 'message': str(e)}