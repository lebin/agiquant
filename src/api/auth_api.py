"""
用户认证 API
提供登录、登出、用户信息等功能
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
import time
import hashlib
import secrets

router = APIRouter(prefix="/auth", tags=["认证管理"])

# 模拟用户数据库（生产环境应使用真实数据库）
USERS_DB = {
    "admin": {
        "username": "admin",
        "password_hash": hashlib.sha256("123456".encode()).hexdigest(),
        "nickname": "管理员",
        "roles": ["admin"],
        "permissions": ["*:*:*"]
    },
    "user": {
        "username": "user",
        "password_hash": hashlib.sha256("123456".encode()).hexdigest(),
        "nickname": "普通用户",
        "roles": ["user"],
        "permissions": ["system:user:query"]
    }
}

# Token存储（生产环境应使用Redis）
TOKEN_STORE = {}


class LoginRequest(BaseModel):
    username: str
    password: str
    code: Optional[str] = None
    uuid: Optional[str] = None


class LoginResponse(BaseModel):
    token: str
    user_info: dict


@router.post("/login", summary="用户登录")
async def login(request: LoginRequest):
    """
    用户登录接口
    
    Args:
        request: 登录请求，包含用户名和密码
        
    Returns:
        登录响应，包含Token和用户信息
    """
    # 验证用户名
    if request.username not in USERS_DB:
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    
    user = USERS_DB[request.username]
    
    # 验证密码
    password_hash = hashlib.sha256(request.password.encode()).hexdigest()
    if password_hash != user["password_hash"]:
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    
    # 生成Token
    token = secrets.token_urlsafe(32)
    
    # 存储Token（设置过期时间24小时）
    TOKEN_STORE[token] = {
        "username": request.username,
        "expires_at": time.time() + 86400  # 24小时
    }
    
    # 返回用户信息（不包含密码）
    user_info = {
        "username": user["username"],
        "nickname": user["nickname"],
        "roles": user["roles"],
        "permissions": user["permissions"]
    }
    
    return LoginResponse(token=token, user_info=user_info)


@router.get("/info", summary="获取用户信息")
async def get_user_info(token: str):
    """
    获取当前登录用户信息
    
    Args:
        token: 认证Token
        
    Returns:
        用户信息
    """
    # 验证Token
    if token not in TOKEN_STORE:
        raise HTTPException(status_code=401, detail="Token无效或已过期")
    
    token_data = TOKEN_STORE[token]
    
    # 检查是否过期
    if time.time() > token_data["expires_at"]:
        del TOKEN_STORE[token]
        raise HTTPException(status_code=401, detail="Token已过期")
    
    username = token_data["username"]
    if username not in USERS_DB:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    user = USERS_DB[username]
    
    return {
        "username": user["username"],
        "nickname": user["nickname"],
        "roles": user["roles"],
        "permissions": user["permissions"]
    }


@router.post("/logout", summary="用户登出")
async def logout(token: str):
    """
    用户登出，清除Token
    
    Args:
        token: 认证Token
        
    Returns:
        登出结果
    """
    if token in TOKEN_STORE:
        del TOKEN_STORE[token]
    
    return {"message": "登出成功"}


@router.post("/refresh", summary="刷新Token")
async def refresh_token(token: str):
    """
    刷新Token有效期
    
    Args:
        token: 当前Token
        
    Returns:
        新的Token
    """
    # 验证旧Token
    if token not in TOKEN_STORE:
        raise HTTPException(status_code=401, detail="Token无效或已过期")
    
    token_data = TOKEN_STORE[token]
    
    # 检查是否过期
    if time.time() > token_data["expires_at"]:
        del TOKEN_STORE[token]
        raise HTTPException(status_code=401, detail="Token已过期")
    
    # 生成新Token
    new_token = secrets.token_urlsafe(32)
    
    # 转移Token数据
    TOKEN_STORE[new_token] = {
        "username": token_data["username"],
        "expires_at": time.time() + 86400  # 重新设置24小时
    }
    
    # 删除旧Token
    del TOKEN_STORE[token]
    
    return {"token": new_token}


@router.put("/password", summary="修改密码")
async def change_password(token: str, old_password: str, new_password: str):
    """
    修改用户密码
    
    Args:
        token: 认证Token
        old_password: 旧密码
        new_password: 新密码
        
    Returns:
        修改结果
    """
    # 验证Token
    if token not in TOKEN_STORE:
        raise HTTPException(status_code=401, detail="Token无效或已过期")
    
    token_data = TOKEN_STORE[token]
    username = token_data["username"]
    
    if username not in USERS_DB:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    user = USERS_DB[username]
    
    # 验证旧密码
    old_password_hash = hashlib.sha256(old_password.encode()).hexdigest()
    if old_password_hash != user["password_hash"]:
        raise HTTPException(status_code=400, detail="旧密码错误")
    
    # 更新密码
    user["password_hash"] = hashlib.sha256(new_password.encode()).hexdigest()
    
    return {"message": "密码修改成功"}


@router.get("/code", summary="获取验证码")
async def get_verification_code():
    """
    获取验证码图片（简化版本，返回base64）
    
    Returns:
        验证码图片和UUID
    """
    # 生成随机验证码
    import random
    import string
    
    code = ''.join(random.choices(string.digits, k=4))
    uuid = secrets.token_hex(16)
    
    # 这里应该生成真实的验证码图片
    # 简化版本：返回空图片，实际使用时可以禁用验证码
    return {
        "img": "",  # base64编码的图片
        "uuid": uuid,
        "captcha_enabled": False  # 标记验证码已禁用
    }
