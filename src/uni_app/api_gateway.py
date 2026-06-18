#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/uni_app/api_gateway.py
"""
uni-app API 网关
用于处理小程序登录鉴权、跨域、请求转发等
"""

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional
import httpx
from datetime import datetime
import json

router = APIRouter(prefix="/api/uni")


class LoginRequest(BaseModel):
    code: str
    platform: str


class LoginResponse(BaseModel):
    token: str
    openid: str
    session_key: str


@router.post("/login")
async def uni_login(request: LoginRequest):
    """统一登录接口（处理各平台小程序登录）"""
    platform = request.platform
    code = request.code

    if platform == 'weixin':
        # 微信小程序登录
        # appid = 'your_wechat_appid'
        # secret = 'your_wechat_secret'
        # 调用微信接口获取 openid 和 session_key
        pass
    elif platform == 'alipay':
        # 支付宝小程序登录
        pass
    elif platform == 'toutiao':
        # 抖音小程序登录
        pass
    elif platform == 'lark':
        # 飞书小程序登录
        pass
    else:
        raise HTTPException(400, f"不支持的平台: {platform}")

    # 生成自己的 token
    token = "mock_token"
    return JSONResponse({
        'token': token,
        'openid': 'mock_openid',
        'session_key': 'mock_session_key'
    })


@router.post("/user/info")
async def get_user_info(token: str):
    """获取用户信息"""
    # 验证 token
    return JSONResponse({
        'nickname': '用户',
        'avatar': 'https://example.com/avatar.png'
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