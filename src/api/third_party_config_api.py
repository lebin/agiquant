#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
第三方服务配置 API
仅支持修改和验证，不支持创建和删除
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Optional
from core.config.third_party_config_manager import ThirdPartyConfigManager
from scripts.init_third_party_configs import DEFAULT_CONFIG_TEMPLATES

router = APIRouter(prefix="/api/v1/config/third_party")
config_manager = ThirdPartyConfigManager()

class ConfigRequest(BaseModel):
    source_type: str
    config_name: str
    config_data: Dict

@router.get("/template/{source_type}")
async def get_config_template(source_type: str):
    """获取指定服务类型的配置模板（用于前端展示示例）"""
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
    """修改配置（只允许修改 config_data）"""
    # 验证服务类型是否存在
    if request.source_type not in DEFAULT_CONFIG_TEMPLATES:
        raise HTTPException(400, f"不支持的服务类型: {request.source_type}")
    
    try:
        config_manager.save_config(
            request.source_type,
            request.config_name,
            request.config_data
        )
        return {'status': 'success', 'message': '配置已更新'}
    except Exception as e:
        raise HTTPException(400, str(e))

@router.post("/verify/{source_type}")
async def verify_config(source_type: str, config_data: Dict):
    """验证指定服务类型的配置有效性"""
    try:
        # 根据服务类型动态创建适配器并检查健康状态
        adapter = create_adapter_for_verification(source_type, config_data)
        result = adapter.check_health()
        
        if result:
            return {'status': 'success', 'message': '连接验证成功'}
        else:
            return {'status': 'failed', 'message': '连接验证失败，请检查配置'}
            
    except Exception as e:
        return {'status': 'failed', 'message': str(e)}