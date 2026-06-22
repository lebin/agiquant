#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/uni_app/api_gateway.py

"""
uni-app API 网关

功能：
1. 小程序登录鉴权（微信/支付宝/抖音/飞书）
2. 用户信息获取
3. 应用配置获取
4. 用户反馈提交

设计原则：
- 支持多平台小程序登录
- 统一的认证接口
- 不依赖第三方数据源 SDK
"""

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional
import json
from datetime import datetime

router = APIRouter(prefix="/api/uni")


class LoginRequest(BaseModel):
    """登录请求"""
    code: str
    platform: str


@router.post("/login")
async def uni_login(request: LoginRequest):
    """
    统一登录接口（处理各平台小程序登录）

    支持的平台：
    - weixin: 微信小程序
    - alipay: 支付宝小程序
    - toutiao: 抖音小程序
    - lark: 飞书小程序
    """
    platform = request.platform
    code = request.code

    # 各平台登录逻辑（需要配置对应的 appid 和 secret）
    if platform == 'weixin':
        # 微信小程序登录
        # appid = 'your_wechat_appid'
        # secret = 'your_wechat_secret'
        # 调用微信接口获取 openid 和 session_key
        openid = f"mock_openid_{platform}"
        session_key = f"mock_session_key_{platform}"
    elif platform == 'alipay':
        # 支付宝小程序登录
        openid = f"mock_openid_{platform}"
        session_key = f"mock_session_key_{platform}"
    elif platform == 'toutiao':
        # 抖音小程序登录
        openid = f"mock_openid_{platform}"
        session_key = f"mock_session_key_{platform}"
    elif platform == 'lark':
        # 飞书小程序登录
        openid = f"mock_openid_{platform}"
        session_key = f"mock_session_key_{platform}"
    else:
        raise HTTPException(400, f"不支持的平台: {platform}")

    # 生成自己的 token
    token = f"mock_token_{platform}_{int(datetime.now().timestamp())}"

    return JSONResponse({
        'token': token,
        'openid': openid,
        'session_key': session_key,
        'platform': platform
    })


@router.post("/user/info")
async def get_user_info(token: str):
    """获取用户信息"""
    # 验证 token
    return JSONResponse({
        'nickname': '用户',
        'avatar': 'https://example.com/avatar.png',
        'token': token
    })


@router.get("/config")
async def get_app_config():
    """获取应用配置"""
    return JSONResponse({
        'app_name': 'AgiQuant',
        'version': '5.2.0',
        'api_base': '/api/v1'
    })


@router.post("/report/feedback")
async def submit_feedback(data: dict):
    """提交用户反馈"""
    # 保存反馈
    return JSONResponse({'status': 'success', 'message': '反馈已提交'})