#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/admin/auth.py

"""
Admin 认证模块 - 验证码管理
"""

import random
import string
import base64
import secrets
from datetime import datetime, timedelta
from typing import Dict, Optional
from fastapi import APIRouter, HTTPException
from captcha.image import ImageCaptcha
from pydantic import BaseModel

# ============================================================
# 数据模型
# ============================================================

class CaptchaResponse(BaseModel):
    img: str
    uuid: str
    captcha_enabled: bool


class VerifyCaptchaRequest(BaseModel):
    uuid: str
    code: str


# ============================================================
# 验证码存储
# ============================================================

CAPTCHA_STORE: Dict[str, Dict] = {}
CAPTCHA_EXPIRE_SECONDS = 300  # 5分钟


def _cleanup_expired():
    """清理过期的验证码"""
    now = datetime.now()
    expired = [
        key for key, value in CAPTCHA_STORE.items()
        if value.get("expires_at", now) < now
    ]
    for key in expired:
        del CAPTCHA_STORE[key]


def generate_captcha() -> CaptchaResponse:
    """生成验证码图片和UUID"""
    # 1. 生成4位数字验证码
    code = ''.join(random.choices(string.digits, k=4))

    # 2. 生成验证码图片
    image = ImageCaptcha(width=160, height=60)
    img_bytesio = image.generate(code)
    img_bytes = img_bytesio.getvalue()
    img_base64 = base64.b64encode(img_bytes).decode('utf-8')

    # 3. 生成 UUID 并存储
    uuid = secrets.token_hex(16)
    CAPTCHA_STORE[uuid] = {
        "code": code,
        "expires_at": datetime.now() + timedelta(seconds=CAPTCHA_EXPIRE_SECONDS)
    }

    # 4. 清理过期验证码
    _cleanup_expired()

    return CaptchaResponse(
        img=f"data:image/png;base64,{img_base64}",
        uuid=uuid,
        captcha_enabled=True
    )


def verify_captcha(uuid: str, code: str) -> bool:
    """验证验证码"""
    if uuid not in CAPTCHA_STORE:
        return False

    stored = CAPTCHA_STORE[uuid]
    if stored.get("expires_at", datetime.now()) < datetime.now():
        del CAPTCHA_STORE[uuid]
        return False

    is_valid = stored.get("code") == code
    if is_valid:
        del CAPTCHA_STORE[uuid]  # 验证后立即删除

    return is_valid


# ============================================================
# API 路由
# ============================================================

router = APIRouter(prefix="/auth", tags=["认证管理"])


@router.get("/code", response_model=CaptchaResponse, summary="获取验证码")
async def get_captcha():
    """
    获取验证码图片

    Returns:
        img: base64编码的图片
        uuid: 验证码UUID
        captcha_enabled: 是否启用验证码
    """
    return generate_captcha()


@router.post("/verify-captcha", summary="验证验证码")
async def verify_captcha_api(request: VerifyCaptchaRequest):
    """
    校验验证码

    Args:
        uuid: 验证码UUID
        code: 用户输入的验证码

    Returns:
        { valid: bool }
    """
    valid = verify_captcha(request.uuid, request.code)
    return {"valid": valid}